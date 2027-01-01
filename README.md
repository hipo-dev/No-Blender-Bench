# No Blender Bench

**Do Coding Agents Need Blender for Video Generation?**

[Paper (PDF)](https://no-blender-bench.code-vision-model.com/paper.pdf) · [Watch the film](https://no-blender-bench.code-vision-model.com/film-code-17.mp4) · [Compare videos](https://no-blender-bench.code-vision-model.com/) · [Data dictionary](DATA_MANIFEST.md)

How much time does a coding agent save by working without Blender? On 902 prompts where both programs produced playable videos, Blender Cycles took **20.06×** as long to execute. Including the time the agent spent writing each program reduced the ratio to **2.93×**. For edits to real footage, the mean difference was less than a second.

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

This data release contains the three tables, documentation and [checksums](SHA256SUMS). It excludes videos, source footage, renderer code, prompts and private logs. The tables support reanalysis of recorded outcomes. They cannot regenerate the videos. No additional license is granted with this release.
