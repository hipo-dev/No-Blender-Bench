from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, SIDE = (120, 2048)
START, SPAN = (1.0, 5.0)
LEFT, TOP, CROP = (81, 35, 282)
TONE = np.uint8(np.round(255.0 * (np.arange(256) / 255.0) ** 0.64))


def _stabilise(fs):
    cv.setRNGSeed(702)
    ref = cv.cvtColor(fs[50], cv.COLOR_BGR2GRAY)
    p = cv.goodFeaturesToTrack(ref, 300, 0.002, 6)
    out = []
    for t, a in enumerate(fs):
        g = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
        b, ok, err = cv.calcOpticalFlowPyrLK(
            ref, g, p, None, winSize=(17, 17), maxLevel=3
        )
        m = (ok[:, 0] > 0) & (err[:, 0] < 23)
        if m.sum() < 20:
            raise ValueError("Lost bearing stabilisation")
        M, k = cv.estimateAffinePartial2D(
            b[m].copy(), p[m].copy(), ransacReprojThreshold=1.5
        )
        out.append(cv.warpAffine(a, M, ref.shape[::-1], flags=cv.INTER_CUBIC))
    return np.stack(out)


def _display(img):
    box = img[TOP : TOP + CROP, LEFT : LEFT + CROP]
    return cv.resize(cv.LUT(box, TONE), (SIDE, SIDE), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        images = [
            im[295:727, 675:1107].copy()
            for im in fit.frames(
                {}, Path(root) / "source.video", START, SPAN, frames=N, w=1920, h=1080
            )
        ]
        self.st = _stabilise(images)

    def reference(self, t):
        return _display(self.st[t])
