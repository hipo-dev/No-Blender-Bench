"""Decode the historical source window without stretching the frame."""

from pathlib import Path
import json
import subprocess
import imageio_ffmpeg
import numpy as np

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1024, 576


def read(path):
    return json.loads(Path(path).read_text())


def frames(r, path, start, span, frames=121, w=W, h=H):
    # Preserve the complete input composition. No stretch or fabricated picture edges.
    filt = (
        f"fps={120 / span:.8f},scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
    )
    cmd = [
        FF,
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "2",
        "-ss",
        str(start),
        "-i",
        str(path),
        "-an",
        "-vf",
        filt,
        "-filter_threads",
        "1",
        "-frames:v",
        str(frames),
        "-pix_fmt",
        "bgr24",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as proc:
        for j in range(frames):
            data = proc.stdout.read(w * h * 3)
            if not data:
                if j < frames - 3:
                    raise ValueError(f"too short {j}")
            elif len(data) != w * h * 3:
                raise ValueError("truncated")
            else:
                a = np.frombuffer(data, "u1").reshape(h, w, 3)
            yield a
        if proc.wait():
            raise ValueError("decode")
