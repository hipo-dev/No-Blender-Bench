from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np
import decode as fit

WIDTH, HEIGHT = (720, 1280)
INPUT = "7dd6ded2592b1034d55efa9c6c44813c553452d86c01b4c97655a9c6767b95cf"
X0, Y0, D = (0, 88, 720)
START, SPAN, FIRST = (1.7, 5, 31)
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
