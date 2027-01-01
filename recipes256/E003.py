import hashlib
from pathlib import Path
import cv2 as cv
import imageio_ffmpeg as ff
import numpy as np

N, SIZE = (120, 2048)
START, SPAN = (0.0, 5.0)
L, T, WIDTH = (116, 238, 670)


def _frames(root):
    path = Path(root) / "source.video"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "ec86ec6ecd20894f38cc0962bd70b477f3e87f5fa383adb5dbf40d96398ead17"
    ):
        raise ValueError("Unexpected acquisition")
    source = ff.read_frames(
        str(path),
        pix_fmt="bgr24",
        input_params=["-threads", "3"],
        output_params=[
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-vf",
            f"trim=start={START},setpts=PTS-STARTPTS,fps=24,crop=1080:1080:0:340",
        ],
    )
    try:
        if next(source)["source_size"] != (1080, 1920):
            raise ValueError("Unexpected camera dimensions")
        return [
            np.frombuffer(next(source), "u1").reshape(1080, 1080, 3) for _ in range(N)
        ]
    finally:
        source.close()


def _up(im):
    return cv.resize(im, (SIZE, SIZE), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        images = _frames(root)
        self.real = [im[T : T + WIDTH, L : L + WIDTH].copy() for im in images]

    def reference(self, t):
        return _up(self.real[t])
