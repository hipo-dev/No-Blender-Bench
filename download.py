"""Fetch only requested public GitHub release shards and verify before use."""
import argparse
import hashlib
import shutil
import tempfile
import urllib.request
from pathlib import Path
from evaluate import ROOT, require, rows

URL = "https://github.com/hipo-dev/no-blender-bench-data/releases/download/v2.0.0/"


def check(path, record):
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == record["sha256"], path.name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--task", help="Only fetch the archive for this task")
    args = cli.parse_args()
    files = {r["archive"] for r in rows(ROOT/"videos.csv") if args.task in (None, r["task"])}
    require(files, "No downloadable video for that task")
    args.directory.mkdir(parents=True, exist_ok=True)
    for row in rows(ROOT/"archives.csv"):
        name = row["file"]
        if name not in files:
            continue
        require(Path(name).name == name and name.endswith(".zip"), name)
        output = args.directory / name
        if output.exists():
            check(output, row)
            continue
        with tempfile.TemporaryDirectory(dir=args.directory) as td:
            tmp = Path(td)/name
            with urllib.request.urlopen(URL+name, timeout=120) as response, tmp.open("xb") as dst:
                shutil.copyfileobj(response, dst)
            check(tmp, row)
            tmp.replace(output)
        print(name, "verified", flush=True)


if __name__ == "__main__":
    main()
