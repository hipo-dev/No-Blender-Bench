from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np
import decode as fit

WIDTH, HEIGHT = (1920, 1080)
INPUT = "4e186ae18fb4be7c3219343c63e7b55bd32db199a748b76f1855f59d2a63a5ed"
X0, Y0, D = (337, 0, 1080)
START, SPAN, FIRST = (0.03, 3.22, 26)
S, N = (2048, 120)


def capture(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != INPUT:
        raise ValueError("input edition")
    samples = fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    frames = [
        np.ascontiguousarray(im[Y0 : Y0 + D, X0 : X0 + D]).copy() for im in samples
    ]
    if len(frames) != N or any((im.shape != (D, D, 3) for im in frames)):
        raise ValueError("input truncated")
    return frames


def enlarge(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.images = capture(root)

    def reference(self, t):
        return enlarge(self.images[t])
