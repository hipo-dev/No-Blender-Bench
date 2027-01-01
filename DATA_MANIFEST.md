# Data dictionary

## Pure Code extension · v2.1.0 · 2027-01-01

Sara Ji led the experiment, orchestration, evaluation and analysis. The [extension manifest](pure-code/README.md) covers 1,000 generated programs, 915 primary videos, 532 blind model presentations, 21 diagnostic attempts, 20 diagnostic videos and 8 additional presentations. The new preprint and Figure 1 use the Pure Code mosaic and the three-way timing cohort of 828. The former preprint remains at `nbb-preprint-v1.1.0`. No new task IDs were added. No original measurement, program, clip or judgment was replaced.

## Original benchmark

Version **v2.0.0** preserves the three v1.0.0 measurements below. The [project page](https://no-blender-bench.code-vision-model.com/#data) serves the same files. Counts exclude header rows. The measurements and model judgments are frozen. There are no human ratings. Verify the files with `shasum -a 256 -c SHA256SUMS` or `sha256sum -c SHA256SUMS`.

## Previous paper and Figure 1

The January 1, 2027 preprint tag `nbb-preprint-v1.1.0` includes the anonymous manuscript (`paper/paper.pdf`) and one figure in two formats (`paper/overview.pdf` and `paper/teaser.png`). The mosaic shows frame 61 of each of the 941 playable CodeRender generation videos, plus 59 failure markers. The five enlarged frames are F170, F365, F043, F095 and F039. No measurements or annotations changed.

## numbers.csv

The key is `(task, route)`. Each of 3,000 task IDs occurs twice. Treat IDs as strings, preserving leading zeroes and suffixes.

| Task prefix | Code route | Blender route | Time field for the main result |
|---|---|---|---|
| F · generation | `v16` (CodeRender Trace v16) | `blender` (Cycles) | `serial_s` where both delivered |
| S · fixed scene | `S22` (CodeRender Raster v22) | `Cycles` | `execution_s` on all 1,000 conditions |
| E · editing | `pixel` (direct array operations) | `blender` (compositor) | `serial_s` on all 1,000 conditions |

- `delivered` equals 1 for a playable file and 0 for a failed delivery.
- `author_s`, `execution_s` and `serial_s` are seconds spent writing, running and doing both in sequence. Scene timing excludes shared export and final encoding. Empty values are inapplicable.
- `tokens` records the token total. `projected_usd` is a modeled cost per attempt. The generation estimate uses $2.856 per CPU worker-hour and $8, $0.40 and $40 per million fresh input, cached input and output tokens. The total token count alone cannot reconstruct the price breakdown.
- For the time ratio, divide summed Blender seconds by summed Code seconds over the same rows. For projected cost per playable file, include all attempts in the numerator and count only deliveries in the denominator.

## replay22.csv

One row per `task`. The 1,000 `main` rows match the S tasks in numbers.csv. The 100 `transfer` rows cover additional designs. Use `design` to group repeated settings and `group` for the design family. The paired time columns are `s22_seconds` and `cycles_seconds`.

The fields `use_orders`, `realism_orders` and `adherence_orders` record Astra choices on 50 development examples and the 100 additional designs. Empty cells mark unjudged cases. They are not ties.

## cross22.csv

The key is `(task, axis)`. The `set` field distinguishes 150 generation pairs (F), 100 edits (E), 50 development renders (development) and 100 additional designs (transfer). The `stratum` identifies the sampling group. Each pair has three axes covering intended use, visual realism and adherence to the brief.

Each `astra` and `gemini` cell gives two decisions. Code appeared first in the first presentation and second in the other. The letters already identify the chosen workflow.

| Letter | Meaning | Code score |
|---|---|---:|
| X | Code | 1 |
| T | Tie | 0.5 |
| B | Blender | 0 |

Average the two scores within a pair before averaging over pairs for the chosen axis. For example, XB and TT both score 0.5, but only XB flips. Agreement compares the judges' letters for the same presentation, counting identical ties. Both judges saw 20 sampled frames per output in each order. These comparisons cannot measure human preference or resolve every temporal artifact.

## Benchmark materials · v2.0.0

The root contains the core package. Release assets contain the video ZIPs. Every CSV has a header. Join task records by the full ID including any condition suffix. Keep failures in the attempt table. No new annotations were collected for this release.

| File | Contents |
|---|---|
| tasks.csv | 3,000 main conditions. F has 1,000 text prompts. E includes 100 initial tasks and 50 requests applied to 18 sources each. S has 100 designs and 10 configurations per design. Category is supplied where recorded. |
| sources.csv | 1,000 E records. The revision points to the archived Commons description. Credit and terms are recorded provenance. For E001–E100 the original clip reference is a Git blob ID. E101–E1000 record start seconds and cached clip SHA-256. Width and height describe the input to the program. Blank fields are unavailable. |
| instructions.json | Nested by track and route. Append the exact user prompt without a separator to obtain the submitted text. Editing also required a source contact sheet, omitted here. |
| programs.csv, programs.zip | 4,000 original Python submissions named TASK-ROUTE.py. Two for each F and E task. Includes exact text-prompt and source hashes. parses reports Python 3.12 syntax parsing only. Eight programs failed this check. |
| tokens.csv | 2,000 F rows with input, cached input and output counts. The cached count is included in total input. |
| archives.csv, videos.csv | 20 ZIP archives, 3,898 MP4 members. Join file to archive. File names are case-sensitive. S route names S22 and Cycles map to lowercase suffixes. All outputs have 120 frames at 24 fps. F uses 1024 × 1024 and S uses 512 × 512. |
| reference.json, strata.json | Published model-comparison summary statistics and sampling counts by generation and editing stratum. Each count pair gives eligible and sampled cases. |
| studio/, examples/ | Trace source, two archived F005 programs, the Cycles host and an editing host. |
| judge.txt, frames.py | Frame-sheet prompt and two-order preparation and scoring tools. |

For S, yaw and light are rotation parameters in degrees. Span multiplies the camera span. Seed is the recorded scene seed. geometry_sha256 identifies the ordered frame manifest for the final measured pair. These settings require the original geometry to render. The S renderer and full scene assets are excluded. The transfer set has only evaluation records in this release.

The main measurement ledger covers 5,851 playable outputs and 149 failed attempts. All delivered F and S videos are included. None of the 1,953 delivered E videos or their input footage is distributed here. The fixed-scene sample contains repeated measurements on the same designs. Cluster by design for uncertainty estimates.

## Companion tools v1.0.0

The main checkout adds bench.py, GUIDE.md, SOURCES.md and source_index.csv to the frozen core. Run bench.py check to verify the checkout. The source index has 1,000 rows joined by task with sources.csv. Additional tools and the Pulse film link leave v2.0.0 program bytes, videos, measurements, decisions and task IDs unchanged.

## Companion tools v1.1.0

The public checkout and nbb-originals-v1.1.0.zip add originals.csv with 1,000 Commons records, fetch_originals.py, test_originals.py and FOOTAGE.md. The filenames use task IDs E001 through E1000 plus the original extension. The downloader writes media only on the requesting user's machine. No footage, training permission or new annotations are included. The study measurements stay frozen at v2.0.0.

## Companion tools v1.2.0

The repository and quickstart archive include 100 reference modules named recipes256/E001.py through E100.py, their shared decoder, master encoder and recipes.json. The latter maps task IDs to original hashes, historical rank, keyframe position and master SHA-256. The remaining 900 use the scale384 recipe in fetch_originals.py. The controller reproduce.py can replay 2,000 archived editing programs. Local files use task IDs under originals, inputs or replication. Each replay has a fresh folder with attempts.csv and task-route.mp4 names. Replication outputs have no new annotations. No study results, licenses or judgments changed.
