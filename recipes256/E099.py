from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (64.4, 5.0)
ANCHOR = 14
D = 216
X, Y = (85, 56)


def _u(a):
    return np.uint8(np.clip(np.rint(a), 0.0, 255.0))


def _large(im):
    return cv.resize(_u(im), (S, S), interpolation=cv.INTER_CUBIC)


def _camera(root):
    path = Path(root) / "source.video"
    box = np.array([525, 220])
    raw = [
        im[220:502, 525:963].copy()
        for im in fit.frames({}, path, START, SPAN, frames=N, w=1280, h=720)
    ]
    if len(raw) != N:
        raise ValueError(("incomplete field pass", len(raw)))

    def signal(im):
        b, g, r = cv.split(cv.GaussianBlur(np.float32(im), (3, 3), 0.8))
        return cv.merge((b - r, g - r, 0.33 * g))

    ox, oy = (731, 313)
    template = signal(raw[ANCHOR])[
        oy - 220 - 18 : oy - 220 + 10, ox - 525 + 1 : ox - 525 + 69
    ]
    crops = []
    track = []
    for t, im in enumerate(raw):
        salience = signal(im)
        estimate = int(
            np.interp(t, [0, 14, 48, 60, 90, 119], [741, 731, 714, 720, 685, 663])
        )
        lo = estimate - 525 - 43
        hi = estimate - 525 + 113
        scores = cv.matchTemplate(
            salience[42:134, lo:hi], template, cv.TM_CCOEFF_NORMED
        )
        _, score, _, (ix, iy) = cv.minMaxLoc(scores)
        x, y = (lo + ix - 1, 42 + iy + 18)
        if (
            score < 0.38
            or x < X
            or y < Y
            or (y - Y + D > im.shape[0])
            or (x - X + D > im.shape[1])
        ):
            raise ValueError(("lost auger registration", t, score, x + 525, y + 220))
        crops.append(im[y - Y : y - Y + D, x - X : x - X + D].copy())
        track.append([x + box[0], y + box[1], score])
    return (np.stack(crops), np.array(track))


class Scene:
    def __init__(self, root):
        self.images, track = _camera(root)

    def reference(self, t):
        return _large(self.images[t])
