import numpy as np
import cv2 as cv
from decode import frames, read

W = 530
CX = 254
CY = 281
TIME, SPAN = (77.28, 2.12)


def sun(img):
    y, x = np.where(img[460:575, 950:1650, 0] > 234)
    if len(x) < 80:
        raise ValueError("sun lost")
    return np.array([x.mean() + 950, y.mean() + 460], dtype="f")


def expand(x):
    return cv.resize(
        np.uint8(np.clip(x + 0.5, 0, 255)), (2048, 2048), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        src = read(root / "meta.json")
        seq = frames(src, root / "source.video", TIME, SPAN, 120, w=1920, h=1080)
        self.crops = []
        pos = []
        for f in seq:
            pos.append(sun(f))
            self.crops.append(f[212:812, 900:1910].copy())
        ii = np.arange(120)
        fit = np.r_[0:120:5, 119]
        pos = np.asarray(pos)
        self.track = np.stack(
            [np.interp(ii, fit, pos[fit, j]) for j in range(2)], axis=1
        )
        self.track = pos
        self.xy = []
        self.plates = []
        for k, p in enumerate(self.track):
            x, y = np.rint(p).astype(int)
            a = self.crops[k][
                y - CY - 212 : y - CY - 212 + W, x - CX - 900 : x - CX - 900 + W
            ]
            assert a.shape == (W, W, 3)
            self.plates.append(a)
            self.xy.append(p - [x, y])
        self.crops = None
        bins = np.arange(40, 234, 20)
        obs = []
        for k in fit:
            a = self.plates[k][CY + 10 :].astype("f")
            prof = a[:, :, 2] - 0.6 * a[:, :, 0]
            row = []
            for u in bins:
                q = prof[u - 16 : u + 1].mean(axis=0)
                v = np.clip(
                    q[CX - 62 : CX + 63] - np.percentile(q[CX - 123 : CX - 72], 60),
                    0,
                    None,
                )
                v = np.maximum(v - v.min(), 0.0) ** 2
                row.append(
                    float(
                        np.sqrt(np.average(np.arange(-62, 63) ** 2, weights=v + 0.002))
                    )
                )
            obs.append(row)

    def reference(self, t):
        return expand(self.plates[t].astype("f"))
