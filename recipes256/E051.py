import cv2 as cv
from pathlib import Path
from decode import frames, read

NS = 120
T0, SPAN = (0.4, 5.0)
SIZE = 2048
CROP = (444, 160, 744)


def sequence(meta, src):
    return frames(meta, src, T0, SPAN, frames=NS, w=1920, h=1080)


def square(a):
    x, y, s = CROP
    return cv.resize(
        a[y : y + s, x : x + s], (SIZE, SIZE), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        root = Path(root)
        self.meta = read(root / "meta.json")
        self.src = root / "source.video"
        self._stream = None
        self._next = 0
        self._seen = None

    def _exposure(self, t):
        t = int(t)
        if t < 0 or t >= NS:
            raise IndexError(t)
        if self._seen is not None and t == self._next - 1:
            return self._seen
        if self._stream is None or self._next > t:
            if self._stream is not None:
                self._stream.close()
            self._stream = sequence(self.meta, self.src)
            self._next = 0
        while self._next <= t:
            a = next(self._stream)
            self._next += 1
        if self._next == NS:
            try:
                next(self._stream)
            except StopIteration:
                pass
            self._stream = None
        self._seen = a
        return self._seen

    def reference(self, t):
        return square(self._exposure(t))
