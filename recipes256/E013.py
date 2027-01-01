import cv2 as cv
import numpy as np
from decode import frames, read

START, SPAN = (5.5, 5.0)
N, S = (120, 2048)
U, V, SIDE = (960, 42, 770)


def capture(root):
    return [
        a[V : V + SIDE, U : U + SIDE].copy()
        for a in frames(
            read(root / "meta.json"),
            root / "source.video",
            START,
            SPAN,
            frames=N,
            w=1920,
            h=1080,
        )
    ]


VIEW = np.s_[41:741, 35:735]


def square(a):
    return cv.resize(a[VIEW], (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.views = capture(root)

    def reference(self, t):
        return square(self.views[t])
