"""Fetch unmodified Commons files by task. No credentials or model calls."""
import argparse
import csv
import hashlib
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
MANIFEST = "cda0121d6f8a6919c3c065ed7b135f2d52da9f90d94c1829c59be838638b0bf9"
AGENT = "NoBlenderBench/2.1 (research replication; https://no-blender-bench.code-vision-model.com/)"
FIELDS = ["task", "source", "input", "file", "sha256", "clip_sha256", "clip_checks", "detail",
          "credit", "revision", "recorded_license", "terms", "file_url"]


class StopRequests(RuntimeError):
    """Honor upstream access restrictions and rate limits."""


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def manifest():
    raw = (ROOT / "originals.csv").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("Unexpected originals.csv. Restore the pinned release.")
    records = read("originals.csv")
    credits = {r["task"]: r for r in read("sources.csv")}
    if len(records) != 1000 or len(credits) != 1000:
        raise ValueError("Incomplete source index")
    for n, r in enumerate(records, 1):
        task = f"E{n:03}"
        c = credits[task]
        url = urlsplit(r["file_url"])
        ext = Path(url.path).suffix.lower()
        if (r["task"] != task or url.scheme != "https" or url.netloc != "upload.wikimedia.org"
                or not url.path.startswith("/wikipedia/commons/") or url.query or url.fragment
                or ext not in (".webm", ".ogv", ".ogg", ".mpg")
                or not re.fullmatch("[0-9a-f]{64}", r["original_sha256"])
                or not c["revision"].endswith("oldid=" + r["revision_id"])
                or any(c[k] != r[k] for k in ("width", "height", "clip_sha256", "git_blob"))):
            raise ValueError(f"Inconsistent source record {task}")
        r.update({k: c[k] for k in ("credit", "revision", "recorded_license", "terms")})
        r["file"] = task + ext
    return records


def verify(path, r):
    if path.stat().st_size != int(r["bytes"]) or sha(path) != r["original_sha256"]:
        raise ValueError(f"Original mismatch at {path}. Inspect the source revision. No file replaced.")


def transfer(r, part):
    # Only connect to the pinned HTTPS host. Never follow redirects to other sites.
    cmd = ["curl", "-q", "--proto", "=https", "--globoff", "--fail", "--silent",
           "--show-error", "--user-agent", AGENT, "--connect-timeout", "30",
           "--max-time", "1800", "--max-filesize", r["bytes"], "--continue-at", "-",
           "--write-out", "%{http_code}", "--output", str(part), r["file_url"]]
    for attempt in range(3):
        p = subprocess.run(cmd, capture_output=True, text=True)
        status = p.stdout.strip()
        if status in {"401", "403", "429", "503"}:
            raise StopRequests(f"HTTP {status}. Stopped. Wait before retrying.")
        if not p.returncode and status in {"200", "206"}:
            return
        if status not in {"000", "500", "502", "504"} and p.returncode not in {18, 28, 56}:
            break
        if attempt < 2:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"HTTP {status}, curl {p.returncode}. {p.stderr.strip()[:240]}")


def original(r, folder, offline):
    path = folder / r["file"]
    part = path.with_suffix(path.suffix + ".part")
    if path.is_symlink() or part.is_symlink():
        raise ValueError("Refusing symlink in source cache")
    if path.exists():
        verify(path, r)
        return path
    if offline:
        raise FileNotFoundError(f"Missing {path}")
    remaining = int(r["bytes"]) - (part.stat().st_size if part.exists() else 0)
    if remaining > 0:
        if shutil.disk_usage(folder).free < remaining + 64 * 1024**2:
            raise StopRequests("Not enough free disk space")
        time.sleep(1)
        transfer(r, part)
    verify(part, r)
    # Publish only verified bytes, and never overwrite an existing file.
    if path.exists():
        raise FileExistsError(path)
    part.rename(path)
    return path


def match_clip(path, r):
    if r["clip_sha256"]:
        return sha(path) == r["clip_sha256"]
    h = hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest() == r["git_blob"]


