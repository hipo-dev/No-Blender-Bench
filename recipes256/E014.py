from pathlib import Path
import cv2 as cv
from decode import frames, read

N, S = (120, 2048)
START, SPAN = (0.3, 5.0)
LEFT, TOP, SIDE = (407, 206, 846)


def sequence(meta, path):
    return frames(meta, path, START, SPAN, frames=N, w=1920, h=1080)


def square(a):
    return cv.resize(
        a[TOP : TOP + SIDE, LEFT : LEFT + SIDE], (S, S), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        root = Path(root)
        self.meta = read(root / "meta.json")
        self.src = root / "source.video"
        self.reader = None
        self.idx = 0

    def reference(self, t):
        if not 0 <= t < N:
            raise IndexError(t)
        if self.reader is None or t < self.idx:
            if self.reader is not None:
                self.reader.close()
            self.reader = sequence(self.meta, self.src)
            self.idx = 0
        while self.idx <= t:
            photo = next(self.reader)
            self.idx += 1
        if self.idx == N:
            self.reader.close()
            self.reader = None
        return square(photo)
