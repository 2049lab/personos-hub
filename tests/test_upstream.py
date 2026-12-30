"""Exercise the public reader and release proofs with an offline GitHub fixture."""
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import upstream

REPO = "https://github.com/Green-Team/garden"
HEAD = "a" * 40
OLD = "b" * 40
TAG = "c" * 40
META = dict(full_name="Green-Team/garden", private=False, default_branch="main")
RELEASE = dict(tag_name="v1.0.0", prerelease=False, draft=False)


def reference(name="heads/main", sha=HEAD, kind="commit"):
    return dict(ref="refs/" + name, object=dict(type=kind, sha=sha))


def reply(content, length=None):
    if not isinstance(content, bytes):
        content = json.dumps(content).encode()
    response = BytesIO(content)
    response.status = 200
    response.headers = {"Content-Length": str(len(content) if length is None else length)}
    return response


class UpstreamTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"GITHUB_TOKEN": "fixture-token"}))
        self.opener = self.enterContext(patch.object(upstream, "build_opener"))
        self.open = self.opener.return_value.open

    @property
    def requests(self):
        return [call.args[0] for call in self.open.call_args_list]

    def test_anonymous_raw_reader_and_api_auth_only(self):
        self.open.side_effect = [reply(b"test"), reply(RELEASE)]
        self.assertEqual(upstream.reader(REPO, HEAD)("kit/LICENSE", 4), b"test")
        self.assertEqual(upstream.latest(REPO), "v1.0.0")
        raw, api = self.requests
        self.assertEqual(raw.full_url, f"https://raw.githubusercontent.com/Green-Team/garden/{HEAD}/kit/LICENSE")
        self.assertFalse(raw.has_header("Authorization"))
        self.assertEqual(api.full_url, "https://api.github.com/repos/Green-Team/garden/releases/latest")
        self.assertEqual(api.get_header("Authorization"), "Bearer fixture-token")
        self.assertNotIn("Authorization", api.headers)
        self.assertEqual(self.open.call_args.kwargs["timeout"], 15)
        self.assertIsNone(self.opener.call_args.args[0].redirect_request(api, None, 301, "", {}, "https://other.test"))

    def test_public_api_without_credentials_and_missing_release(self):
        self.open.side_effect = HTTPError("https://api.github.com", 404, "missing", {}, BytesIO())
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(FileNotFoundError):
            upstream.latest(REPO)
        self.assertFalse(self.requests[0].has_header("Authorization"))

    def test_invalid_origin_paths_and_tags_never_reach_network(self):
        for repo in ("http://github.com/a/b", REPO + "/../other", REPO + "?token=bad",
                     "https://github.com.attacker/a/b"):
            with self.assertRaises(ValueError):
                upstream.reader(repo, OLD)
            with self.assertRaises(ValueError):
                upstream.resolve(repo, "v1")
        read = upstream.reader(REPO, OLD)
        for path in ("", ".", "../bad", "/abs", "a//b", "a/#", "p?x", "a/%2e", ".git/config"):
            with self.assertRaises(ValueError):
                read(path, 20)
        for limit in (0, -1, True, 10**9):
            with self.assertRaises(ValueError):
                read("README.md", limit)
        for tag in ("", "/x", "a/b..c", "abc/.git", "tag?ref=main", "foo%2fbar", None):
            with self.assertRaises(ValueError):
                upstream.resolve(REPO, tag)
        self.assertEqual(upstream.resolve(REPO, HEAD), HEAD)
        self.open.assert_not_called()

    def test_truncated_oversized_missing_and_failed_responses(self):
        read = upstream.reader(REPO, HEAD)
        for response in (reply(b"abcd", 6), reply(b"abcde")):
            self.open.return_value = response
            with self.assertRaises(ValueError):
                read("README.md", 4)
        for code in (404, 301, 403, 500):
            self.open.side_effect = HTTPError("https://bad.invalid", code, "fixture-token", {}, BytesIO())
            with self.assertRaises(FileNotFoundError if code == 404 else ValueError) as failure:
                read("README.md", 4)
            self.assertNotIn("fixture-token", str(failure.exception))
        self.open.side_effect = TimeoutError("fixture-token")
        with self.assertRaises(ValueError) as failure:
            upstream.latest(REPO)
        self.assertNotIn("fixture-token", str(failure.exception))

    def test_latest_and_annotated_tag(self):
        self.open.side_effect = [reply(RELEASE), reply(reference("tags/v1.0.0", TAG, "tag")),
                                 reply(dict(sha=TAG, object=dict(type="commit", sha=OLD)))]
        self.assertEqual(upstream.resolve(REPO, "latest"), OLD)
        self.assertTrue(self.requests[1].full_url.endswith("/git/ref/tags/v1.0.0"))
        self.assertTrue(self.requests[2].full_url.endswith("/git/tags/" + TAG))

    def test_bad_release_or_ref_cannot_use_default_branch_as_fallback(self):
        for release in (dict(RELEASE, draft=True), dict(RELEASE, prerelease=True), {}, [],
                        b'{"draft":false,"draft":true}', b'not JSON'):
            self.open.return_value = reply(release)
            with self.assertRaises(ValueError):
                upstream.latest(REPO)
        self.open.return_value = reply(reference())
        with self.assertRaises(ValueError):
            upstream.resolve(REPO, "main")
        self.assertTrue(self.requests[-1].full_url.endswith("/git/ref/tags/main"))

    def test_tag_loops_fail_after_a_bounded_number_of_calls(self):
        repeated = dict(sha=TAG, object=dict(type="tag", sha=TAG))
        self.open.side_effect = [reply(reference("tags/v1", TAG, "tag")), *(reply(repeated) for _ in range(4))]
        with self.assertRaises(ValueError):
            upstream.resolve(REPO, "v1")
        self.assertEqual(self.open.call_count, 5)

    def test_only_public_canonical_repository_can_authorize(self):
        for repo in (dict(META, private=True), dict(META, full_name="other/garden"), {}):
            self.open.return_value = reply(repo)
            with self.assertRaises(ValueError):
                upstream.verify_publication(REPO, OLD)

    def test_default_head_and_ancestor(self):
        self.open.side_effect = [reply(META), reply(reference()), reply(META), reply(reference()),
                                 reply(dict(status="ahead", merge_base_commit=dict(sha=OLD)))]
        upstream.verify_publication(REPO, HEAD)
        upstream.verify_publication(REPO, OLD)
        self.assertTrue(self.requests[-1].full_url.endswith(f"/compare/{OLD}...{HEAD}?per_page=1&page=2"))

    def test_release_branch_requires_the_published_tag_commit(self):
        self.open.side_effect = [reply(META), reply(reference()), reply(dict(status="diverged")),
                                 reply([RELEASE]), reply(reference("tags/v1.0.0", OLD))]
        upstream.verify_publication(REPO, OLD)

    def test_fork_sha_and_unpublished_tags_do_not_prove_ownership(self):
        self.open.side_effect = [reply(META), reply(reference()),
                                 reply(dict(status="ahead", merge_base_commit=dict(sha=TAG))),
                                 reply([dict(RELEASE, draft=True), dict(RELEASE, prerelease=True), RELEASE]),
                                 reply(reference("tags/v1.0.0", HEAD))]
        with self.assertRaisesRegex(ValueError, "default branch"):
            upstream.verify_publication(REPO, OLD)
        self.assertEqual(self.open.call_count, 5)


if __name__ == "__main__":
    unittest.main()
