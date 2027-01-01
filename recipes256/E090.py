from pathlib import Path
import hashlib
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (2000, 2000)
INPUT = "73bb67dbb28043e4110ed6be1a842fe15282ef74bf80fb1343985e94a73c1e69"
X0, Y0, D = (426, 522, 940)
START, SPAN, FIRST = (0.5, 2, 32)
S, N = (2048, 120)


def capture(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != INPUT:
        raise ValueError("input identity")
    if X0 < 0 or Y0 < 0 or X0 + D > WIDTH or (Y0 + D > HEIGHT):
        raise ValueError("crop")
    frames = fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    return [im[Y0 : Y0 + D, X0 : X0 + D].copy() for im in frames]


def expand(a):
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.images = capture(root)

    def reference(self, t):
        return expand(self.images[t])
