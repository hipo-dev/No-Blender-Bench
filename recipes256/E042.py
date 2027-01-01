import hashlib
from pathlib import Path
import cv2 as cv
import imageio_ffmpeg as ff
import numpy as np

N, SIZE = (120, 2048)
START, SPAN, FIRST = (24.8, 5.0, 34)
LEFT, TOP, W = (0, 12, 620)


def _capture(root):
    p = Path(root) / "source.video"
    if (
        hashlib.sha256(p.read_bytes()).hexdigest()
        != "5d188e7642363fd972d79ea90797dd5b70cf64ab563840492140bd5342ab5066"
    ):
        raise ValueError("Unrecognized source file")
    reader = ff.read_frames(
        str(p),
        pix_fmt="bgr24",
        input_params=["-threads", "2"],
        output_params=[
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-vf",
            f"trim=start={START},setpts=PTS-STARTPTS,fps=24",
        ],
    )
    try:
        if next(reader)["source_size"] != (1280, 720):
            raise ValueError("Unexpected frame dimensions")
        return [
            np.frombuffer(next(reader), "u1")
            .reshape(720, 1280, 3)[TOP : TOP + W, LEFT : LEFT + W]
            .copy()
            for _ in range(N)
        ]
    finally:
        reader.close()


def _up(x):
    return cv.resize(x, (SIZE, SIZE), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.real = _capture(root)

    def reference(self, t):
        return _up(self.real[t])
