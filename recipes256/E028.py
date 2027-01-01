import numpy as np, cv2 as cv
from decode import frames, read

N, S = (120, 2048)


def locked(a):
    g = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
    corners = cv.goodFeaturesToTrack(g, 320, 0.009, 17, blockSize=13)
    return corners


def register(images, pivot=0):
    refs = [cv.cvtColor(a, cv.COLOR_BGR2GRAY) for a in images]
    points = locked(images[pivot])
    matrices = []
    for i, g in enumerate(refs):
        q, ok, e = cv.calcOpticalFlowPyrLK(
            refs[pivot], g, points, None, winSize=(29, 29), maxLevel=3
        )
        keep = (ok.ravel() > 0) & (e.ravel() < 32.0)
        M, inlier = cv.estimateAffinePartial2D(
            points[keep], q[keep], ransacReprojThreshold=2.0, refineIters=14
        )
        if inlier.sum() < 16:
            raise ValueError(f"Camera registration at {i}")
        matrices.append(M)
    return np.asarray(matrices)


START, SPAN = (4.1, 4.5)
CX, CY = (525.0, 438.0)
OUT = 684


class Scene:
    def __init__(self, root):
        raw = frames(
            read(root / "meta.json"),
            root / "source.video",
            START,
            SPAN,
            frames=N,
            w=1080,
            h=1920,
        )
        self.images = [a[660:1600, 70:1010].copy() for a in raw]
        self.m = register(self.images, 36)

    def camera(self, t):
        m = self.m[t].copy()
        center = m @ np.array([CX, CY, 1.0])
        cut = np.clip(
            np.round(0.65 * center + 0.35 * np.array([470.0, 470.0]) - OUT / 2.0),
            0,
            940 - OUT,
        ).astype(int)
        m[:, 2] -= cut
        return (m, cut)

    def reference(self, t):
        _, (x, y) = self.camera(t)
        a = self.images[t][y : y + OUT, x : x + OUT]
        return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)
