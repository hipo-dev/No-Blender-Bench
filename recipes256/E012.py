import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (1280, 720)
INPUT = "91ce37c0ad1b7a0bbdbaf634f2eb5ec9ee7442c0773f3eabbf3243ca61c43da5"
START, SPAN, FIRST = (2, 5, 31)
X0, Y0, D = (330, 0, 720)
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
