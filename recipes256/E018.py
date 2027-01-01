from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

N, FPS, SIDE = (120, 24, 2048)


def _read(root, start=0.0, n=120, fps=24):
    data = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(start)],
        output_params=[
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-vf",
            f"fps={fps},crop=1080:1080:350:0",
        ],
    )
    try:
        meta = next(data)
        if meta["source_size"] != (1920, 1080):
            raise ValueError("Requires the native TKH2-12 locomotive bell recording.")
        for _ in range(n):
            yield np.frombuffer(next(data), "u1").reshape(1080, 1080, 3)
    finally:
        data.close()


class Scene:
    def __init__(self, root):
        self.root = Path(root)
        self.iterator = None
        self.index = 0

    def reference(self, t):
        if not 0 <= t < N:
            raise IndexError(t)
        if self.iterator is None or t < self.index:
            if self.iterator is not None:
                self.iterator.close()
            self.iterator = _read(self.root)
            self.index = 0
        while self.index <= t:
            raw = next(self.iterator)
            self.index += 1
        if self.index == N:
            self.iterator.close()
            self.iterator = None
        return cv.resize(raw, (SIDE, SIDE), interpolation=cv.INTER_CUBIC)
