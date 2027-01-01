from pathlib import Path
import hashlib
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (1920, 1080)
INPUT = "bd2e3536a077d4111c1272f75687ccc3ce8859277f06ea396379b32680d7c8a0"
X0, Y0, D = (0, 390, 690)
START, SPAN, FIRST = (0.5, 5, 32)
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
