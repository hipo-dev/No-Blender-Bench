from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

S = 2048
START, SPAN = (7.05, 5.0)
LEFT, TOP, CROP = (145, 97, 530)


def _images(root):
    return np.stack(
        [
            im[270:1010, 570:1310].copy()
            for im in fit.frames(
                {}, Path(root) / "source.video", START, SPAN, frames=120, w=1920, h=1080
            )
        ]
    )


def _align(F):
    cv.setRNGSeed(309)
    G = np.array([cv.cvtColor(a, cv.COLOR_BGR2GRAY) for a in F])
    mask = np.full_like(G[0], 255)
    mask[:, :426] = 0
    mask[:520, 426:580] = 0
    ref = 56
    p = cv.goodFeaturesToTrack(G[ref], 280, 0.003, 10, mask=mask, blockSize=5)
    H = []
    A = []
    for a, g in zip(F, G):
        b, ok, err = cv.calcOpticalFlowPyrLK(
            G[ref], g, p, None, winSize=(27, 27), maxLevel=4
        )
        i = (ok[:, 0] > 0) & (err[:, 0] < 28)
        M, k = cv.estimateAffinePartial2D(
            b[i], p[i], ransacReprojThreshold=2.8, refineIters=9
        )
        if M is None or k.sum() < 28:
            raise ValueError("Lost rocker")
        A.append(cv.warpAffine(a, M, (740, 740), flags=cv.INTER_CUBIC))
        H.append(M)
    return (np.array(A), np.array(H))


X, Y, W, H = (240, 164, 280, 378)


def _crop(a):
    return cv.resize(
        a[TOP : TOP + CROP, LEFT : LEFT + CROP], (S, S), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        self.a, self.h = _align(_images(root))

    def reference(self, t):
        return _crop(self.a[t])
