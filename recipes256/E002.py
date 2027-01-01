from pathlib import Path
import cv2 as cv
from decode import frames, read

N = 120
S = 2048
SOURCE = (1920, 1080)
START, SPAN = (1.15, 5.0)


def _stream(root, meta):
    return frames(
        meta, root / "source.video", START, SPAN, frames=N, w=SOURCE[0], h=SOURCE[1]
    )


class Scene:
    def __init__(self, root):
        self.root = Path(root)
        self.meta = read(self.root / "meta.json")
        self._reader = None
        self._index = 0

    def reference(self, t):
        if not 0 <= t < N:
            raise IndexError(t)
        if self._reader is None or t < self._index:
            if self._reader is not None:
                self._reader.close()
            self._reader = _stream(self.root, self.meta)
            self._index = 0
        while self._index <= t:
            shot = next(self._reader)
            self._index += 1
        if self._index == N:
            self._reader.close()
            self._reader = None
        return cv.resize(shot[:, 480:1560], (S, S), interpolation=cv.INTER_CUBIC)
