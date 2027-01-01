from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np
import decode as fit

WIDTH, HEIGHT = (1920, 1080)
INPUT = "a5d323f9d6eb1abbd34300c70b5ff1ae2fe148d0c8bb106228e7950b07bdb5de"
X0, Y0, D = (462, 40, 990)
START, SPAN, FIRST = (4, 5, 37)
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
