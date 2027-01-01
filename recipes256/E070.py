from pathlib import Path
import cv2 as cv
import decode as fit

N, SIZE, SIDE = (120, 2048, 1080)
START, SPAN, ONSET = (16.0, 11.0, 30)


def up(image):
    return cv.resize(image, (SIZE, SIZE), interpolation=cv.INTER_LANCZOS4)


class Scene:
    def __init__(self, root):
        path = Path(root) / "source.video"
        self.rgb = [
            f[:, 530:1610].copy()
            for f in fit.frames({}, path, START, SPAN, N, w=1920, h=1080)
        ]

    def reference(self, t):
        return up(self.rgb[t])
