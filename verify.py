"""Check release integrity, scoring invariants and optionally downloaded video shards."""
from evaluate import ROOT, rows, require, score_runs, judgments
from frames import normalize
import sys
import hashlib
import zipfile
import json
from collections import Counter
from pathlib import Path


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(paths):
    for line in (ROOT/"SHA256SUMS").read_text().splitlines():
        sha, name = line.split("  ", 1)
        require(digest(ROOT / name) == sha, name)
    tasks = {r["task"]: r for r in rows(ROOT/"tasks.csv")}
    require(Counter(t[0] for t in tasks) == {"F":1000,"S":1000,"E":1000}, "task coverage")
    require(len(set(r["revision"] for r in rows(ROOT/"sources.csv"))) == 1000, "source coverage")
    require(set(Counter(t["design"] for t in tasks.values() if t["track"]=="S").values()) == {10}, "designs")
    attempts = {(r["task"],r["route"]):r["delivered"] for r in rows(ROOT/"numbers.csv")}
    instructions = json.loads((ROOT/"instructions.json").read_text())
    seen = set()
    with zipfile.ZipFile(ROOT/"programs.zip") as z:
        for r in rows(ROOT/"programs.csv"):
            k, a = r["task"], r["route"]
            seen.add((k,a))
            prompt = instructions[k[0]][a] + tasks[k]["prompt"]
            require(hashlib.sha256(prompt.encode()).hexdigest() == r["prompt_sha256"], k)
            require(hashlib.sha256(z.read(r["member"])).hexdigest() == r["sha256"], k)
        require(len(z.namelist()) == len(seen) == 4000, "program count")
    require(seen == {pair for pair in attempts if pair[0][0] in "FE"}, "program coverage")
    movies = list(rows(ROOT/"videos.csv"))
    require(len(movies)==3898 and {(r["task"],r["route"]) for r in movies} ==
            {k for k,v in attempts.items() if v=="1" and k[0][0]!="E"}, "video coverage")
    archives = {r["file"]:r for r in rows(ROOT/"archives.csv")}
    require(Counter(r["archive"] for r in movies) == {k:int(r["videos"]) for k,r in archives.items()}, "archives")
    for path in map(Path,paths):
        require(digest(path)==archives[path.name]["sha256"], path.name)
        with zipfile.ZipFile(path) as z:
            selected = [r for r in movies if r["archive"] == path.name]
            require(z.namelist() == [r["member"] for r in selected], path.name)
            for r in selected:
                require(hashlib.sha256(z.read(r["member"])).hexdigest()==r["sha256"],r["member"])
    for k,n,ratio in [("F",902,2.931),("E",954,1.007),("S",1000,2.39)]:
        data = score_runs(ROOT/"numbers.csv", k)
        require(data["both"]==n and abs(data.get("serial", data["execution"])["blender_over_code"]-ratio)<.005,k)
    votes = judgments(ROOT/"cross22.csv")
    require(sum(v["n"] for v in votes.values())==1200 and votes["F/use"]["gemini"]==.54,"votes")
    a = dict(use="A", realism="T", adherence="U")
    b = dict(use="B", realism="T", adherence="B")
    require([r["code_score"] for r in normalize(a,b).values()]==[1,.5,None], "order normalization")
    print(f"Verified core files, 3,000 conditions, 4,000 programs and {len(paths)} of 20 video archives.")


if __name__ == "__main__":
    main(sys.argv[1:])
