from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

START = 7.84
N = 60
SIDE = 2048
W = 804


def _load(root):
    gen = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(START)],
        output_params=[
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-vf",
            "fps=25,crop=1080:960:420:0",
        ],
    )
    try:
        if next(gen)["source_size"] != (1920, 1080):
            raise ValueError("Radar source size")
        return [np.frombuffer(next(gen), "u1").reshape(960, 1080, 3) for _ in range(N)]
    finally:
        gen.close()


def _top(im):
    b, _, r = im[:540].astype("i4").transpose(2, 0, 1)
    mask = (b - r < 47) | (b < 160)
    y = mask.argmax(0)
    x = np.arange(im.shape[1])
    ok = (y > 70) & (y < 358) & (x > 260) & (x < 856)
    scores = []
    for k in np.linspace(-0.43, 0.43, 55):
        bins = np.bincount(
            np.rint(y[ok] - k * (x[ok] - 560)).astype(int) + 200, minlength=850
        )
        q = np.convolve(bins, np.ones(7), mode="same")
        scores.append([q.max(), k, q.argmax() - 200])
    score, slope, bias = max(scores)
    p = [slope, bias - 560 * slope]
    for w in [9, 7, 5, 5]:
        err = abs(y - np.polyval(p, x))
        good = ok & (err < w)
        p = np.polyfit(x[good], y[good], 1)
    keep = np.where(good)[0]
    groups = np.split(keep, np.flatnonzero(np.diff(keep) > 9) + 1)
    xs = max(groups, key=len)
    if len(xs) < 140:
        raise ValueError("Lost radar rail")
    u = np.r_[xs.min(), xs.max()]
    return np.stack([u, np.polyval(p, u)], axis=1)


SS = 2
WW = SS * W


class Scene:
    def __init__(self, root):
        self.frames = _load(root)
        observed = np.array([_top(im) for im in self.frames])
        self.center = observed.mean(axis=1)
        self.origins = np.rint(self.center - [W * 0.5, 193.0]).astype(int)
        self.origins[:, 1] = np.clip(self.origins[:, 1], 0, 960 - W)

    def _view(self, i):
        x, y = self.origins[i]
        return self.frames[i][y : y + W, x : x + W]

    def _base(self, i):
        return cv.warpAffine(
            self._view(i),
            np.float32([[SS, 0, 0], [0, SS, 0]]),
            (WW, WW),
            flags=cv.INTER_CUBIC,
            borderMode=cv.BORDER_REPLICATE,
        )

    def reference(self, t):
        return cv.resize(self._base(t // 2), (SIDE, SIDE), interpolation=cv.INTER_CUBIC)
