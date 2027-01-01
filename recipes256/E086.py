import numpy as np
import cv2 as cv
from pathlib import Path
from decode import read, frames

START, SPAN = (0.5, 5.0)
SIZE = 2048
LEFT, TOP, SIDE = (255.0, 35.0, 504.0)
K = 1920.0 / 1024.0
S = SIZE / SIDE


def read_images(m, src):
    return frames(m, src, START, SPAN, frames=120, w=1920, h=1080)


def square(im):
    return cv.warpAffine(
        im,
        np.array(
            [
                [S / K, 0.0, (0.5 - LEFT) * S - 0.5 * S / K - 0.5],
                [0.0, S / K, (0.5 - TOP) * S - 0.5 * S / K - 0.5],
            ]
        ),
        (SIZE, SIZE),
        flags=cv.INTER_CUBIC,
    )


class Scene:
    def __init__(self, root):
        root = Path(root)
        self.meta = read(root / "meta.json")
        self.src = root / "source.video"
        self._stream = None
        self._next = 0
        self._seen = None

    def _read(self, t):
        t = int(t)
        if not 0 <= t < 120:
            raise IndexError(t)
        if self._seen is not None and self._next - 1 == t:
            return self._seen
        if self._stream is None or self._next > t:
            if self._stream is not None:
                self._stream.close()
            self._stream = read_images(self.meta, self.src)
            self._next = 0
        while self._next <= t:
            self._seen = next(self._stream)
            self._next += 1
        if t == 119:
            try:
                next(self._stream)
            except StopIteration:
                pass
            self._stream = None
        return self._seen

    def reference(self, t):
        return square(self._read(t))
