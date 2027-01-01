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


WIDTH, HEIGHT = (1920, 1080)
LEFT, TOP, D = (440, 20, 1030)
START, SPAN, ONSET = (5.5, 5.0, 30)
DIGEST = "9ff980e8490fde88a3a5bd599436d6f3c0f3057550f8560996cbcd69a52d784d"


class Scene:
    def __init__(self, root):
        self.frames = load(root)

    def reference(self, t):
        return up(self.frames[t])
