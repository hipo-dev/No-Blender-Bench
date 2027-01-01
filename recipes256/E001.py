import cv2 as cv
from decode import frames, read

START, SPAN, FIRST = (0.0, 5.0, 39)
SIDE = 1012


def out(a):
    return cv.resize(
        a[49 : 49 + SIDE, 32 : 32 + SIDE], (2048, 2048), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        src = read(root / "meta.json")
        self.photo = []
        for t, a in enumerate(
            frames(src, root / "source.video", START, SPAN, 120, w=1080, h=1920)
        ):
            raw = a[60:1480]
            g = cv.cvtColor(raw[:350], cv.COLOR_BGR2GRAY)
            if not t:
                g0 = g
                points = cv.goodFeaturesToTrack(g0, 220, 0.025, 12, blockSize=5)
            q, ok, _ = cv.calcOpticalFlowPyrLK(g0, g, points, None, winSize=(25, 25))
            M, _ = cv.estimateAffinePartial2D(
                q[ok > 0], points[ok > 0], ransacReprojThreshold=1.7
            )
            frame = cv.warpAffine(raw, M, (1080, 1410), flags=cv.INTER_CUBIC)
            self.photo.append(frame[:1145].copy())
    def reference(self, t):
        return out(self.photo[t])
