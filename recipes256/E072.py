import cv2 as cv
import numpy as np
from decode import frames, read

START, SPAN = (7.25, 5.0)
S, W, COUNT, ON = (2048, 1080, 120, 40)
CROP = np.s_[38:978, 89:1029]


def square(a):
    return cv.resize(a[CROP], (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.views = [
            a[:W].copy()
            for a in frames(
                read(root / "meta.json"),
                root / "source.video",
                START,
                SPAN,
                frames=COUNT,
                w=W,
                h=1920,
            )
        ]

    def reference(self, t):
        return square(self.views[t])
