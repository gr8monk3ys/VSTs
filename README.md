# Free VST Plugins

50 free plugins and 13 sample libraries for macOS, Windows and Linux, downloaded
from their makers with one command. If a file is not the one on record, it is
refused.

[**Browse the catalog**](https://gr8monk3ys.github.io/VSTs/)

[![The catalog page: 49 plugins, 13 sample libraries, all hash-verified, with a filter box and cards for Surge XT, Dexed and OB-Xd](docs/catalog.webp)](https://gr8monk3ys.github.io/VSTs/)

## Quick start

```bash
pipx install git+https://github.com/gr8monk3ys/VSTs.git

free-vst-plugins --list             # what there is for your system
free-vst-plugins --synths           # 13 synths, to ~/Downloads/VST-Plugins
free-vst-plugins --only surge --only dexed
```

Python 3.10 or newer, no dependencies. It downloads installers and never runs
them. Open each `.dmg`, `.pkg`, `.exe` or `.msi` yourself, or unpack the archives
into `~/.vst3/` on Linux, then rescan in your DAW.

A plain `free-vst-plugins` gets every plugin, about 2.7 GB. Sample libraries are
opt-in with `--samples`, about 2.9 GB more.

## Why there is a hash on everything

Vendors move files, upload a new installer under the same address, and now and
then get broken into. A list of links cannot tell you which of those happened. So
[`plugins.json`](plugins.json) pins every download to a SHA-256, and nothing keeps
its real filename until the hash matches.

![Verifying a folder in which the Surge XT installer was swapped for another file: HASH MISMATCH, 1 file checked, 1 mismatch](docs/hash-mismatch.png)

Here the Surge XT installer on disk was swapped for a line of text. `--verify`
re-hashes what you already have and downloads nothing. A normal run does the same
to cached files, and deletes a bad one before fetching it again.

Every Monday a workflow looks for new releases and opens a pull request when an
address or a hash changes. That diff is the moment a new binary gets trusted.

**What the hash does not prove.** All 169 were computed here when the download was
pinned; none came from a vendor. They tell you the file has not changed
since. They do not tell you it was clean that day.

## What is in it

| Kind | Names |
|---|---|
| **Synths** | Surge XT, Dexed, OB-Xd, OB-Xf, Helm, TAL-NoiseMaker, Tyrell N6, Zebralette, Vaporizer2, Podolski, Triple Cheese, JC-303, ChowKick |
| **Effects** | Valhalla Supermassive, Valhalla FreqEcho, OTT, Dragonfly Reverb, BYOD, TDR Nova, Airwindows Consolidated, TAL-Vocoder, CHOW Tape Model, ChowMatrix, ChowPhaser, TAL-Chorus-LX, TAL-Reverb-4, Protoverb, PaulXStretch, Neural Amp Modeler, Gateway (NAM), TONE3000, Youlean Loudness Meter 2, Voxengo SPAN, Graillon 3 Free, TDR Kotelnikov, TDR Molotok, TAL-Dub-X, GATE-12, TIME-12, REEV-R, Valentine, ChowMultiTool, ChromaWidener |
| **Instruments** | Sitala, sfizz, RipplerX, SocaLabs Organ, SocaLabs Piano |
| **Bundles** | MeldaProduction MFreeFXBundle, Cardinal |
| **Sample libraries** | Virtual Playing Orchestra 3 (wave files, standard scripts, performance scripts), Sonatina Symphonic Orchestra 4.0, Karoryfer x bigcat Cello, Karoryfer Bear Sax, Karoryfer Weresax, Karoryfer War Tuba, MTG Solo Saxophones, Ixox Flute, FreePats Button Accordion HN, FreePats Upright Piano KW, Plogue sforzatron |

Of the 50 plugins, all are on macOS, 47 on Windows and 35 on Linux. Another 18,
Vital and Spitfire LABS among them, sit behind an account or a download gate, or
have no release to pin. The manifest names them and gives no address.

<details>
<summary>Using the sample libraries</summary>

Each one is a plain `.zip` or `.7z`, the same for every platform. Unpack it and
load its `.sfz` files in an SFZ player such as [sfizz](https://sfz.tools/sfizz/).
The three Virtual Playing Orchestra archives go into one folder: the wave files
plus either set of scripts.

Licences vary: CC0, CC-BY 4.0, CC Sampling Plus, a mix of CC licences for VPO, and
Taijiguy's freeware Mellotron tapes. Each entry's `license` field says which, and
what credit it asks for.

</details>

<details>
<summary>All the options, and running from a checkout</summary>

```bash
git clone https://github.com/gr8monk3ys/VSTs.git
cd VSTs
python3 scripts/download-plugins.py --list
python3 scripts/download-plugins.py               # every plugin, no sample libraries
python3 scripts/download-plugins.py --samples     # sample libraries only
python3 scripts/download-plugins.py --effects --dir ~/Music/Plugins
python3 scripts/download-plugins.py --verify      # exits 1 on a mismatch
python3 scripts/download-plugins.py --platform windows
```

`--instruments` and `--bundles` work like `--synths`. `--samples` can go next to
any of them, and `--only NAME` reaches a sample library by name.

`scripts/download-plugins.sh` and `scripts/download-plugins.ps1` wrap the same
script for macOS and Windows shells. On Windows the files land in
`%USERPROFILE%\Downloads\VST-Plugins\`.

Installed with `pipx`, the command fetches the latest manifest from this repo. In
a checkout it uses the one on disk.

</details>

<details>
<summary>Adding a plugin, and other maintenance</summary>

Add an entry to `plugins.json` with an address for each platform it ships on, pin
the hashes, then run the checks:

```bash
python3 scripts/download-plugins.py --compute-hashes --in-place
make check
```

`make check` runs what CI runs: the manifest schema, ruff, and pytest against a
local mock server. It needs `uv` and downloads no plugins.

`--check-updates` reports upstream drift for entries with an `update_strategy`:
GitHub releases, u-he, or a stable address whose content is hashed again.
`--apply` writes the new pins back.

The schema and the downloader enforce the same rules. Every address is `https://`,
every filename is a plain name that cannot leave the download folder, and every
entry has a `sha256`. The downloader also refuses a redirect off HTTPS, writes to
a `.part` file that is renamed only after its hash matches, and extracts only the
zips it verified in that run.

| Path | What it is |
|---|---|
| `plugins.json` | the manifest |
| `schemas/plugins.schema.json` | its schema |
| `src/free_vst_plugins/cli.py` | the downloader |
| `scripts/build_site.py` | builds the catalog page |
| `scripts/validate_urls.py` | checks in CI that every address answers |

</details>

## Licence

[MIT](LICENSE) for this repo. Each plugin keeps its own licence. Nothing is hosted
here; every download comes from its maker.

Made by [Lorenzo Scaturchio](https://lscaturchio.xyz).
