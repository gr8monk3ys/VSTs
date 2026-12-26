"""Integration tests for the verifying download_file() and main() flow."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from free_vst_plugins import cli as dlp


def _write_fixture(template: Path, dest: Path, base_url: str, mac_hash: str) -> None:
    text = (
        template.read_text(encoding="utf-8")
        .replace("MOCKURL", base_url)
        .replace("MAC_HASH", mac_hash)
    )
    dest.write_text(text, encoding="utf-8")


def test_download_file_verifies_correct_hash(mock_server, tmp_path) -> None:
    body = b"a-real-installer"
    url = mock_server.add("/fakesynth-mac.dmg", body)
    expected = mock_server.sha256_of("/fakesynth-mac.dmg")

    out_path = tmp_path / "fakesynth.dmg"
    ok = dlp.download_file(url, out_path, "FakeSynth", expected, "self")

    assert ok is True
    assert out_path.read_bytes() == body


def test_download_file_aborts_and_unlinks_on_mismatch(mock_server, tmp_path) -> None:
    mock_server.add("/fakesynth-mac.dmg", b"actual-content")
    bad_expected = "f" * 64

    out_path = tmp_path / "fakesynth.dmg"
    with pytest.raises(dlp.ChecksumMismatch):
        dlp.download_file(
            mock_server.url_for("/fakesynth-mac.dmg"),
            out_path,
            "FakeSynth",
            bad_expected,
            "self",
        )

    assert not out_path.exists(), "partial/bad file must be removed on mismatch"


def test_download_file_reverifies_cached_file(mock_server, tmp_path) -> None:
    body = b"a-real-installer"
    url = mock_server.add("/fakesynth-mac.dmg", body)
    expected = mock_server.sha256_of("/fakesynth-mac.dmg")

    out_path = tmp_path / "fakesynth.dmg"
    out_path.write_bytes(b"corrupted-cached-bytes")  # wrong content already on disk

    ok = dlp.download_file(url, out_path, "FakeSynth", expected, "self")

    assert ok is True
    assert out_path.read_bytes() == body, (
        "cached bad file should have been redownloaded"
    )


def test_main_exits_nonzero_when_any_download_mismatches(
    mock_server, fixtures_dir, tmp_path, monkeypatch
) -> None:
    mock_server.add("/fakesynth-mac.dmg", b"actual")
    fake_plugins = tmp_path / "plugins.json"
    _write_fixture(
        fixtures_dir / "plugins-with-hashes.json",
        fake_plugins,
        mock_server.base_url,
        "f" * 64,  # deliberately wrong
    )

    download_dir = tmp_path / "out"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "download-plugins.py",
            "--platform",
            "macos",
            "--dir",
            str(download_dir),
            "--plugins-json",
            str(fake_plugins),
            "--synths",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        dlp.main()
    assert exc.value.code != 0
    # The bad file must have been deleted.
    assert not (download_dir / "fakesynth-mac.dmg").exists()


def test_only_filter_skips_non_matching_plugins(
    mock_server, fixtures_dir, tmp_path, monkeypatch
) -> None:
    body = b"real-bytes"
    mock_server.add("/fakesynth-mac.dmg", body)
    fake_plugins = tmp_path / "plugins.json"
    _write_fixture(
        fixtures_dir / "plugins-with-hashes.json",
        fake_plugins,
        mock_server.base_url,
        mock_server.sha256_of("/fakesynth-mac.dmg"),
    )

    download_dir = tmp_path / "out"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "download-plugins.py",
            "--platform",
            "macos",
            "--dir",
            str(download_dir),
            "--plugins-json",
            str(fake_plugins),
            "--only",
            "does-not-match-anything",
        ],
    )
    dlp.main()
    assert not (download_dir / "fakesynth-mac.dmg").exists()

    # A matching (case-insensitive substring) filter downloads it.
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "download-plugins.py",
            "--platform",
            "macos",
            "--dir",
            str(download_dir),
            "--plugins-json",
            str(fake_plugins),
            "--only",
            "fakesy",
        ],
    )
    dlp.main()
    assert (download_dir / "fakesynth-mac.dmg").read_bytes() == body


def test_verify_mode_reports_mismatch_without_downloading(
    mock_server, fixtures_dir, tmp_path, monkeypatch
) -> None:
    body = b"the-real-installer"
    mock_server.add("/fakesynth-mac.dmg", body)
    fake_plugins = tmp_path / "plugins.json"
    _write_fixture(
        fixtures_dir / "plugins-with-hashes.json",
        fake_plugins,
        mock_server.base_url,
        mock_server.sha256_of("/fakesynth-mac.dmg"),
    )

    download_dir = tmp_path / "out"
    download_dir.mkdir()
    (download_dir / "fakesynth-mac.dmg").write_bytes(b"tampered!")

    argv = [
        "download-plugins.py",
        "--platform",
        "macos",
        "--dir",
        str(download_dir),
        "--plugins-json",
        str(fake_plugins),
        "--verify",
    ]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        dlp.main()
    assert exc.value.code == 1
    # Verify never mutates the file — it only reports.
    assert (download_dir / "fakesynth-mac.dmg").read_bytes() == b"tampered!"

    # With the correct bytes on disk, --verify exits 0.
    (download_dir / "fakesynth-mac.dmg").write_bytes(body)
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        dlp.main()
    assert exc.value.code == 0


def test_main_survives_cp1252_stdout_and_prints_skip_note(
    fixtures_dir, tmp_path, monkeypatch
) -> None:
    # Windows gives redirected/piped stdout the ANSI code page, which cannot
    # encode the box-drawing and arrow characters main() prints.
    import io
    import json

    manifest = json.loads(
        (fixtures_dir / "plugins-with-hashes.json").read_text(encoding="utf-8")
    )
    manifest["plugins"]["synths"][0]["note"] = "Windows build is behind a form"
    fake_plugins = tmp_path / "plugins.json"
    fake_plugins.write_text(json.dumps(manifest), encoding="utf-8")

    raw = io.BytesIO()
    cp1252_stdout = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", cp1252_stdout)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "download-plugins.py",
            "--platform",
            "windows",
            "--dir",
            str(tmp_path / "out"),
            "--plugins-json",
            str(fake_plugins),
        ],
    )
    dlp.main()
    cp1252_stdout.flush()
    out = raw.getvalue().decode("cp1252")
    assert "FakeSynth - not available for windows" in out
    assert "Windows build is behind a form" in out


def test_dir_option_expands_a_tilde(monkeypatch, tmp_path, fixtures_dir, capsys):
    """PowerShell and `--dir=~/x` hand the tilde over unexpanded."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    manifest = fixtures_dir / "plugins-with-hashes.json"
    monkeypatch.setattr(
        sys,
        "argv",
        # The fixture's one download is for macOS, so a Mac would try to check it.
        [
            "dlp",
            "--verify",
            "--platform",
            "linux",
            "--dir=~/Plugins",
            "--plugins-json",
            str(manifest),
        ],
    )
    with pytest.raises(SystemExit) as exit_info:
        dlp.main()
    assert exit_info.value.code == 0
    assert f"Download directory: {tmp_path / 'Plugins'}" in capsys.readouterr().out


def test_unreachable_remote_manifest_is_reported(monkeypatch, capsys):
    def slow(*_args, **_kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(dlp, "find_local_manifest", lambda: None)
    monkeypatch.setattr(dlp, "fetch_remote_manifest", slow)
    monkeypatch.setattr(sys, "argv", ["dlp", "--list"])
    with pytest.raises(SystemExit) as exit_info:
        dlp.main()
    assert exit_info.value.code == 1
    assert "could not fetch remote manifest: timed out" in capsys.readouterr().out
