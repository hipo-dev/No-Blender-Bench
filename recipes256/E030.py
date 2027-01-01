import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

N, S = (120, 2048)
WIDTH, HEIGHT = (1280, 720)
DIGEST = "78943e3171c7a6af1faa37b68956161bdf9d66634009757553d06f39a7df6ba2"
START, SPAN, ONSET = (18.3, 5.0, 30)
LEFT, TOP, D = (358, 184, 480)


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
