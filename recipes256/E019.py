import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (1080, 1920)
INPUT = "1b54acf570c468f71ad34ced1715b7e8cfc8baa1c2a4a5586051ab2521374768"
START, SPAN, FIRST = (0.25, 5, 30)
X0, Y0, D = (0, 0, 900)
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
