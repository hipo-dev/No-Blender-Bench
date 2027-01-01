# Pure Code · v2.1.0

Can an agent turn a prompt into a video by computing the pixels itself? Pure Code gives the agent Python 3.11, NumPy 1.26.4, math and random. A host encodes its RGB arrays. The agent has no renderer, drawing library, external assets or tools.

[Programs and results](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.1.0/pure-core-v2.1.0.zip) · [Video archives and Parquet](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.1.0) · [Reference videos](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.0.0) · [Paper, section 6](https://github.com/hipo-dev/No-Blender-Bench/blob/v2.1.0/paper/paper.pdf)

The agent made one submission for each of the 1,000 existing generation prompts. We retained the original 50 pilot results and ran the other 950 once. The pilot sampled prompts where both reference workflows succeeded. The complete cohort includes failures on all routes. The fixed-scene and editing experiments are unchanged.

## Verify locally

Use Python 3.11+ with NumPy. In this directory run the following commands. The second also checks downloaded archives. Neither command executes a submitted program or contacts a model.

```sh
python3 check.py
python3 check.py /path/to/downloads/pure-F-*.zip /path/to/downloads/pure-recheck.zip
```

## Data manifest

Version v2.1.0, January 1, 2027. Sara Ji led the experiment design, orchestration, evaluation and analysis. Keep task IDs as strings. Join on task and route where applicable. The base dataset uses the same identifiers.

| File | Rows | Coverage |
|---|---:|---|
| [programs.csv](programs.csv) | 1,000 | F001 through F1000, pilot and review eligibility flags, brief, model, source and prompt hashes |
| [programs.zip](programs.zip) | 1,000 | All first submissions, including failures, named F001-pure.py and so on |
| [attempts.csv](attempts.csv) | 3,000 | One row per prompt and workflow. Routes are pure, v16 (CodeRender Trace) and blender (Cycles) |
| [summary.csv](summary.csv) | 24 | All attempts, pilot, extension and five categories across three routes |
| [videos.csv](videos.csv) | 935 | 915 primary and 20 recheck MP4s. Use cohort to separate them |
| [archives.csv](archives.csv) | 11 | ZIP sizes, member counts and SHA-256 digests |
| [reviews.csv](reviews.csv) | 540 | 532 primary and 8 recheck presentations, including order, original votes and image hashes |
| [blind.csv](blind.csv) | 266 | 133 prompts × 2 references, with both orders in each row |
| [preferences.csv](preferences.csv) | 6 | Three criteria against two references |
| [sensitivity.csv](sensitivity.csv) | 21 | Diagnostic attempts using the same program bytes |
| [sensitivity-summary.csv](sensitivity-summary.csv), [sensitivity-blind.csv](sensitivity-blind.csv), [sensitivity-preferences.csv](sensitivity-preferences.csv) | 24, 270, 6 | Alternative tables after substituting only those 21 attempts |

The ten primary ZIPs pure-F-01.zip through pure-F-10.zip each span 100 consecutive prompt IDs. Each playable video is named like F001-pure.mp4. The other 85 primary attempts have no video. The archive pure-recheck.zip is separate. The original F-01.zip through F-10.zip contain the reference clips. Video and program hashes in attempts.csv identify their original bytes.

## Measurement

Append the brief directly to [instruction.txt](instruction.txt), preserving the trailing newline. Seed 17. Each program returned 120 frames of 1024 × 1024 RGB at 24 fps. The offline worker allowed 900 seconds and 12 GiB per job with four encoding threads. [render.py](render.py) reads a program from standard input and writes movie.mp4 using FFmpeg on PATH. **Treat submissions as untrusted code.** Use a disposable offline sandbox with resource limits, no credentials, no host mounts and an empty working directory. The syntax check alone cannot isolate a program.

All three workflows delivered on 828 prompts. The mean of writing plus execution time on these prompts was 142.2 s for Pure Code, 94.8 s for Trace and 278.6 s for Cycles. The summary fields write, execute, time, median, cost and pure_faster use shared successes within each subset. Per-delivery metrics divide totals including failures by that workflow's deliveries. Projected prices use USD 8, 0.40 and 40 per million uncached input, cached input and output tokens respectively, plus USD 2.856 per execution hour. These estimates exclude judging and do not represent an invoice.

## Blind model comparisons

The frozen panel contains 150 F prompts. For 133 with all three videos, GPT-6.3 Astra compared Pure Code to each reference twice, reversing order. It also authored the programs. These are model preferences. There were no human ratings.

Each image is a 4-column sheet of 20 frames at zero-based indices 3, 9, …, 117, resized to 288 px and JPEG encoded at quality 92 with OpenCV 4.11.0. The [sheet builder](https://github.com/hipo-dev/No-Blender-Bench/blob/v2.1.0/frames.py) shows the sampling procedure. Image bytes may vary by platform. The judge template uses A, B for order and a JSON-quoted brief. In reviews.csv, pure_side identifies the hidden method after scoring. A and B are the original choices, T is no clear preference and U is unassessable.

In blind.csv the two characters record Pure first then Pure second. P means Pure Code and R the named reference. For each axis, exclude a pair if either order was U. Score P as 1, R as 0 and T as 0.5. Average both orders within each prompt, then average prompts. The pure, ref and tie counts require agreement in both orders. The changed column counts disagreements. The 95% percentile intervals resample prompts 10,000 times while retaining both orders.

## Checker diagnostic

The frozen checker rejected 21 programs for naming a local variable or function load. A separate review ruled out file access and allowed that local identifier in those unchanged programs. Twenty delivered. F669 still failed. The diagnostic total is 935, with 845 shared successes. Two additional panel prompts contributed eight more judgments. Keep the primary 915 and diagnostic 935 results separate.

The [release notice](https://github.com/hipo-dev/No-Blender-Bench/blob/v2.1.0/NOTICE.md) applies. No new license is granted. The extension contains synthetic videos only.

## Exact judge inputs

[Download the 405 frame sheets](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.1.0/pure-sheets.zip). Each JPEG filename is its SHA-256 digest followed by .jpg. Use a_sha256 and b_sha256 in reviews.csv to reconstruct each presentation, including the eight diagnostic presentations. The Parquet package mirrors all 12 CSV tables and includes the source code in pure_programs. The full asset checklist is available in [SHA256SUMS](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.1.0/SHA256SUMS).
