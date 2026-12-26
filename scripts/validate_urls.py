#!/usr/bin/env python3
"""Check that every download URL in plugins.json is still reachable.

HEAD-requests each pinned URL. 403/405 responses count as reachable (some
vendors reject HEAD but serve GET). Used by the scheduled CI job; run
locally with:  python scripts/validate_urls.py

With `--changed-since REF` only the URLs that are new or different compared
with REF's plugins.json are checked. CI gates on that run: a PR may not pin a
URL that does not answer. The result holds only for the moment of the run,
since a rolling upstream tag can replace its assets afterwards.

Exit status is 1 when any URL is dead so a local run is loud. The check of
every URL is `continue-on-error` in CI because this checks third-party uptime, not
this repo's code: rolling upstream tags (e.g. baconpaul/airwin2rack
`DAWPlugin`) replace their assets on every build, and a vendor outage
should not block unrelated merges. Failures are surfaced as workflow
annotations and in the job summary instead; `update-manifest.yml` is the
job that actually re-pins drifted URLs.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HEAD_OK_ERRORS = (403, 405)  # servers that reject HEAD but serve GET


def check_url(name: str, platform: str, url: str) -> str | None:
    """Return an error string if the URL looks dead, else None."""
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "Mozilla/5.0 (compatible; CI-Check/1.0)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print(f"✓ {name} ({platform}): {resp.status}")
            return None
    except urllib.error.HTTPError as e:
        if e.code in HEAD_OK_ERRORS:
            print(f"~ {name} ({platform}): {e.code} (may still work)")
            return None
        print(f"✗ {name} ({platform}): HTTP {e.code}")
        return f"{name} ({platform}): HTTP {e.code}"
    except (OSError, http.client.HTTPException) as e:
        # URLError is an OSError; a read timeout arrives as a bare TimeoutError.
        reason = getattr(e, "reason", None) or e
        print(f"✗ {name} ({platform}): {reason}")
        return f"{name} ({platform}): {reason}"


def pinned_urls(data: dict) -> list[tuple[str, str, str]]:
    """Every (plugin name, platform, URL) the manifest pins."""
    pins: list[tuple[str, str, str]] = []
    for category in data.get("plugins", {}).values():
        for plugin in category:
            name = plugin.get("name", "Unknown")
            for platform, entry in plugin.get("urls", {}).items():
                url = entry.get("url") if isinstance(entry, dict) else entry
                if url:
                    pins.append((name, platform, url))
    return pins


def manifest_at(ref: str) -> dict:
    return json.loads(
        subprocess.check_output(
            ["git", "show", f"{ref}:plugins.json"], cwd=REPO, encoding="utf-8"
        )
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check pinned download URLs.")
    parser.add_argument(
        "--changed-since",
        metavar="REF",
        help="check only URLs that REF's plugins.json does not already pin",
    )
    args = parser.parse_args(argv)

    data = json.loads((REPO / "plugins.json").read_text(encoding="utf-8"))
    pins = pinned_urls(data)
    if args.changed_since:
        known = {url for _, _, url in pinned_urls(manifest_at(args.changed_since))}
        pins = [pin for pin in pins if pin[2] not in known]

    failures = [error for pin in pins if (error := check_url(*pin))]
    checked = len(pins)

    print(f"\n{checked} URLs checked, {len(failures)} failed")
    if failures:
        print("\nFailed URLs:")
        for failure in failures:
            print(f"  - {failure}")
        report_to_actions(checked, failures)
        if args.changed_since:
            print(
                "Re-pin the failed URLs to live files: "
                "python scripts/download-plugins.py --check-updates --apply"
            )
        return 1
    return 0


def report_to_actions(checked: int, failures: list[str]) -> None:
    """Surface failures in the GitHub Actions UI (no-op outside Actions)."""
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    for failure in failures:
        print(f"::warning title=Dead plugin URL::{failure}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    with open(summary, "a", encoding="utf-8") as fh:
        fh.write(f"## Plugin URL check: {len(failures)} of {checked} dead\n\n")
        fh.writelines(f"- {failure}\n" for failure in failures)
        fh.write(
            "\nRe-pin via `python scripts/download-plugins.py --check-updates --apply`"
            " (or wait for the Monday `update-manifest` PR).\n"
        )


if __name__ == "__main__":
    sys.exit(main())
