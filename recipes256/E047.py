import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

N, S = (120, 2048)
WIDTH, HEIGHT = (1280, 720)
DIGEST = "ad1ed9c39e8d82ad25f03739281f6c68ea5cfa789dcf42080161a08aa3815077"
START, SPAN, ONSET = (60.45, 5.0, 30)
LEFT, TOP, D = (396, 0, 720)


def load(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("input digest mismatch")
    frames = fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    return [im[TOP : TOP + D, LEFT : LEFT + D].copy() for im in frames]


def up(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_LANCZOS4)


class Scene:
    def __init__(self, root):
        self.frames = load(root)

    def reference(self, t):
        return up(self.frames[t])
