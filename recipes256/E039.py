import hashlib
from pathlib import Path
import cv2 as cv
import imageio_ffmpeg as ff
import numpy as np

N, OUT, SIDE = (120, 2048, 352)
LEFT, TOP = (116, 816)
START, SPAN = (0.0, 5.0)


def _large(im):
    return cv.resize(im, (OUT, OUT), interpolation=cv.INTER_CUBIC)


def _read(root):
    src = Path(root) / "source.video"
    data = src.read_bytes()
    if (
        hashlib.sha1(data).hexdigest() != "8f3db893782900a50ad2d6ca83721905d27738bc"
        or hashlib.sha256(data).hexdigest()
        != "493e3d2d905e1f62480a79435c12ab3229e2a6c5e15c895406c5f10ffadc8144"
    ):
        raise ValueError("Unexpected source version")
    filt = (
        f"trim=start={START},setpts=PTS-STARTPTS,fps=24,crop={SIDE}:{SIDE}:{LEFT}:{TOP}"
    )
    stream = ff.read_frames(
        str(src),
        pix_fmt="bgr24",
        input_params=["-threads", "2"],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", filt],
    )
    try:
        if next(stream)["source_size"] != (1080, 1920):
            raise ValueError("Unexpected source dimensions")
        for _ in range(N):
            yield np.frombuffer(next(stream), "u1").reshape(SIDE, SIDE, 3)
    finally:
        stream.close()


class Scene:
    def __init__(self, root):
        self.real = list(_read(root))

    def reference(self, t):
        return _large(self.real[t])
