from pathlib import Path
import cv2 as cv
from decode import frames, read

S = 2048
N = 120


def stream(root):
    return frames(
        read(root / "meta.json"),
        root / "source.video",
        0.0,
        5.0,
        frames=N,
        w=720,
        h=720,
    )


class Scene:
    def __init__(self, root):
        self.src = stream(Path(root))

    def reference(self, t):
        return cv.resize(next(self.src), (S, S), interpolation=cv.INTER_CUBIC)
