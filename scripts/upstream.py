"""Read public GitHub releases and pinned source files without checking out author code."""
from __future__ import annotations

from collections.abc import Callable
from http.client import HTTPException
import json
import os
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

import catalog

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
MAX_BYTES = 2 * 1024 * 1024
RELEASES = 5
SHA = re.compile("[0-9a-f]{40}")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        # A repository transfer requires fresh review even on the same host.
        return None


def _request(host: str, path: str, limit: int) -> bytes:
    if host not in (RAW, API) or type(limit) is not int or not 0 < limit <= MAX_BYTES:
        raise ValueError("Invalid GitHub request")
    request = Request(host + "/" + path, headers={"User-Agent": "PersonOS-Hub"})
    if host == API:
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", "2026-03-10")
        if token := os.environ.get("GITHUB_TOKEN"):
            request.add_unredirected_header("Authorization", "Bearer " + token)
    try:
        with build_opener(_NoRedirect()).open(request, timeout=15) as response:
            if response.status != 200:
                raise ValueError("Unexpected GitHub response")
            data = response.read(limit + 1)
            size = response.headers.get("Content-Length")
            if len(data) > limit or (size is not None and size != str(len(data))):
                raise ValueError("Unexpected GitHub content size")
            return data
    except HTTPError as error:
        error.close()
        if error.code == 404:
            raise FileNotFoundError("GitHub resource not found") from None
        raise ValueError(f"GitHub request failed (HTTP {error.code})") from None
    except (OSError, HTTPException, ValueError):
        raise ValueError("Cannot read GitHub response within the allowed limits") from None


def reader(repository: str, revision: str) -> Callable[[str, int], bytes]:
    """Return an anonymous, bounded file reader for an exact Git commit."""
    catalog.validate_origin(repository, "", revision)
    prefix = repository.removeprefix("https://github.com/") + "/" + revision + "/"

    def read(path: str, limit: int) -> bytes:
        if (not isinstance(path, str) or len(path) > 1024
                or any(not re.fullmatch("[A-Za-z0-9._-]+", part) or part.lower() in {".", "..", ".git"}
                       for part in path.split("/"))):
            raise ValueError("Expected a repository-relative file")
        return _request(RAW, prefix + path, limit)

    return read


def _api(repository: str, suffix: str, kind: type = dict):
    catalog.validate_origin(repository, "", "0" * 40)
    path = "repos/" + repository.removeprefix("https://github.com/") + suffix
    raw = _request(API, path, MAX_BYTES)
    try:
        result = json.loads(raw.decode("utf-8"), object_pairs_hook=catalog.unique_object)
    except (RecursionError, ValueError):
        raise ValueError("Invalid GitHub JSON response") from None
    if not isinstance(result, kind):
        raise ValueError("Invalid GitHub response type")
    return result


def _name(value: str) -> str:
    if (not isinstance(value, str) or len(value) > 255 or ".." in value
            or any(not re.fullmatch(r"[A-Za-z0-9_@+-][A-Za-z0-9._@+-]*", part)
                   or part.endswith((".", ".lock")) for part in value.split("/"))):
        raise ValueError("Invalid Git reference")
    return value


def _stable(release: dict) -> bool:
    return isinstance(release, dict) and release.get("draft") is False and release.get("prerelease") is False


def latest(repository: str) -> str:
    """Return the tag of the latest published stable release."""
    release = _api(repository, "/releases/latest")
    if not _stable(release):
        raise ValueError("Expected a published stable release")
    return _name(release.get("tag_name"))


def _commit(repository: str, namespace: str, name: str) -> str:
    ref = namespace + "/" + _name(name)
    item = _api(repository, "/git/ref/" + quote(ref, safe="/"))
    if item.get("ref") != "refs/" + ref:
        raise ValueError("GitHub returned an unexpected reference")
    # Annotated tags can reference another tag. Bound the number of network calls.
    for depth in range(5):
        obj = item.get("object")
        if not isinstance(obj, dict) or not isinstance(obj.get("sha"), str) or not SHA.fullmatch(obj["sha"]):
            raise ValueError("Invalid Git object")
        if obj.get("type") == "commit":
            return obj["sha"]
        if obj.get("type") != "tag" or namespace != "tags" or depth == 4:
            break
        item = _api(repository, "/git/tags/" + obj["sha"])
        if item.get("sha") != obj["sha"]:
            raise ValueError("GitHub returned an unexpected tag")
    raise ValueError("Expected a tag pointing to a commit")


def resolve(repository: str, ref: str) -> str:
    """Resolve an exact commit, a tag, or the latest release. Never resolve a branch."""
    if isinstance(ref, str) and SHA.fullmatch(ref):
        catalog.validate_origin(repository, "", ref)
        return ref
    return _commit(repository, "tags", latest(repository) if ref == "latest" else ref)


def verify_publication(repository: str, revision: str) -> None:
    """An addressable SHA alone may belong to a fork in the same GitHub network."""
    catalog.validate_origin(repository, "", revision)
    repo = _api(repository, "")
    if repo.get("private") is not False or repo.get("full_name") != repository.removeprefix("https://github.com/"):
        raise ValueError("Expected the canonical public GitHub repository")
    head = _commit(repository, "heads", repo.get("default_branch"))
    if head == revision:
        return
    # The second page omits the potentially large list of changed files.
    try:
        diff = _api(repository, f"/compare/{revision}...{head}?per_page=1&page=2")
    except FileNotFoundError:
        diff = {}
    base = diff.get("merge_base_commit")
    if diff.get("status") == "ahead" and isinstance(base, dict) and base.get("sha") == revision:
        return
    for release in _api(repository, f"/releases?per_page={RELEASES}", list)[:RELEASES]:
        if _stable(release) and _commit(repository, "tags", release.get("tag_name")) == revision:
            return
    raise ValueError(f"Use a commit from the default branch or a stable release among the last {RELEASES} releases")
