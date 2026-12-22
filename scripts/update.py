"""Optional read-only check of the public GitHub release. Never imports project code."""
from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import urllib.request
from pathlib import Path

REPO = "DanielLambo/fintech-doctor-skill"
ENDPOINT = f"https://api.github.com/repos/{REPO}/releases/latest"
LIMIT = 512 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("unexpected redirect")


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}", value):
        raise ValueError("unexpected release version")
    return tuple(map(int, value.lstrip("v").split(".")))


def latest():
    req = urllib.request.Request(ENDPOINT, headers={"Accept": "application/vnd.github+json",
                                                     "User-Agent": "fintech-doctor-update"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=8) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("release response too large")
    release = json.loads(data)
    if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
        raise ValueError("expected a published stable release")
    tag = release.get("tag_name")
    version(tag)
    # Treat release notes as untrusted text. Display only short, printable
    # bullet summaries. Never evaluate them or open URLs.
    notes = release.get("body")
    highlights = []
    if isinstance(notes, str):
        for line in notes.splitlines():
            if line.startswith(("- ", "* ")) and line.isprintable():
                text = line[2:162].replace("**", "").strip()
                if text and not any(x in text for x in ("http", "`", "<", ">")):
                    highlights.append(text)
                if len(highlights) == 3:
                    break
    return tag, highlights


def main(args):
    parser = argparse.ArgumentParser(prog="fintech-doctor update", description=__doc__, allow_abbrev=False)
    parser.add_argument("--check", required=True, action="store_true",
                        help="contact api.github.com once to check for a newer stable release")
    parser.parse_args(args)
    try:
        installed = (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip()
        local = version(installed)
        tag, highlights = latest()
        remote = version(tag)
    except (ValueError, OSError, http.client.HTTPException, RecursionError):
        print("Could not verify the latest stable release. Check network access to api.github.com "
              "or try again later. No files changed.", file=sys.stderr)
        return 1
    print(f"Installed: {installed}\nLatest release: {tag}")
    if remote > local:
        for item in highlights:
            print(f"  • {item}")
        print("Update available. Review the release notes and save local changes before updating manually.")
    elif remote == local:
        print("Up to date.")
    else:
        print("Installed version is ahead of the latest release.")
    print(f"Release notes: https://github.com/{REPO}/releases/tag/{tag}")
    return 0
