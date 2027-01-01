from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

N, FPS, SIZE, W = (120, 24, 2048, 720)
START = 12.0


def _load(root):
    gen = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(START)],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", "fps=24"],
    )
    try:
        if next(gen)["source_size"] != (1280, 720):
            raise ValueError("Cat wheel source changed")
        return [np.frombuffer(next(gen), "u1").reshape(720, 1280, 3) for _ in range(N)]
    finally:
        gen.close()


def _smooth(u):
    x = np.clip(u, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _crop(t):
    return int(round(261 + 192 * _smooth(t / 26.0) - 173 * _smooth((t - 98) / 21.0)))


class Scene:
    def __init__(self, root):
        self.images = _load(root)

    def _view(self, image, t):
        left = _crop(t)
        return cv.resize(
            image[:, left : left + W], (SIZE, SIZE), interpolation=cv.INTER_CUBIC
        )

    def reference(self, t):
        return self._view(self.images[t], t)
