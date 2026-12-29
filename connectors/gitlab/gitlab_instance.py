"""Bind the scheduled GitLab credential to one validated HTTPS base URL."""
from __future__ import annotations

import hashlib
from ipaddress import IPv4Address
import re

import apps

# Match raw input. URL parsers can silently discard tabs, newlines or empty delimiters.
BASE = re.compile(r"https://([a-z0-9.-]{1,253})(?::([1-9][0-9]{0,4}))?((?:/[a-z0-9._~-]+)*)/?",
                  re.I | re.ASCII)
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
ROUTES = {"/api/v4/user", "/api/v4/issues", "/api/v4/merge_requests"}


def parse_instance(value: str) -> tuple[str, str]:
    match = BASE.fullmatch(value or "https://gitlab.com")
    if not match:
        raise ValueError("Expected a GitLab HTTPS base URL.")
    host, port, prefix = match.groups()
    host = host.lower()
    labels = host.split(".")
    if not all(LABEL.fullmatch(label) for label in labels):
        raise ValueError("Invalid GitLab host.")
    # Reject ambiguous numeric address spellings such as abbreviated or octal IPv4.
    if all(re.fullmatch(r"[0-9]+|0x[0-9a-f]+", label) for label in labels):
        IPv4Address(host)
    if port and int(port) > 65535:
        raise ValueError("Invalid GitLab port.")
    if any(part in {".", ".."} for part in prefix.split("/")) or prefix.lower().endswith("/api/v4"):
        raise ValueError("Expected an instance root.")
    authority = host if port in (None, "443") else f"{host}:{port}"
    return authority, prefix


class GitLabClient(apps.Client):
    """Use the shared non-redirecting HTTPS transport for these three GET routes only."""

    def __init__(self, instance: str):
        authority, prefix = parse_instance(instance)
        super().__init__("gitlab")
        self.host = authority
        self.prefix = prefix
        self.public = authority == "gitlab.com" and not prefix

    def __call__(self, path, **params):
        if path not in ROUTES or "body" in params:
            raise ValueError("Unexpected GitLab request.")
        return super().__call__(self.prefix + path, **params)

    def account(self, owner: int) -> str:
        # Preserve GitLab.com identities across upgrades and token rotation.
        identity = str(owner) if self.public else f"https://{self.host}{self.prefix}/{owner}"
        return hashlib.sha256(f"gitlab/{identity}".encode()).hexdigest()
