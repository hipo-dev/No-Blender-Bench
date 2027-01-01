import cv2 as cv
import numpy as np
import decode as fit

S, N, L = (2048, 120, 204)
MID = L // 2
START, SPAN = (0.0, 9.6)
THRESHOLD = 167


def register(root):
    centers = []
    result = []
    for src in fit.frames(
        {}, root / "source.video", START, SPAN, frames=N, w=1080, h=1920
    ):
        u, v = np.nonzero(src[..., 0] > THRESHOLD)
        if len(u) < 200:
            raise ValueError("registration")
        cx = int(np.round(0.5 * (np.percentile(v, 1) + np.percentile(v, 99))))
        cy = int(np.round(np.percentile(u, 99.7) - 24))
        centers.append([cx, cy])
        result.append(src[cy - MID : cy + MID, cx - MID : cx + MID].copy())
    if len(result) != N:
        raise ValueError("incomplete")
    return (np.stack(result), centers)


def enlarge(a):
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.src, registration = register(root)

    def reference(self, t):
        return enlarge(self.src[t])
