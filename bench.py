"""No Blender Bench public tasks. Pure Python quick start. Never runs a submission."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from evaluate import ROOT, ROUTES, rows, require


def make_inputs(tasks, ids, out):
    require(all(k in tasks for k in ids), "Unknown task")
    out.mkdir(parents=True, exist_ok=False)
    prefixes = json.loads((ROOT / "instructions.json").read_text())
    text_hashes = {(r["task"],r["route"]):r["prompt_sha256"] for r in rows(ROOT / "programs.csv")}
    sources = {r["task"]:r for r in rows(ROOT / "sources.csv")}
    for k in ids:
        task = tasks[k]
        track = task["track"]
        folder = out/k
        folder.mkdir()
        (folder/"brief.txt").write_text(task["prompt"], encoding="utf-8")
        if track == "S":
            (folder/"settings.json").write_text(json.dumps(task, indent=2))
            continue
        if k in sources:
            (folder/"source.json").write_text(json.dumps(sources[k], indent=2))
        for arm in ROUTES[track]:
            payload = (prefixes[track][arm] + task["prompt"]).encode()
            require(hashlib.sha256(payload).hexdigest() == text_hashes[k,arm], k)
            (folder/(arm+".txt")).write_bytes(payload)
    print(f"{len(ids)} task folders written. E requires separately cleared footage. S contains settings only.")


def report(task):
    attempts = [r for r in rows(ROOT/"numbers.csv") if r["task"] == task]
    require(len(attempts)==2, task)
    for r in attempts:
        r["video"] = next((dict(archive=x["archive"], member=x["member"]) for x in rows(ROOT/"videos.csv")
                            if x["task"]==task and x["route"]==r["route"]),None)
        r["program"] = next((x["member"] for x in rows(ROOT/"programs.csv")
                             if x["task"]==task and x["route"]==r["route"]), None)
    print(json.dumps(dict(attempts=attempts, judgments=[r for r in rows(ROOT/"cross22.csv")
                                                     if r["task"]==task]), indent=2))


def movie_check(path, width, height):
    """Decode each frame and check the declared rate. No network sources."""
    import cv2 as cv
    require(path.is_file() and path.suffix.lower() == ".mp4", "Local MP4 required")
    cap = cv.VideoCapture(str(path.resolve()), cv.CAP_FFMPEG)
    try:
        require(cap.isOpened() and abs(cap.get(5) - 24) < .01, "Expected 24 fps")
        for i in range(120):
            ok, img = cap.read()
            require(ok and img.shape == (height,width,3), f"Bad frame {i}")
        require(not cap.read()[0], "Extra frames")
    finally:
        cap.release()
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(required=True, dest="command")
    cmds.add_parser("check")
    cmds.add_parser("scores")
    inputs = cmds.add_parser("inputs")
    inputs.add_argument("output", type=Path)
    mode = inputs.add_mutually_exclusive_group(required=True)
    mode.add_argument("--task", nargs="+")
    mode.add_argument("--sample", action="store_true")
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--track", choices=ROUTES)
    cmds.add_parser("result").add_argument("task")
    movie = cmds.add_parser("video")
    movie.add_argument("task")
    movie.add_argument("file", type=Path)
    args = p.parse_args()
    tasks = {r["task"]:r for r in rows(ROOT/"tasks.csv")}
    if args.command == "inputs":
        ids = args.task or (["F043","S013","E007"] if args.sample else
                            [k for k in tasks if args.all or k.startswith(args.track)])
        require(len(set(ids))==len(ids), "Duplicate task")
        make_inputs(tasks, ids, args.output)
    elif args.command == "result":
        report(args.task)
    elif args.command == "video":
        track = tasks[args.task]["track"]
        if track == "E":
            r = next(r for r in rows(ROOT/"sources.csv") if r["task"]==args.task)
            w,h = int(r["width"]),int(r["height"])
        else:
            w = h = {"F":1024,"S":512}[track]
        print(json.dumps(dict(task=args.task, width=w, height=h, frames=120, fps=24,
                              sha256=movie_check(args.file,w,h), delivered=1)))
    else:
        script = "evaluate.py" if args.command == "scores" else "verify.py"
        subprocess.run([sys.executable, "-B", str(ROOT/script)], check=True)


if __name__ == "__main__":
    main()
