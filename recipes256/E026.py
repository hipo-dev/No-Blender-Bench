from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np
import decode as fit

WIDTH, HEIGHT = (1080, 1920)
INPUT = "208f2066ee7ffaaec74c4afc06f7b4115ee5f0fd60b1cbfbc267adb5753c341c"
X0, Y0, D = (470, 711, 606)
START, SPAN, FIRST = (0.62, 2.31, 45)
S, N = (2048, 120)


def capture(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != INPUT:
        raise ValueError("input edition")
    samples = fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    frames = [
        np.ascontiguousarray(im[Y0 : Y0 + D, X0 : X0 + D]).copy() for im in samples
    ]
    if len(frames) != N:
        raise ValueError("input truncated")
    return frames


def enlarge(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.images = capture(root)

    def reference(self, t):
        return enlarge(self.images[t])
