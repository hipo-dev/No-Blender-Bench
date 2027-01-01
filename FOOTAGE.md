# Retrieve the 1,000 Commons originals

The benchmark does not host real footage. This tool reads the original files directly from Wikimedia Commons. Use Python 3.11 or later and curl. No accounts or API keys are needed for the Commons downloads. Read [NOTICE.md](NOTICE.md) and the individual terms in [sources.csv](sources.csv) before use. Download only the files you are entitled to use. The benchmark does not grant training or redistribution rights.

From the extracted source kit or repository root, run

```sh
python3 fetch_originals.py footage --all
```

Allow at least 65 GB of free space for the 63,195,536,674 bytes of original video. The files are full recordings and may include audio. The benchmark used silent five-second inputs. **A downloaded original and a benchmark input are different files.**

## Start small

```sh
python3 fetch_originals.py footage --all --dry-run
python3 fetch_originals.py footage --task E085 E519
python3 fetch_originals.py footage --task E085 E519 --offline
```

- Originals land in `footage/originals/E519.webm` and equivalent task paths. Each file must match its recorded size and SHA-256. The script does not follow redirects or accept a different upload under the same title.
- Each run writes a fresh `footage/report-*.csv` with credit, terms, page revision, direct URL and verification status. Refer to the source page for full attribution and any other applicable conditions. Document the excerpt and edits if you share a permitted derivative.
- Rerun the same command to recheck completed files and resume interrupted transfers. Use one process per directory. The client waits between files and stops on HTTP 401, 403, 429 or 503. Respect any upstream restrictions. If a complete file or a .part file fails verification, inspect it and move it aside before retrying. Check the pinned page and media history for an unavailable original. The script never substitutes another video.
- `--offline` verifies the local cache without downloading. Exit 0 means all requested checks passed. Exit 1 means at least one original was missing or failed. Exit 2 after processing means one or more requested experiment inputs could not be verified. Invalid arguments also exit 2.

## Reconstruct inputs and replay the programs

Use the [full tool kit](https://github.com/hipo-dev/No-Blender-Bench/releases/download/bench-cli-v1.2.0/nbb-quickstart-1.2.0.zip) or a clean checkout. Run from its root as a regular user with Docker Engine and Python 3.11+ on Linux x86-64. Allow at least 85 GB of free disk space for sources, images and results. Use a dedicated empty cache directory. Review the code first. The original programs include failed attempts.

```sh
python3 reproduce.py footage --all --replay --plan
python3 reproduce.py footage --task E001 E519 --replay
python3 reproduce.py footage --all --new-encode --replay
```

The plan checks the kit, IDs and 2,000 program hashes without downloading footage. Omit `--replay` to prepare inputs only. Docker uses the network for dependency installation and source retrieval. Each archived submission runs separately without network access. The controller passes the same input bytes to both programs and writes one row per attempt in a fresh results directory. Check `attempts.csv` for input kind, hashes, output status and local wall time. A produced movie has not been assessed for perceptual quality. A missing movie is reported even when the historical run also failed. Exit 2 after replay means some attempts did not produce a movie. The frozen measurements in numbers.csv include a separate code-writing stage. Rerunning an archived program does not repeat that stage or reproduce model judgments.

### Which input did I get?

| Tasks | Strict mode (default) | With `--new-encode` |
|---|---|---|
| E001–E100 | Run the original per-scene transforms, verify the 2048 × 2048 master SHA-256 and the 256 × 256 MP4 Git blob ID. | The same checks. |
| E101–E1000 | Check the archived SHA-256 after two-thread encoding. A mismatch blocks replay. | Write a separate single-thread encode under `replication/`. Mark it `new-encode` and check all 120 frames, size and rate. The historical hash is not claimed. |

The first series uses different crops, camera tracks, stabilization and time sampling. Each Python module under `recipes256/` exposes only the reference path needed to generate the input. A source span can be longer or shorter than five seconds. The master uses FFmpeg 7.0.2 and the preview uses Ubuntu 24.04 FFmpeg 6.1.1 with area resampling. The other 900 use the original offsets and a fit within 384 × 384. All clips are silent and run for five seconds at 24 fps.

Strict mode keeps only matching inputs in `inputs/`. For the last 900, the historical variable bitrate encoder can make different decisions across identical runs. The downloader tries up to three times. Never substitute a new encode into a historical comparison. The replication mode uses a consistent single-thread setting across all 900 and checks any existing replication file against a fresh encode. Neither setting changes the public study tables.

### Native input reconstruction

For input preparation without Docker, use a separate Python 3.11 environment with Ubuntu 24.04 FFmpeg 6.1.1 and curl. The master and extension encoder comes from imageio-ffmpeg 0.6.0. For another path use `--preview-ffmpeg` for the final 256-pixel encode or `--ffmpeg` for the 384-pixel series.

```sh
python3 -m venv .inputs
.inputs/bin/python -m pip install -r requirements-inputs.txt
.inputs/bin/python fetch_originals.py footage --all --clips
.inputs/bin/python fetch_originals.py footage --task E001 E519 --offline --clips
```

Only the native downloader supports `--offline` and `--clip-attempts`. Use a local cache of verified original files. No source videos or edited outputs ship with the tool kit.

### Validation and provenance

We retrieved and rebuilt E001–E100 from Commons. All 100 master digests and all 100 final Git blob IDs matched. We checked all 900 other archived clips against their recorded SHA-256 values. On a separate fresh-source check of 13 extension cases, 10 matched within three historical encoding attempts. E198, E535 and E673 did not. All 13 single-thread test encodes repeated consistently on the test host. We have not redownloaded all 900 or replayed all 2,000 submissions for this release.

[originals.csv](originals.csv) joins [sources.csv](sources.csv) by task ID. URLs identify files and revision IDs identify Commons description pages. Historical availability can change. The script never substitutes another upload. Run `python3 -B test_originals.py` to check the retrieval logic without footage.
