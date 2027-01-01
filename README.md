# No Blender Bench

**Do Coding Agents Need Blender for Video Generation?**

[Paper (PDF)](https://no-blender-bench.code-vision-model.com/paper.pdf?v=50) · [Watch the film](https://no-blender-bench.code-vision-model.com/film-pure-01.mp4) · [Compare videos](https://no-blender-bench.code-vision-model.com/) · [Data dictionary](DATA_MANIFEST.md)

[![Video Generation without Blender. Mean time for Pure Code, CodeRender and Blender Cycles on 828 matched prompts.](paper/teaser.png)](paper/overview.pdf)

A coding agent wrote programs using only Python and NumPy to compute pixels. **915 of 1,000 programs produced playable videos** without a graphics engine. Each tile shows one Pure Code attempt. A cross marks a failure. [Full-size figure](paper/overview.pdf) · [Preprint](paper/paper.pdf)

## Pure Code · v2.1.0

[Experiment and scoring](pure-code/README.md) · [Programs and results](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.1.0/pure-core-v2.1.0.zip) · [Video downloads](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.1.0) · [Model ratings](pure-code/reviews.csv)

| Workflow | Playable out of 1,000 | Mean time on 828 shared successes | Estimated USD per delivery |
|---|---:|---:|---:|
| Pure Code | 915 | 142.2 s | 0.249 |
| CodeRender Trace v16 | 941 | 94.8 s | 0.204 |
| Blender Cycles | 957 | 278.6 s | 0.341 |

Time includes writing and execution. Costs include failed attempts. On 133 prompts with all three outputs in the frozen review panel, the model gave Pure Code a use preference score of 41.7% against Trace and 58.6% against Cycles. The generator also served as judge. Run `python3 pure-code/check.py` with NumPy installed to reproduce these comparisons.

The extension reuses the original generation prompts. The two-workflow results below retain their own denominators, including the 902 prompts with both Trace and Cycles outputs.

## Quick start

Use Python 3.11 or newer in a checkout of this repository. The first three commands require no models, API keys or packages.

```sh
python3 bench.py check
python3 bench.py inputs sample --sample
python3 bench.py result F043
python3 bench.py scores
```

[Run your own comparison](GUIDE.md) · [Sources and example credits](SOURCES.md) · [Verify the archive](DATA_MANIFEST.md)

## Reproduce the 1,000 editing tasks

[Download the replay kit](https://github.com/hipo-dev/No-Blender-Bench/releases/download/bench-cli-v1.2.0/nbb-quickstart-1.2.0.zip) · [Instructions and validation](FOOTAGE.md) · [Original file index](originals.csv)

Review [source terms](NOTICE.md) and the archived programs first. On a Linux x86-64 host with Docker and Python 3.11+, try two examples or run the full comparison.

```sh
python3 reproduce.py footage --task E001 E519 --replay
python3 reproduce.py footage --all --new-encode --replay
```

The second command fetches 1,000 originals from Wikimedia Commons and replays both archived programs per task offline. E001–E100 use the exact historical inputs. For E101–E1000, `--new-encode` creates a separate single-thread replication with the same source windows. Omit that flag for strict historical checks. The original two-thread encoder can produce different bytes and strict mode stops before replay if any file differs. These runs measure local execution. They cannot recreate the original model calls, costs, timings or judgments.

For source downloads alone, use `python3 fetch_originals.py footage --all` with curl. Allow 63.2 GB for originals and additional space for outputs.

## Benchmark release v2.0.0

[Quick start with CLI](https://github.com/hipo-dev/No-Blender-Bench/releases/download/bench-cli-v1.2.0/nbb-quickstart-1.2.0.zip) · [Ten Parquet tables](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.0.0/nbb-parquet-v2.0.0.zip)

To use Hugging Face Datasets locally, extract the Parquet archive, install `datasets` and run this inside the extracted folder.

```python
from datasets import load_dataset
tasks = load_dataset("parquet", data_files={"test": "data/tasks.parquet"}, split="test")
assert len(tasks) == 3000
```

The split name loads the whole table. It includes development examples and repeated scene designs. For held-out results, use the protocol below.

[Download the frozen data core](https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.0.0/nbb-core-v2.0.0.zip) · [Video archives](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.0.0) · [Evaluation protocol](PROTOCOL.md) · [Rights and exclusions](NOTICE.md)

| Track | Conditions | Released material |
|---|---:|---|
| F · Text generation | 1,000 | Briefs, instructions, 2,000 submissions, Trace implementation and 1,898 videos |
| S · Fixed scenes | 1,000 | 100 designs × 10 settings, geometry digests and 2,000 videos |
| E · Footage editing | 1,000 | Source references, edit requests, instructions and 2,000 submissions. No footage or edited clips |

The 3,000 rows in [tasks.csv](tasks.csv) describe conditions. Both workflows delivered on 2,856 of them. The 100 extra test designs in the measurement tables are separate. The 4,000 [programs](programs.zip) include failed attempts. Treat generated code as untrusted. See [the isolated demo](DEMO.md) before executing any example.

### Start with one pair

After extracting the frozen core ZIP, run these commands from its root with Python 3.11 or later. The checks and statistics use only the standard library.

```sh
python3 verify.py
python3 evaluate.py
python3 statistics_check.py
```

The current checkout also includes the quick-start tools. The videos are separate release assets, totaling 6.83 GB. To watch the steam train pair, download just the first generation shard. The [video index](videos.csv) maps every output to its archive and SHA-256.

```sh
curl -fL -o F-01.zip https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.0.0/F-01.zip
python3 verify.py F-01.zip
unzip F-01.zip 'F043-*.mp4'
```

For all 20 shards, run `python3 download.py videos`. Use the [archive manifest](archives.csv) to check file sizes and hashes. The repository itself stays small. The two generation videos for a prompt were made independently. Use S for a matched scene comparison.

## What the measurements cover

Both workflows use code. **Code** is the workflow that runs without Blender. The two programs can choose different geometry and motion for a text prompt. Only the fixed-scene experiment holds those inputs constant.

| Task | Timing sample | Code | Blender | Blender / Code |
|---|---|---:|---:|---:|
| Text to video | 902 paired deliveries out of 1,000 prompts | 94.76 s | 277.77 s | 2.93× |
| Fixed-scene rendering | 100 designs × 10 settings | 24.61 s | 58.81 s | 2.39× |
| Real-footage editing | All 1,000 paired attempts | 131.53 s | 132.39 s | 1.007× |

Generation and editing include writing and execution. Rendering measures two CPU pipelines. CodeRender Raster ran first in one continuous process, while the Cycles adapter rebuilt the scene each frame. The 95% interval for the editing ratio includes 1.

CodeRender Trace delivered **941** playable files per 1,000 prompts and Cycles delivered **957**. Charging failed attempts to successful deliveries gives estimated costs of $0.204 and $0.341 per playable file at the study prices, a 40.1% saving. A playable file can miss the brief.

## Download the measurements

| File | Rows | Unit |
|---|---:|---|
| [numbers.csv](numbers.csv) | 6,000 | One workflow attempt per task, two workflows per condition |
| [replay22.csv](replay22.csv) | 1,100 | One paired render, including 100 additional designs created after the renderer was frozen |
| [cross22.csv](cross22.csv) | 1,200 | One pair and criterion, with two presentation orders per judge |

The 1,000 main renders appear in both timing files. The 400 judged pairs are a subset of the measured tasks. Join on `task` as described in the [data dictionary](DATA_MANIFEST.md).

## Check the generation result

Run this example from the repository root with Python 3. It uses only the standard library.

```python
import csv
from collections import defaultdict

pairs = defaultdict(dict)
with open("numbers.csv", newline="", encoding="utf-8") as file:
    for row in csv.DictReader(file):
        if row["task"].startswith("F"):
            pairs[row["task"]][row["route"]] = row

both = [p for p in pairs.values() if p["v16"]["delivered"] == p["blender"]["delivered"] == "1"]
assert (len(pairs), len(both)) == (1000, 902)
for field in ("execution_s", "serial_s"):
    code, blender = [sum(float(p[arm][field]) for p in both) for arm in ("v16", "blender")]
    print(field, round(blender / code, 2))

def cost(arm):
    rows = [p[arm] for p in pairs.values()]
    return sum(float(r["projected_usd"]) for r in rows) / sum(int(r["delivered"]) for r in rows)

print(f'Estimated saving per playable file: {1 - cost("v16") / cost("blender"):.1%}')
```

## Interpreting model judgments

Astra wrote both generation programs and also served as one judge. Gemini reviewed the same anonymized frame sheets. On 150 text prompts the Code scores for intended use were 69.7% with Astra and 54.0% with Gemini. Ties receive half credit. These scores describe model choices. Human preferences and visual equivalence remain untested.

## Version history

[v2.1.0](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.1.0) adds Pure Code, its checker audit and the updated preprint. The [previous preprint](https://github.com/hipo-dev/No-Blender-Bench/tree/nbb-preprint-v1.1.0/paper) and [v2.0.0 benchmark](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v2.0.0) remain available.

v2.0.0 adds the condition index, synthetic videos, source references, programs, implementation and evaluation tools. [v1.0.0](https://github.com/hipo-dev/No-Blender-Bench/releases/tag/v1.0.0) remains available. Its three result tables are byte-identical. No new license is granted.
