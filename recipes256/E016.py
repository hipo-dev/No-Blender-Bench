import cv2 as cv
import numpy as np
from decode import frames, read

START, SPAN, FIRST = (0.04, 4.95, 34)
N = 1080
CX = 361
C, S = (np.float32(0.662), np.float32(np.sqrt(1 - 0.662**2)))
A = np.unique(np.r_[0:120:4, 58, 62, 66, 70, 119])
V, U = np.mgrid[:N, :N].astype("f")
X = U - 540
Y = V - 540
PAR = C * X - S * Y
AX = S * X + C * Y


def ease(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def project(a, x, y, border=cv.BORDER_REFLECT_101):
    return cv.remap(a, x.astype("f"), y.astype("f"), cv.INTER_LINEAR, borderMode=border)


def output(a):
    return cv.resize(
        np.clip(a + 0.5, 0, 255).astype("u1"),
        (2048, 2048),
        interpolation=cv.INTER_CUBIC,
    )


def measure(img, profile=False):
    mask = np.uint8((img[:, :, 0] > 184) & (img[:, :, 1] > 46))
    _, labels, st, _ = cv.connectedComponentsWithStats(mask)
    k = 1 + st[1:, 4].argmax()
    ok = labels == k
    v = PAR[ok]
    x0, x1 = np.percentile(v, [0.24, 99.76])
    if not profile:
        return np.array([x0, x1, AX[ok].mean()])
    inner = (
        cv.morphologyEx(
            ok.astype("u1"),
            cv.MORPH_OPEN,
            cv.getStructuringElement(cv.MORPH_ELLIPSE, (17, 17)),
        )
        > 0
    )
    v = PAR[inner]
    h = AX[inner]
    i = np.clip(np.rint((v - x0) * 100 / (x1 - x0)), 0, 100).astype(int)
    top = np.full(101, 10000.0, "f")
    low = -top
    np.minimum.at(top, i, h)
    np.maximum.at(low, i, h)
    if not np.all(low > top):
        good = np.where(low > top)[0]
        top = np.interp(np.arange(101), good, top[good])
        low = np.interp(np.arange(101), good, low[good])
    mid, rad = ((low + top) * 0.5, np.maximum(20.0, (low - top) * 0.5))
    D = np.diff(np.eye(101), 2, axis=0)
    mid, rad = np.linalg.solve(
        np.eye(101) + 24 * D.T @ D, np.stack([mid, rad], axis=1)
    ).T
    return (np.r_[x0, x1, AX[ok].mean(), mid, np.log(np.maximum(20, rad))], ok)


def separate(img, ok):
    a = img.astype("f")
    m = cv.resize(ok.astype("u1") * 255, (135, 135), interpolation=cv.INTER_AREA)
    dist = cv.distanceTransform((m < 12).astype("u1"), cv.DIST_L2, 5)
    far = ease((dist - 13) / 13)
    weight = far + 0.0001
    small = cv.resize(a, (135, 135), interpolation=cv.INTER_AREA)
    b = cv.GaussianBlur(small * weight[:, :, None], (0, 0), 20)
    b /= cv.GaussianBlur(weight, (0, 0), 20)[:, :, None]
    b = project(b, U / 8 - 0.4375, V / 8 - 0.4375)
    d = cv.resize(dist, (N, N))
    region = 1 - ease((d - 13) / 15)
    strength = ease((a[:, :, 0] - b[:, :, 0] - 2) / 25)
    w = (region * (1 - (1 - strength) * ease((d - 1) / 5)))[:, :, None]
    scatter = (a - b) * w
    return (a - scatter, scatter)


class Scene:
    def __init__(self, root):
        self.images = []
        self.light = []
        self.water = []
        observations = []
        p = []
        src = read(root / "meta.json")
        for t, im in enumerate(
            frames(src, root / "source.video", START, SPAN, 120, w=1920, h=1080)
        ):
            a = im[:, CX : CX + N].copy()
            self.images.append(a)
            if t in A:
                z, mask = measure(a, True)
                p.append(z)
                w, l = separate(a, mask)
                self.light.append(l)
                self.water.append(w)
                observations.append(z[:3])
            else:
                observations.append(measure(a))

    def reference(self, t):
        return output(self.images[t].astype("f"))