def clip(r, src, dest, ffmpeg, preview_ffmpeg="ffmpeg", fresh=False):
    fresh = fresh and r["recipe"] == "scale384"
    if fresh:
        dest = dest.parent / "replication"
        dest.mkdir(exist_ok=True)
    path = dest / (r["task"] + ".mp4")
    if path.is_symlink():
        raise ValueError("Refusing symlink in input cache")
    if path.exists() and not fresh:
        if not match_clip(path, r):
            raise ValueError(f"Input mismatch at {path}. Existing file kept.")
        return "verified", sha(path)
    with tempfile.TemporaryDirectory(dir=dest) as td:
        tmp = Path(td) / "candidate.mp4"
        if r["recipe"] == "legacy":
            env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
            subprocess.run([sys.executable, "-I", "-B", str(ROOT / "recipes256/rebuild.py"),
                            r["task"], str(src), str(tmp), preview_ffmpeg],
                           env=env, timeout=1800, check=True)
        else:
            subprocess.run([ffmpeg, "-loglevel", "error", "-nostdin", "-protocol_whitelist", "file",
                            "-threads", "2", "-ss", r["start_s"], "-i", str(src),
                            "-map", "0:v:0", "-an", "-sn", "-dn", "-frames:v", "120",
                            "-vf", "fps=24,scale=384:384:force_original_aspect_ratio=decrease:"
                            "force_divisible_by=2:flags=fast_bilinear,setsar=1",
                            "-threads", "1" if fresh else "2", "-c:v", "libx264", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", "-crf", "20", "-maxrate", "900k",
                            "-bufsize", "900k", "-movflags", "faststart", str(tmp)],
                           timeout=300, check=True)
        got = sha(tmp)
        if fresh:
            # A second encode must reproduce an existing replication cache entry.
            import cv2
            v = cv2.VideoCapture(str(tmp))
            try:
                expected = (int(r["height"]), int(r["width"]), 3)
                if abs(v.get(cv2.CAP_PROP_FPS) - 24) > 0.001:
                    raise ValueError("Unexpected frame rate")
                for index in range(120):
                    ok, frame = v.read()
                    if not ok or frame.shape != expected:
                        raise ValueError(f"Unexpected frame at {index}")
                if v.read()[0]:
                    raise ValueError("Extra frames")
            finally:
                v.release()
            if path.exists():
                if sha(path) != got:
                    raise ValueError("Replication cache mismatch. Existing file kept.")
            else:
                tmp.rename(path)
            return "new-encode", got
        if not match_clip(tmp, r):
            return "hash-mismatch", got
        if path.exists():
            raise FileExistsError(path)
        tmp.rename(path)
        return "verified", got


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, help="Local cache directory")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Select all 1,000 original files")
    group.add_argument("--task", nargs="+", help="For example E007 E519")
    p.add_argument("--dry-run", action="store_true", help="Check metadata only")
    p.add_argument("--offline", action="store_true", help="Never contact Commons")
    p.add_argument("--clips", action="store_true", help="Also check or rebuild experimental inputs")
    p.add_argument("--new-encode", action="store_true",
                   help="Separate single-thread replication for E101 onward, never historical")
    p.add_argument("--ffmpeg", help="FFmpeg for E101 onward (defaults to imageio-ffmpeg, then system)")
    p.add_argument("--preview-ffmpeg", default="ffmpeg", help="FFmpeg 6.1.1 for E001 to E100")
    p.add_argument("--clip-attempts", type=int, default=3, metavar="N",
                   help="Up to N identical encodes for a missing input (default 3)")
    args = p.parse_args()
    if args.new_encode and not args.clips:
        p.error("--new-encode requires --clips")
    if args.clip_attempts < 1:
        p.error("--clip-attempts must be positive")
    records = {r["task"]: r for r in manifest()}
    ids = list(records) if args.all else args.task
    if len(set(ids)) != len(ids) or set(ids) - records.keys():
        p.error("Use unique IDs from E001 through E1000.")
    total = sum(int(records[t]["bytes"]) for t in ids)
    print(f"{len(ids)} originals, {total:,} bytes before caching. See NOTICE.md and sources.csv.")
    if args.dry_run:
        return 0
    if sys.version_info < (3, 11):
        p.error("Python 3.11 or later is required.")
    if not args.offline and not shutil.which("curl"):
        p.error("Install curl first.")
    if args.clips and not args.ffmpeg:
        try:
            import imageio_ffmpeg
            args.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            args.ffmpeg = "ffmpeg"
    if args.clips and any(records[t]["recipe"] == "scale384" for t in ids) and not shutil.which(args.ffmpeg):
        p.error("Install FFmpeg or omit --clips.")
    folder = args.directory.resolve() / "originals"
    folder.mkdir(exist_ok=True, parents=True)
    dest = args.directory.resolve() / "inputs"
    if args.clips:
        dest.mkdir(exist_ok=True)
    good = inputs = fresh = 0
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=args.directory,
                                     prefix="report-", suffix=".csv", delete=False) as f:
        print(f"Report: {f.name}", flush=True)
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for k in ids:
            r = records[k]
            result = dict(r, source="error", input="blocked" if args.clips else "not-requested", clip_sha256="", detail="")
            stop = False
            try:
                path = original(r, folder, args.offline)
                result.update(source="verified", sha256=r["original_sha256"])
                good += 1
                if args.clips:
                    result["input"] = "error"
                    for attempt in range(1, args.clip_attempts + 1):
                        result["clip_checks"] = attempt
                        result["input"], result["clip_sha256"] = clip(r, path, dest, args.ffmpeg, args.preview_ffmpeg, args.new_encode)
                        if result["input"] != "hash-mismatch":
                            break
                    fresh += int(result["input"] == "new-encode")
                    inputs += int(result["input"] == "verified")
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
                result["detail"] = str(exc)
                stop = isinstance(exc, StopRequests)
            writer.writerow(result)
            f.flush()
            print(k, result["source"], result["input"], result["detail"], flush=True)
            if stop:
                break
    print(f"Verified originals {good}/{len(ids)}")
    if args.clips:
        print(f"Verified experiment inputs {inputs}/{len(ids)}")
    if args.new_encode:
        print(f"New encodes (not historical inputs): {fresh}")
    return 1 if good != len(ids) else 2 if args.clips and inputs + fresh != len(ids) else 0


if __name__ == "__main__":
    sys.exit(main())
