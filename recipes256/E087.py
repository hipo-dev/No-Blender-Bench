from pathlib import Path
import hashlib
import cv2 as cv
import decode as fit

DIGEST = "bf160ead33a5ee0f20c7137816ed407aa381bfffe00f6c94954d81dd098609ce"
START, SPAN = (0.35, 5.0)
N, S, D, ONSET = (120, 2048, 880, 30)
LEFT, TOP = (500, 50)


def _images(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("changed source")
    clips = [
        im[TOP : TOP + D, LEFT : LEFT + D].copy()
        for im in fit.frames({}, path, START, SPAN, N, w=1920, h=1080)
    ]
    if len(clips) != N:
        raise ValueError("short recording")
    return clips


def _large(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.clips = _images(root)

    def reference(self, t):
        return _large(self.clips[t])
