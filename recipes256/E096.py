from pathlib import Path
import imageio_ffmpeg as ff
import numpy as np

N, SIDE, FPS, START = (120, 2048, 25, 4.52)


def _decoder(root):
    data = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "4", "-ss", str(START)],
        output_params=[
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-vf",
            "crop=2048:2048:1000:0",
        ],
    )
    meta = next(data)
    if meta["source_size"] != (3840, 2160) or abs(meta["fps"] - FPS) > 0.01:
        data.close()
        raise ValueError(
            "Requires the original 3840 x 2160 25 Hz Griffith acquisition."
        )
    return data


class Scene:
    def __init__(self, root):
        self.root = Path(root)
        self._stream = None
        self._index = 0

    def reference(self, t):
        if t < 0 or t >= N:
            raise IndexError(t)
        if self._stream is None or t < self._index:
            if self._stream is not None:
                self._stream.close()
            self._stream = _decoder(self.root)
            self._index = 0
        while self._index <= t:
            raw = next(self._stream)
            self._index += 1
        if self._index == N:
            self._stream.close()
            self._stream = None
        return np.frombuffer(raw, "u1").reshape(SIDE, SIDE, 3)
