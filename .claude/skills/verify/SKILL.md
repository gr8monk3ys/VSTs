---
name: verify
description: Runs the VSTs downloader CLI against the checked-in manifest (list and re-hash modes, no downloads) and builds the catalog page, checking each prints what the feature map says.
---

# Verify the downloader

Never download real plugins or run installers to check a change. Everything
below reads `plugins.json` from the checkout and touches no vendor URL.

Install: `uv sync --frozen`

```sh
P="uv run python scripts/download-plugins.py"
$P --list | grep -n 'Using manifest\|^  Synths\|Effects$\|Instruments$\|Bundles$\|Sample Libraries\|Manual Download'
d=$(mktemp -d)
$P --verify --dir "$d" | tail -1
uv run python scripts/build_site.py --out "$d/site" && grep -o '<title>[^<]*</title>' "$d/site/index.html"
rm -rf "$d"
```

Expected:

- `Using manifest: <checkout>/plugins.json`, then the section headings Synths,
  Effects, Instruments, Bundles, `Sample Libraries (SFZ) - only with --samples`
  and `Manual Download Required`.
- `0 file(s) checked, 0 mismatch(es)` (the folder is empty, so nothing is hashed), exit 0.
- `<title>Free VST Plugins</title>`.

To exercise a real download path (hash match, mismatch, extraction), use the
mock HTTP server the tests use: `uv run pytest tests/test_download_verify.py tests/test_security.py`.

`docs/feature-map.md` lists every other command and what it should print.
Nothing stays running, so there is nothing to stop.
