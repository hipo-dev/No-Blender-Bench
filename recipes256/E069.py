import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (1920, 1080)
INPUT = "032d3f186ed758c09a62998cff39fd875bdcc98f594f25cb67156f20e86fee83"
START, SPAN, FIRST = (1, 5, 30)
X0, Y0, D = (745, 196, 720)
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
