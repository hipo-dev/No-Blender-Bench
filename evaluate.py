"""Score paired timing records and two-order model judgments offline."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
ROUTES = {"F": ("v16", "blender"), "E": ("pixel", "blender"), "S": ("S22", "Cycles")}
POINTS = {"X": 1, "B": 0, "T": .5}
AXES = ("use", "realism", "adherence")


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def number(s):
    v = float(s)
    require(math.isfinite(v) and v >= 0, "Invalid time or cost")
    return v


def score_runs(path, track):
    ids = {r["task"] for r in rows(ROOT / "tasks.csv") if r["track"] == track}
    arms = ROUTES[track]
    attempts = {}
    for r in rows(path):
        task, arm = r["task"], r["route"]
        require(task[:1] in ROUTES, task)
        if not task.startswith(track):
            continue
        key = task, arm
        require(task in ids and arm in arms and key not in attempts, key)
        require(r["delivered"] in ("0", "1"), key)
        for field in ("execution_s",) if track == "S" else ("execution_s", "serial_s", "author_s", "projected_usd"):
            number(r[field])
        if track != "S":
            require(abs(float(r["author_s"]) + float(r["execution_s"]) - float(r["serial_s"])) < .01, key)
        attempts[key] = r
    require(len(ids) == 1000 and len(attempts) == 2 * len(ids), "Need both attempts for every task")
    def total(field, tasks, arm):
        return math.fsum(float(attempts[t, arm][field]) for t in tasks)
    wins = [int(total("delivered", ids, a)) for a in arms]
    paired = [t for t in ids if all(attempts[t, a]["delivered"] == "1" for a in arms)]
    sample = paired if track == "F" else ids
    def ratio(field):
        x, y = [total(field, sample, a) for a in arms]
        return {"mean_s": [x / len(sample), y / len(sample)] if sample else None,
                "blender_over_code": y / x if x else None}
    result = dict(routes=arms, delivered=wins, both=len(paired), timing_n=len(sample),
                  execution=ratio("execution_s"))
    if track != "S":
        result.update(serial=ratio("serial_s"),
                      cost_per_delivery=[total("projected_usd", ids, a) / n if n else None
                                         for a, n in zip(arms, wins)])
    return result


def judgments(path):
    samples = defaultdict(list)
    seen = set()
    assignments = {}
    for r in rows(path):
        key = r["task"], r["axis"]
        require(key not in seen and key[1] in AXES, key)
        seen.add(key)
        require(assignments.setdefault(key[0], r["set"]) == r["set"], key)
        a, g = r["astra"], r["gemini"]
        require(all(len(s) == 2 and set(s) <= POINTS.keys() for s in (a, g)), key)
        def points(s):
            return mean(POINTS[c] for c in s)
        samples[r["set"], key[1]].append((points(a), points(g), mean(int(i == j) for i, j in zip(a, g))))
    require(len(seen) == len(assignments) * 3 and seen, "Incomplete criteria")
    return {group + "/" + axis: dict(n=len(v), **dict(zip(("astra", "gemini", "agreement"),
                     (mean(col) for col in zip(*v))))) for (group, axis), v in sorted(samples.items())}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--runs", type=Path, default=ROOT / "numbers.csv")
    cli.add_argument("--track", choices=ROUTES)
    cli.add_argument("--judgments", type=Path)
    a = cli.parse_args()
    out = {k: score_runs(a.runs, k) for k in ([a.track] if a.track else ROUTES)}
    if a.judgments or a.runs == ROOT / "numbers.csv":
        out["judgments"] = judgments(a.judgments or ROOT / "cross22.csv")
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
