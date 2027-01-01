import cv2 as cv
from decode import frames, read

S, N, ON = (2048, 120, 37)
START, SPAN = (0.1, 5.0)
U, V, SIDE = (328, 209, 286)


def square(a):
    return cv.resize(
        a[V : V + SIDE, U : U + SIDE], (S, S), interpolation=cv.INTER_CUBIC
    )


class Scene:
    def __init__(self, root):
        self.images = list(
            frames(
                read(root / "meta.json"),
                root / "source.video",
                START,
                SPAN,
                frames=N,
                w=1280,
                h=720,
            )
        )

    def reference(self, t):
        return square(self.images[t])
