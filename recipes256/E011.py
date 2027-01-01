import hashlib
from pathlib import Path
import cv2 as cv

DIGEST = "723758f11a2d714308e2fc008f15ac84dc982644fdfcf6a3367795201b104878"
SIZE = 2048
D = 1500
X0, Y0 = (1136, 650)


def up(a):
    return cv.resize(a, (SIZE, SIZE), interpolation=cv.INTER_CUBIC)


def read(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("edition changed")
    cap = cv.VideoCapture(str(path))
    if abs(cap.get(5) - 30000 / 1001) > 0.001:
        raise ValueError("frame rate")
    frames = []
    for t in range(120):
        ok, im = cap.read()
        if not ok or im.shape != (2160, 3840, 3):
            raise ValueError("unexpected sensor size")
        frames.append(im[Y0 : Y0 + D, X0 : X0 + D].copy())
    cap.release()
    return frames


class Scene:
    def __init__(self, root):
        self.frames = read(root)

    def reference(self, t):
        return up(self.frames[t])
