#!/usr/bin/env python3
"""Bundles the llama.cpp engine (llama-server) into an installer.

  usage: fetch_engine.py <dest-dir>      (dest = <runtime>/app/bin; runs on the build runner, which has network)

Uses the same code as the in-app installer (server/localsetup.py): the llama.cpp release is read from the GitHub API
(pinned tag, else latest) and the archive is checked against the sha256 `digest` GitHub publishes. Nothing unverified
ends up in an installer; the build fails instead (it scans the 15 newest published releases for a matching, hash-published asset). The CPU/Metal build is bundled (the app can still fetch a GPU build).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "server"))
import localsetup as ls  # noqa: E402


def main(dest):
    hw = ls.detect_hardware()
    hw["gpu"] = "metal" if (hw["os"] == "macos" and hw["arch"] == "arm64") else "none"
    url, sha, size, name = ls._engine_asset(hw)
    os.makedirs(dest, exist_ok=True)
    arc = os.path.join(dest, name)
    ls._download(url, arc, sha, size)
    ls._extract(arc, dest)
    os.remove(arc)
    print(f"engine bundled: {name} sha256={sha} -> {dest}")


if __name__ == "__main__":
    main(sys.argv[1])
