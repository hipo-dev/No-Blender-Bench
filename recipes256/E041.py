import hashlib
from pathlib import Path
import cv2 as cv
import decode as fit

DIGEST = "c147ae46204837efbe6840ac1b15b923c265433277e3af6bf76019c500dfa246"
N, S, D = (120, 2048, 665)
START, SPAN = (0.0, 5.0)
LEFT, TOP = (470, 401)


def up(image):
    return cv.resize(image, (S, S), interpolation=cv.INTER_LANCZOS4)


def capture(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("train pair recording changed")
    return [
        f[TOP : TOP + D, LEFT : LEFT + D].copy()
        for f in fit.frames({}, path, START, SPAN, N, w=1920, h=1080)
    ]


class Scene:
    def __init__(self, root):
        self.frames = capture(root)

    def reference(self, t):
        return up(self.frames[t])
