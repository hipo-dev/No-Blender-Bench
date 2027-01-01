from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (5.8, 5.0)


def _large(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.frames = np.stack(
            [
                a[:, 180:900].copy()
                for a in fit.frames(
                    {},
                    Path(root) / "source.video",
                    START,
                    SPAN,
                    frames=N,
                    w=1280,
                    h=720,
                )
            ]
        )

    def reference(self, t):
        return _large(self.frames[t])
