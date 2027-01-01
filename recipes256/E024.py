from pathlib import Path
import cv2 as cv
import imageio_ffmpeg as ff
import numpy as np

START, SPAN = (2.0, 5.0)
X, Y, WIDTH, PAD = (1040, 344, 668, 64)
L = WIDTH + 2 * PAD
SIZE, N = (2048, 120)
T = np.arange(N)


def _frames(root):
    stream = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3"],
        output_params=[
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-vf",
            f"trim=start={START},setpts=PTS-STARTPTS,fps=24,crop={L}:{L}:{X - PAD}:{Y - PAD}",
        ],
    )
    try:
        if next(stream)["source_size"] != (1920, 1080):
            raise ValueError("Unexpected acquisition size.")
        return [np.frombuffer(next(stream), "u1").reshape(L, L, 3) for _ in T]
    finally:
        stream.close()


def _crop(im):
    return im[PAD : PAD + WIDTH, PAD : PAD + WIDTH]


def _up(image):
    return cv.resize(image, (SIZE, SIZE), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        path = Path(root)
        self.images = _frames(path)

    def reference(self, t):
        return _up(_crop(self.images[t]))
