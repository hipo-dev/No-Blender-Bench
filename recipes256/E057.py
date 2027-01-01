from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (5.5, 5.0)
X, Y, W = (52, 124, 342)
K = 1.875
D = round(W * K)
REF = 3.4


def _u(x):
    return np.uint8(np.clip(np.rint(x), 0, 255))


def _large(a):
    return cv.resize(_u(a), (S, S), interpolation=cv.INTER_CUBIC)


def _views(root):
    cv.setRNGSeed(1293)

    def images(start, n):
        for a in fit.frames(
            {}, Path(root) / "source.video", start, SPAN, frames=n, w=1920, h=1080
        ):
            yield a[:, :810]

    ref = next(images(REF, 1))
    gray = cv.cvtColor(ref, cv.COLOR_BGR2GRAY)
    roi = np.full_like(gray, 255)
    cv.circle(roi, (439, 542), 166, 0, -1)
    roi[:203] = roi[876:] = roi[:, 748:] = 0
    pts = cv.goodFeaturesToTrack(gray, 450, 0.002, 10, mask=roi, blockSize=7)
    views = []
    diagnostics = []
    for t, a in enumerate(images(START, N)):
        g = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
        q, ok, err = cv.calcOpticalFlowPyrLK(
            gray, g, pts, None, winSize=(31, 31), maxLevel=4
        )
        good = (ok[:, 0] > 0) & (err[:, 0] < 28.0)
        p, q = (pts[good, 0], q[good, 0])
        M, idx = cv.estimateAffinePartial2D(
            p, q, ransacReprojThreshold=4.0, refineIters=12
        )
        if M is None or idx.sum() < 12:
            raise ValueError(("glass support", t, None if idx is None else idx.sum()))
        residual = np.linalg.norm(q - p @ M[:, :2].T - M[:, 2], axis=1)
        M[:, 2] += M[:, :2] @ np.array([X * K, Y * K])
        limits = np.array([[x, y, 1] for x in (0, D - 1) for y in (0, D - 1)]) @ M.T
        if np.any(limits < 1) or np.any(limits > [808.0, 1078.0]):
            raise ValueError(("outside glass crop", t, limits))
        diagnostics.append([idx.sum(), np.median(residual[idx[:, 0] > 0]), *M[:, 2]])
        views.append(
            cv.warpAffine(a, M, (D, D), flags=cv.WARP_INVERSE_MAP | cv.INTER_CUBIC)
        )
    return (np.array(views), np.array(diagnostics))


class Scene:
    def __init__(self, root):
        self.frames, support = _views(root)

    def reference(self, t):
        return _large(self.frames[t])
