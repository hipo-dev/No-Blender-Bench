import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (1920, 1080)
INPUT = "b31d6ae3a835fa8d55b111ae49b559a3d2231a4410e161eed19239658600272f"
START, SPAN, FIRST = (1.25, 5, 34)
X0, Y0, D = (410, 0, 1080)
S, N = (2048, 120)


def capture(root):
    p = Path(root) / "source.video"
    if hashlib.sha256(p.read_bytes()).hexdigest() != INPUT:
        raise ValueError("input identity")
    samples = fit.frames({}, p, START, SPAN, N, w=WIDTH, h=HEIGHT)
    return [im[Y0 : Y0 + D, X0 : X0 + D].copy() for im in samples]


def expand(a):
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.images = capture(root)

    def reference(self, t):
        return expand(self.images[t])
