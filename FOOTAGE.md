# Retrieve the 1,000 Commons originals

The benchmark does not host real footage. This tool reads the original files directly from Wikimedia Commons. Use Python 3.11 or later and curl. No accounts or API keys are needed. Read [NOTICE.md](NOTICE.md) and the individual terms in [sources.csv](sources.csv) before use. Download only the files you are entitled to use. The benchmark does not grant training or redistribution rights.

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

## Rebuild or verify the silent inputs

Use `--clips` with the download command or on a verified cache. FFmpeg must support libx264. On Linux x86-64 we tested the FFmpeg 7.0.2 static binary from imageio-ffmpeg 0.6.0. Other builds can give different bytes.

```sh
python3 fetch_originals.py footage --task E519 --offline --clips
```

To select a specific binary, add `--ffmpeg /path/to/ffmpeg`. Only verified files go into `footage/inputs/`. The program never executes agent submissions.

| Tasks | What the script checks |
|---|---|
| E001 through E100 | Original SHA-256 and historical source interval. These 256 × 256 inputs involved scene-specific transformations, including moving crops or stabilization. The interval alone cannot recover them. If you already have an authorized processed input, place it in `footage/inputs/E007.mp4` or its corresponding path. The tool verifies its archived Git blob ID. Otherwise it reports `requires-legacy-input`. |
| E101 through E1000 | Original SHA-256, recorded start time, 120 frames at 24 fps, fit within 384 × 384, no audio. The tool checks the encoded MP4 against the experiment SHA-256. It can retry an identical encode because the encoder may produce different bytes. Set `--clip-attempts 1` for a single pass. A mismatch is reported and the candidate is discarded. |

A run with `--all --clips` on a fresh machine will therefore report incomplete inputs. The ordinary `--all` command only requests originals. Use the same verified input for both workflows. A matching input does not guarantee reproduction of model outputs, timings or judgments.

## Provenance

[originals.csv](originals.csv) joins [sources.csv](sources.csv) by task. Each URL names a media file. Each revision identifies a description page. The release uses the study's original-file SHA-256 values to distinguish file versions. The Commons SHA-1 and byte count come from the file metadata. For the first 100 tasks the start and span are historical source-window metadata and the final clip identifier is a Git blob. For the other 900 the start, dimensions and clip hash match the original editing ledger.

We resolved all 1,000 media records and tested downloads for E085, E106, E107, E171, E300 and E519. No full 63 GB transfer or all-task regeneration is claimed. Future upstream availability can change. Run `python3 -B test_originals.py` for offline tests.
