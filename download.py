"""Fetch only requested public GitHub release shards and verify before use."""
import argparse
import hashlib
import shutil
import tempfile
import ssl
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from evaluate import ROOT, require, rows

URL = "https://github.com/hipo-dev/No-Blender-Bench/releases/download/v2.0.0/"


def check(path, record):
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == record["sha256"], path.name)


def fetch(url, tmp):
    try:
        with urllib.request.urlopen(url, timeout=120) as response, tmp.open("xb") as dst:
            shutil.copyfileobj(response, dst)
    except urllib.error.URLError as exc:
        # Some Python installations lack a CA bundle. Use the OS trust store
        # through curl and still require the archive digest before installing.
        if not isinstance(exc.reason, ssl.SSLCertVerificationError) or not shutil.which("curl"):
            raise
        subprocess.run(["curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                        "-fsSL", "--retry", "3", "--max-time", "1200",
                        "--output", str(tmp), url], check=True)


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
            fetch(URL+name, tmp)
            check(tmp, row)
            tmp.replace(output)
        print(name, "verified", flush=True)


if __name__ == "__main__":
    main()
