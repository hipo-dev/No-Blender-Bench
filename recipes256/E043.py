from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

SIDE = 2048
W = 300
SS = 2


def _read(root):
    stream = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3"],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", "fps=24"],
    )
    try:
        if next(stream)["source_size"] != (1920, 1080):
            raise ValueError("Unexpected aspen input")
        out = []
        offsets = []
        for t in range(N):
            a = np.frombuffer(next(stream), "u1").reshape(1080, 1920, 3)
            if t == 0:
                proto = a[240:306, 630:710, 0].copy()
            q = cv.matchTemplate(a[140:401, 513:851, 0], proto, cv.TM_CCOEFF_NORMED)
            _, score, _, (x, y) = cv.minMaxLoc(q)
            if score < 0.86:
                raise ValueError("Lost upper fork")
            x += 513 - 178
            y += 140 - 82
            out.append(a[y : y + 360, x : x + 360].copy())
            offsets.append([x, y])
        return (out, np.array(offsets))
    finally:
        stream.close()


L, N = (134, 120)


class Scene:
    def __init__(self, root):
        self.images, origins = _read(root)
        p = cv.GaussianBlur(origins.astype("f"), (1, 17), 3.2)
        self.corners = np.rint([46.0, 26.0] - 0.24 * (p - p[0])).astype(int)

    def _view(self, t):
        x, y = self.corners[t]
        return np.s_[SS * y : SS * (y + W), SS * x : SS * (x + W)]

    def _base(self, t):
        return cv.warpAffine(
            self.images[t],
            np.float32([[SS, 0, 0], [0, SS, 0]]),
            (360 * SS, 360 * SS),
            flags=cv.INTER_CUBIC,
            borderMode=cv.BORDER_REPLICATE,
        )

    def reference(self, t):
        return cv.resize(
            self._base(t)[self._view(t)], (SIDE, SIDE), interpolation=cv.INTER_CUBIC
        )
