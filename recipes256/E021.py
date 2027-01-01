from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

N, FPS, S = (120, 24, 2048)
START, KEY = (17.5, 60)
CROP = 608
LEFT, TOP = (380, 58)


def _read(root):
    stream = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(START)],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", "fps=24"],
    )
    try:
        if next(stream)["source_size"] != (1280, 720):
            raise ValueError("Unexpected feeder format")
        return [
            np.frombuffer(next(stream), "u1").reshape(720, 1280, 3) for _ in range(N)
        ]
    finally:
        stream.close()


def _view(im):
    return im[TOP : TOP + CROP, LEFT : LEFT + CROP]


def _output(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.frames = _read(root)

    def reference(self, t):
        return _output(_view(self.frames[t]))
