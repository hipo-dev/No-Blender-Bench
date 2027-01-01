"""Offline reanalysis of measured outcomes. Run with unoptimized Python 3.11+."""
from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean
import csv
import json
import math
import random

if not __debug__:
    raise SystemExit("Run without -O so that validation is enabled.")
ROOT = Path(__file__).resolve().parent
DATA = ROOT
def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))

def load(name):
    return json.loads((DATA / (name + ".json")).read_bytes())

def interval(sample):
    sample.sort()
    return sample[249], sample[9749]

def times(label, pairs, seed):
    a, b = map(sum, zip(*pairs))
    rng = random.Random(seed)
    values = []
    for _ in range(10000):
        left, right = map(sum, zip(*rng.choices(pairs, k=len(pairs))))
        values.append(right / left)
    lo, hi = interval(values)
    print(f"{label}   {b/a:.4f}x  95% [{lo:.4f}, {hi:.4f}]")
    return b / a

def performance():
    arms = {"F": ("v16", "blender"), "E": ("pixel", "blender"), "S": ("S22", "Cycles")}
    tasks = {r["task"]:r for r in rows("tasks")}
    tasks.update({r["task"]:r for r in rows("replay22") if r["set"]=="transfer"})
    assert len(tasks) == 3100
    all_rows = rows("numbers")
    assert len(all_rows) == 6000
    groups = {x: defaultdict(dict) for x in arms}
    for r in all_rows:
        k = r["task"]
        assert k in tasks and r["route"] not in groups[k[0]][k]
        groups[k[0]][k][r["route"]] = r
    for key, group in groups.items():
        assert len(group) == 1000 and all(set(p) == set(arms[key]) for p in group.values())
        played = Counter(tuple(int(p[a]["delivered"]) for a in arms[key]) for p in group.values())
        print(key, "both, alternative only, Blender only, neither", [played[z] for z in ((1,1),(1,0),(0,1),(0,0))])
        if key == "S":
            continue
        selected = [p for p in group.values() if key == "E" or all(int(r["delivered"]) for r in p.values())]
        for column in ["serial_s", "execution_s"]:
            pairs = [tuple(float(p[a][column]) for a in arms[key]) for p in selected]
            print(column, [round(mean(v),4) for v in zip(*pairs)])
            times(key + " " + column, pairs, 1716)
        if key != "F":
            continue
        totals = []
        counters = {(r["task"],r["route"]): r for r in rows("tokens")}
        assert len(counters) == 2000
        for arm in arms[key]:
            n = sum(int(p[arm]["delivered"]) for p in group.values())
            seconds = charge = cold = 0
            for k, p in group.items():
                r = p[arm]
                u = counters[k, arm]
                i, c, o = (int(u[x]) for x in ("input_tokens", "cached_input_tokens", "output_tokens"))
                assert i + o == int(r["tokens"]) and 0 <= c <= i
                seconds += float(r["serial_s"])
                bill = (8*(i-c) + .4*c + 40*o) / 1e6 + 2.856 * float(r["execution_s"]) / 3600
                assert abs(bill - float(r["projected_usd"])) < 1e-7
                charge += bill
                cold += bill + 7.6*c/1e6
            totals.append((seconds/n, charge/n, cold/n))
            print(arm, n, "playable | s, projected USD, fully uncached USD per playable", totals[-1])
        print("delivery time ratio, cost savings, uncached savings", [b/a if j == 0 else 1-a/b for j,(a,b) in enumerate(zip(*totals))])
    s = rows("replay22")
    assert len(s) == len({r["task"] for r in s}) == 1100
    for label in ("main", "transfer"):
        clustered = defaultdict(list)
        for r in s:
            if r["set"] != label:
                continue
            k = r["task"]
            pair = tuple(float(r[x+"_seconds"]) for x in ("s22", "cycles"))
            if label == "main":
                assert pair == tuple(float(groups["S"][k][a]["execution_s"]) for a in arms["S"])
            clustered[tasks[k]["design"]].append(pair)
        assert len(clustered) == 100
        assert all(len(v) == (10 if label == "main" else 1) for v in clustered.values())
        times("S22 " + label, [tuple(map(sum, zip(*v))) for _, v in sorted(clustered.items())], 171221)

def judges():
    scores = load("reference")
    cells = load("strata")
    values = {"X": 1, "T": .5, "B": 0}
    data = rows("cross22")
    assert len(data) == len({(r["task"], r["axis"]) for r in data}) == 1200
    for panel, n in (("F",150), ("E",100), ("development",50), ("transfer",100)):
        for axis in ("use", "realism", "adherence"):
            block = sorted((r for r in data if r["axis"] == axis and r["set"] == panel), key=lambda r:r["task"])
            assert len(block) == n
            left, right = ["".join(r[a] for r in block) for a in ("astra", "gemini")]
            assert len(left) == len(right) == 2*n
            agree = mean(a == b for a,b in zip(left,right))
            expected = sum(left.count(v)*right.count(v) for v in values)/(2*n)**2
            observed = dict(agreement=agree,kappa=(agree-expected)/(1-expected))
            h = defaultdict(list)
            for r in block:
                h[r["stratum"]].append(tuple(mean(values[v] for v in r[m]) for m in ("astra","gemini")))
            def stats(groups):
                return tuple(sum(sum(p[i] for p in g) for g in groups)/n for i in (0,1))
            a, b = stats(h.values())
            observed.update(astra=a,gemini=b,difference=a-b)
            rng = random.Random(171221)
            boot = [stats([rng.choices(v,k=len(v)) for v in h.values()]) for _ in range(10000)]
            for j, name in enumerate(("astra","gemini","difference")):
                observed[name+"_ci"] = list(interval([x[j] if j < 2 else x[0]-x[1] for x in boot]))
            ref = scores[panel][axis]
            for key,v in observed.items():
                assert v == ref[key], (panel,axis,key,v,ref[key])
            print(panel,axis,"Astra / Gemini / agreement",round(a,4),round(b,4),round(agree,4), "gap CI", observed["difference_ci"])
            if panel=="F" and axis=="use":
                assert sum(cells[z][0] for z in h)==902
                for j,name in enumerate(("astra","gemini")):
                    weighted = (39 + 4/2 + sum(cells[z][0]*mean(x[j] for x in g) for z,g in h.items()))/1000
                    assert math.isclose(weighted, ref["failure_adjusted"][name])
                    print(name,"failure-sensitive score",round(weighted,4))

if __name__ == "__main__":
    performance()
    judges()
    print("Verified the frozen measurement and paired judgment tables.")
