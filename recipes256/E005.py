import cv2 as cv
import numpy as np
import decode as fit

START, SPAN = (1.0, 5.0)
S, N = (2048, 120)
X0, Y0, L = (200, 36, 304)


def crop(root):
    return np.stack(
        [
            im[Y0 : Y0 + L, X0 : X0 + L].copy()
            for im in fit.frames(
                {}, root / "source.video", START, SPAN, frames=N, w=568, h=450
            )
        ]
    )


def large(image):
    return cv.resize(image, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.views = crop(root)

    def reference(self, t):
        return large(self.views[t])
