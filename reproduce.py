"""Prepare NBB editing inputs and optionally replay both archived programs per task."""
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

import fetch_originals as sources

ROOT = sources.ROOT
DOCKER = ["docker", "run", "--rm", "--platform=linux/amd64", "--read-only",
          "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=512",
          "--tmpfs=/tmp:rw,nosuid,nodev,size=2g,mode=1777", "-e", "HOME=/tmp",
          "-e", "OPENBLAS_NUM_THREADS=1", "-e", "PYTHONDONTWRITEBYTECODE=1"]
PREP = """FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    python3-venv curl ca-certificates ffmpeg && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /venv && /venv/bin/pip install --no-cache-dir {deps}
ENTRYPOINT ["/venv/bin/python", "-B", "/tools/fetch_originals.py", "/data", "--clips"]
"""
RUNNER = """FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg libxi6 libxxf86vm1 libxrender1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 libgomp1 \
    libdbus-1-3 libxext6 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==1.26.4 opencv-python-headless==4.11.0.86 {deps}
RUN python -c "import cv2{smoke}"
WORKDIR /tmp
"""


def build(which, recipe):
    tag = "nbb-" + which + ":" + hashlib.sha256(recipe.encode()).hexdigest()[:12]
    subprocess.run(["docker", "build", "--platform=linux/amd64", "-t", tag, "-"],
                   input=recipe.encode(), check=True)
    return tag


def validate_release():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if sources.sha(ROOT / name) != digest:
            raise ValueError(f"Release checksum mismatch for {name}")


def load_programs(ids):
    index = {(r["task"], r["route"]): r for r in sources.read("programs.csv")}
    result = {}
    with zipfile.ZipFile(ROOT / "programs.zip") as z:
        for k in ids:
            for route in ("pixel", "blender"):
                r = index[k, route]
                code = z.read(r["member"])
                if hashlib.sha256(code).hexdigest() != r["sha256"]:
                    raise ValueError(f"Program mismatch for {k} {route}")
                result[k, route] = code
    return result


def replay(image, route, clip, code, movie, user):
    # Only the single verified input and submission cross stdin. Each attempt
    # gets a fresh empty export directory, no network and no other study data.
    name = "nbb-" + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(dir=movie.parent) as scratch:
        cmd = DOCKER + ["-i", "--network=none", "--memory=8g", "--user", user, "--name", name,
                        "-v", f"{ROOT / 'examples/edit.py'}:/runner.py:ro",
                        "-v", f"{scratch}:/export:rw", image, "sh", "-ec",
                        ('python -B /runner.py "$1" "$2" >/dev/null && '
                        'test -f movie.mp4 && test ! -L movie.mp4 && cp movie.mp4 /export/result.mp4'),
                        "run", route, str(len(clip))]
        try:
            proc = subprocess.run(cmd, input=clip + code, timeout=635, check=False, stdout=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", name], check=False, capture_output=True)
            return "timeout"
        if proc.returncode in (125, 126, 127):
            raise RuntimeError("Docker could not launch the isolated runner")
        out = Path(scratch) / "result.mp4"
        if proc.returncode or out.is_symlink() or not out.is_file() or not out.stat().st_size:
            return "no-output"
        out.rename(movie)
        return "produced"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true")
    group.add_argument("--task", nargs="+")
    p.add_argument("--new-encode", action="store_true", help="Use separate single-thread inputs for E101 onward")
    p.add_argument("--replay", action="store_true", help="Execute both archived submissions in offline containers")
    p.add_argument("--plan", action="store_true", help="Check task and program coverage without Docker or downloads")
    args = p.parse_args()
    records = {r["task"]: r for r in sources.manifest()}
    ids = list(records) if args.all else args.task
    if not ids or len(set(ids)) != len(ids) or not set(ids) <= records.keys():
        p.error("Expected unique editing task IDs")
    validate_release()
    programs = load_programs(ids) if args.replay else {}
    mode = "replication" if args.new_encode else "historical"
    print(f"{len(ids)} tasks, {len(programs)} programs, mode {mode}", flush=True)
    if args.plan:
        return 0
    if not shutil.which("docker"):
        p.error("Install Docker with Linux amd64 support")
    folder = args.directory.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    user = f"{os.getuid()}:{os.getgid()}" if hasattr(os, "getuid") and os.getuid() else "65534:65534"
    if user == "65534:65534" and os.name == "posix":
        p.error("Run as a regular user with access to Docker")
    deps = " ".join((ROOT / "requirements-inputs.txt").read_text().splitlines())
    prep = build("inputs", PREP.format(deps=deps))
    with tempfile.TemporaryDirectory() as tmp:
        # Avoid exposing the checkout or other files to a networked container.
        for n in ["fetch_originals.py", "originals.csv", "sources.csv"]:
            shutil.copyfile(ROOT / n, Path(tmp) / n)
        shutil.copytree(ROOT / "recipes256", Path(tmp) / "recipes256")
        subprocess.run(DOCKER + ["--user", user, "-v", f"{tmp}:/tools:ro", "-v", f"{folder}:/data:rw",
                                  prep, *(["--new-encode"] if args.new_encode else []),
                                  *(["--all"] if args.all else ["--task", *ids])], check=True)
    if not args.replay:
        return 0
    images = {route: build(route, RUNNER.format(deps="bpy==4.5.3" if route == "blender" else "",
                                               smoke=", bpy" if route == "blender" else ""))
              for route in ("pixel", "blender")}
    output = Path(tempfile.mkdtemp(prefix=mode + "-", dir=folder))
    print("Replay folder", output, flush=True)
    missing = 0
    with (output / "attempts.csv").open("x", newline="") as report:
        w = csv.writer(report)
        w.writerow(["task", "route", "input_kind", "input_sha256", "program_sha256", "status",
                    "local_wall_s_with_container", "movie_sha256"])
        for k in ids:
            new = args.new_encode and records[k]["recipe"] == "scale384"
            src = folder / ("replication" if new else "inputs") / (k + ".mp4")
            if src.is_symlink() or (not new and not sources.match_clip(src, records[k])):
                raise ValueError(f"Invalid cache entry for {k}")
            clip = src.read_bytes()
            for route, image in images.items():
                program = programs[k, route]
                movie = output / f"{k}-{route}.mp4"
                start = time.monotonic()
                status = replay(image, route, clip, program, movie, user)
                elapsed = time.monotonic() - start
                missing += int(status != "produced")
                w.writerow([k, route, "new-encode" if new else "verified", hashlib.sha256(clip).hexdigest(),
                            hashlib.sha256(program).hexdigest(), status, round(elapsed, 3),
                            sources.sha(movie) if movie.exists() else ""])
                report.flush()
                print(k, route, status, flush=True)
    print(f"{missing} attempts without a movie. See {output / 'attempts.csv'}")
    return 2 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
