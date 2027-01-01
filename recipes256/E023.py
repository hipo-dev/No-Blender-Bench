import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

N, SIZE = (120, 2048)


def up(a):
    return cv.resize(a, (SIZE, SIZE), interpolation=cv.INTER_LANCZOS4)


def load(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("wrong source edition")
    return [
        f[TOP : TOP + D, LEFT : LEFT + D].copy()
        for f in fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    ]


DIGEST = "aba41b879cc713edd83c5055cf7723eb9afbe0c8c42fd936a5d174c0374b818a"
START, SPAN, ONSET = (1.0, 5.0, 30)
LEFT, TOP, D = (1120, 245, 750)
WIDTH, HEIGHT = (1920, 1080)


class Scene:
    def __init__(self, root):
        self.frames = load(root)

    def reference(self, t):
        return up(self.frames[t])
