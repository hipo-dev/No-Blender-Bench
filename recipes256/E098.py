from pathlib import Path
import numpy as np
import cv2 as cv
import imageio_ffmpeg as ff

N, FPS, S = (120, 24, 2048)
START, DURATION = (2.1, 5.0)
LEFT, TOP, WIDTH = (309, 895, 542)


def _read(root):
    gen = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(START)],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", "fps=24"],
    )
    try:
        if next(gen)["source_size"] != (1080, 1920):
            raise ValueError("Wrong mill camera")
        for _ in range(N):
            yield np.frombuffer(next(gen), np.uint8).reshape(1920, 1080, 3)
    finally:
        gen.close()


class Scene:
    def __init__(self, root):
        self.root = Path(root)
        self.reader = None

    def reference(self, t):
        if not 0 <= t < N:
            raise IndexError(t)
        if self.reader is None or t < self.index:
            if self.reader is not None:
                self.reader.close()
            self.reader = _read(self.root)
            self.index = 0
        while self.index <= t:
            frame = next(self.reader)
            self.index += 1
        if self.index == N:
            self.reader.close()
            self.reader = None
        crop = frame[TOP : TOP + WIDTH, LEFT : LEFT + WIDTH]
        return cv.resize(crop, (S, S), interpolation=cv.INTER_CUBIC)
