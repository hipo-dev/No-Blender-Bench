from pathlib import Path
import numpy as np
import cv2 as cv

LEFT, TOP, W = (156, 4, 712)
START, END = (133, 153)
HH = 2048


def up(a):
    return cv.resize(a, (HH, HH), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        cap = cv.VideoCapture(str(Path(root) / "source.video"))
        plates = {}
        for i in range(END + 1):
            ok, b = cap.read()
            if not ok:
                raise ValueError("short source")
            if i >= 122:
                plates[i] = b
        self.reference_images = {
            i: plates[i][TOP : TOP + W, LEFT : LEFT + W].copy()
            for i in range(START, END + 1)
        }
        self.sky = np.median(
            [plates[i][TOP : TOP + W, LEFT : LEFT + W] for i in range(122, 137)], axis=0
        ).astype("u1")

    def reference(self, t):
        i = START + (t + 3) // 6
        return up(self.reference_images[i])
