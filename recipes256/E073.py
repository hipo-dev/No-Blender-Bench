from pathlib import Path
import cv2 as cv
import decode as fit

N, SIZE, FIRST = (120, 2048, 31)


def up(image):
    return cv.resize(image, (SIZE, SIZE), interpolation=cv.INTER_LANCZOS4)


class Scene:
    def __init__(self, root):
        path = Path(root) / "source.video"
        self.frames = list(fit.frames({}, path, 0.0, 5.0, N, w=1080, h=1080))

    def reference(self, t):
        return up(self.frames[t])
