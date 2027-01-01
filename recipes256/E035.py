from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (16.86, 1.01)
X, Y, D = (818, 256, 460)


def _large(im):
    lut = np.uint8(np.rint(255.0 * (np.arange(256) / 255.0) ** 0.76))
    a = cv.LUT(np.uint8(np.clip(np.rint(im), 0.0, 255.0)), lut)
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


def _anchor(img):
    b, g, r = cv.split(img.astype("f"))
    v = b - g * 0.66 - r * 0.34
    v[:280] = 0
    v[:, :890] = 0
    _, _, stats, cent = cv.connectedComponentsWithStats((v > 65.0).astype("u1"))
    idx = np.flatnonzero(stats[:, 4] > 44)
    idx = idx[idx > 0]
    if not len(idx):
        raise ValueError("No isolated navigation light")
    return cent[idx[cent[idx, 1].argmin()]]


class Scene:
    def __init__(self, root):
        poses = []
        self.images = []
        indices = []
        self.reference_index = []
        media = Path(root) / "source.video"
        for i, im in enumerate(
            fit.frames({}, media, START, SPAN, frames=N, w=1280, h=720)
        ):
            a = _anchor(im)
            if not poses or np.linalg.norm(a - poses[-1]) > 2.0:
                poses.append(a)
                self.images.append(im[Y : Y + D, X : X + D].copy())
                indices.append([])
            indices[-1].append(i)
            self.reference_index.append(len(poses) - 1)

    def reference(self, t):
        return _large(self.images[self.reference_index[t]])
