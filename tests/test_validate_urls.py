"""The gate on URLs a PR adds or changes."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import validate_urls


def _manifest(*urls: str) -> dict:
    entries = {f"p{i}": {"url": url} for i, url in enumerate(urls)}
    return {"plugins": {"synths": [{"name": "Synth", "urls": entries}]}}


def _repo(tmp_path: Path, base: dict, head: dict) -> None:
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
            cwd=tmp_path,
            check=True,
        )

    manifest = tmp_path / "plugins.json"
    manifest.write_text(json.dumps(base))
    git("init", "-q")
    git("add", "plugins.json")
    git("commit", "-qm", "base", "--no-verify", "--no-gpg-sign")
    manifest.write_text(json.dumps(head))


def test_fails_on_a_dead_url_the_change_adds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mock_server
) -> None:
    live = mock_server.add("/live", b"x")
    dead = mock_server.url_for("/dead")
    _repo(tmp_path, _manifest(live), _manifest(live, dead))
    monkeypatch.setattr(validate_urls, "REPO", tmp_path)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    assert validate_urls.main(["--changed-since", "HEAD"]) == 1


def test_ignores_a_dead_url_the_base_already_pins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mock_server
) -> None:
    dead = mock_server.url_for("/dead")
    _repo(tmp_path, _manifest(dead), _manifest(dead))
    monkeypatch.setattr(validate_urls, "REPO", tmp_path)

    assert validate_urls.main(["--changed-since", "HEAD"]) == 0


def test_a_url_that_times_out_is_a_dead_url_not_a_crash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # urllib raises a read timeout bare, not wrapped in URLError.
    def slow(*_args: object, **_kwargs: object) -> None:
        raise TimeoutError("timed out")

    monkeypatch.setattr(validate_urls.urllib.request, "urlopen", slow)
    error = validate_urls.check_url("Synth", "macos", "https://example.invalid/f.dmg")
    assert error == "Synth (macos): timed out"
