from pathlib import Path
import cv2 as cv

S = 2048
BEGIN = 210
N = 120


def observe(src):
    cap = cv.VideoCapture(str(src))
    try:
        if abs(cap.get(5) - 30) > 0.02:
            raise ValueError("fps")
        for _ in range(BEGIN):
            cap.grab()
        j = -1
        for t in range(N):
            k = (5 * t + 2) // 4
            while j < k:
                ok, a = cap.read()
                if not ok:
                    raise ValueError("missing exposure")
                j += 1
            yield a
    finally:
        cap.release()


class Scene:
    def __init__(self, root):
        self.path = Path(root) / "source.video"
        self.stream = observe(self.path)

    def reference(self, t):
        return cv.resize(
            next(self.stream)[:, 250:970], (S, S), interpolation=cv.INTER_CUBIC
        )
