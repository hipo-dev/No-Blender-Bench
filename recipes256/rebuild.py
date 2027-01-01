"""Recreate a verified 2048-square master, then encode the study input."""

import hashlib
import importlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import cv2 as cv
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rebuild(task, source, output, ffmpeg):
    if not re.fullmatch(r"E(?:0[0-9]{2}|100)", task):
        raise ValueError("Unknown task")
    spec = json.loads((HERE / "recipes.json").read_text())[task]
    if digest(source) != spec["sha256"]:
        raise ValueError("Source mismatch")
    cv.setNumThreads(1)
    cv.ocl.setUseOpenCL(False)
    scene_module = importlib.import_module(task)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        root = Path(scratch)
        # Some historical readers expect this basename, even for Ogg files.
        shutil.copyfile(source, root / "source.video")
        (root / "meta.json").write_text(json.dumps(spec))
        scene = scene_module.Scene(root)
        master = root / "master.mp4"
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "2048x2048",
            "-r",
            "24",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-qp",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "3",
            "-bf",
            "0",
            "-g",
            "24",
            "-keyint_min",
            "1",
            "-sc_threshold",
            "0",
            "-x264-params",
            "rc-lookahead=0:sync-lookahead=0:mbtree=0",
            "-force_key_frames",
            f"expr:eq(n,{spec['onset']})",
            "-movflags",
            "+faststart",
            "-n",
            str(master),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            with proc.stdin:
                for index in range(120):
                    frame = scene.reference(index)
                    if frame.shape != (2048, 2048, 3) or frame.dtype.name != "uint8":
                        raise ValueError(f"Unexpected frame format at {index}")
                    proc.stdin.write(frame.tobytes())
            if proc.wait():
                raise RuntimeError("Master encoding failed")
        if digest(master) != spec["master"]:
            raise ValueError(
                "Master mismatch. Check CPU, Python packages and FFmpeg 7.0.2."
            )
        subprocess.run(
            [
                ffmpeg,
                "-loglevel",
                "error",
                "-nostdin",
                "-threads",
                "2",
                "-i",
                str(master),
                "-vf",
                "scale=256:256:flags=area",
                "-an",
                "-threads",
                "1",
                "-c:v",
                "libx264",
                "-crf",
                "24",
                "-n",
                str(output),
            ],
            check=True,
        )


if __name__ == "__main__":
    rebuild(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
