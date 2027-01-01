import numpy as np
import cv2 as cv
from decode import frames, read

N, S = (120, 2048)
FPS = 25.0
BEGIN = 102
SUB = 4
END = BEGIN + N // SUB
SIDE = 600


def capture(folder):
    stream = frames(
        read(folder / "meta.json"),
        folder / "source.video",
        0.0,
        120.0 / FPS,
        frames=178,
        w=1280,
        h=720,
    )
    views = []
    for i, a in enumerate(stream):
        if i == 25:
            template = cv.cvtColor(a[295:370, 489:568], cv.COLOR_BGR2GRAY)
        if i < 78:
            continue
        patch = cv.cvtColor(a[180:550, 320:725], cv.COLOR_BGR2GRAY)
        corr = cv.matchTemplate(patch, template, cv.TM_CCOEFF_NORMED)
        _, peak, _, (x, y) = cv.minMaxLoc(corr)
        if peak < 0.72:
            raise ValueError("Uncertain registration")
        x, y = (x - 169 + 145, y - 115 + 20)
        crop = a[y : y + SIDE, x : x + SIDE]
        if crop.shape != (SIDE, SIDE, 3):
            raise ValueError("Camera leaves the crop")
        views.append(crop.copy())
    if len(views) != 100:
        raise ValueError("Unexpected number of observations")
    return np.array(views)


def square(a):
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        samples = capture(root)
        self.views = samples[BEGIN - 78 : END - 78].copy()

    def reference(self, t):
        return square(self.views[t // SUB])
