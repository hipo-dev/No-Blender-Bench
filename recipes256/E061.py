from pathlib import Path
import hashlib
import cv2 as cv
import decode as fit

WIDTH, HEIGHT = (3840, 2160)
INPUT = "5ed3cea01ca4de537b133f6685ac367a29ad2c13e1d8815fab52612f5f9594b0"
X0, Y0, D = (1130, 622, 780)
START, SPAN, FIRST = (4.86, 3.46, 32)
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
