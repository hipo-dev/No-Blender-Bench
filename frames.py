"""Prepare anonymous two-order review kits. No API calls or automatic uploads."""
import argparse
import json
from pathlib import Path
from evaluate import ROOT, AXES, rows, require, POINTS


def sheet(video, out):
    import cv2 as cv
    import numpy as np
    cv.setNumThreads(1)
    cap = cv.VideoCapture(str(video), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    grid = np.full((1440, 1152, 3), 114, np.uint8)
    try:
        require(cap.isOpened() and abs(cap.get(5) - 24) < .01, "Expected 24 fps")
        for i in range(120):
            ok, frame = cap.read()
            require(ok, "Short or damaged video")
            if i % 6 != 3:
                continue
            h, w = frame.shape[:2]
            r = 288 / max(h, w)
            h, w = round(h * r), round(w * r)
            y, x = divmod(i // 6, 4)
            y, x = y * 288 + (288-h)//2, x * 288 + (288-w)//2
            grid[y:y+h, x:x+w] = cv.resize(frame, (w,h), interpolation=cv.INTER_AREA)
        require(not cap.read()[0], "Expected 120 frames")
    finally:
        cap.release()
    require(cv.imwrite(str(out), grid, [cv.IMWRITE_JPEG_QUALITY, 92]), "JPEG write failed")


def normalize(first, second):
    result = {}
    for axis in AXES:
        x, y = first[axis], second[axis]
        require(x in tuple("ABTU") and y in tuple("ABTU"), "Unknown label")
        s = dict(A="X", B="B", T="T", U="U")[x] + dict(A="B", B="X", T="T", U="U")[y]
        result[axis] = dict(orders=s, code_score=None if "U" in s else sum(POINTS[z] for z in s)/2)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="cmd", required=True)
    p = commands.add_parser("prepare")
    for name in ("task", "code", "blender", "output"):
        p.add_argument(name)
    p.add_argument("--source")
    n = commands.add_parser("score")
    n.add_argument("responses", type=Path, nargs=2)
    a = cli.parse_args()
    if a.cmd == "score":
        print(json.dumps(normalize(*(json.loads(p.read_text()) for p in a.responses)), indent=2))
        return
    brief = {r["task"]: r["prompt"] for r in rows(ROOT/"tasks.csv")}[a.task]
    require(bool(a.source) == a.task.startswith("E"), "Only E requires a source")
    label = ("reference source (do not rate), " if a.source else "") + "A, B"
    prompt = (ROOT/"judge.txt").read_text().replace("{order}", label).replace("{quoted English brief}", json.dumps(brief, ensure_ascii=False))
    root = Path(a.output)
    root.mkdir()
    for idx, pair in enumerate(((a.code, a.blender), (a.blender, a.code)), 1):
        folder = root / str(idx)
        folder.mkdir()
        (folder/"prompt.txt").write_text(prompt)
        if a.source:
            sheet(a.source, folder/"0.jpg")
        for path, letter in zip(pair, "AB"):
            sheet(path, folder/(letter+".jpg"))


if __name__ == "__main__":
    main()
