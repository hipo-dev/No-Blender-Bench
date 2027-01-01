from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np

N, S, D, ONSET = (120, 2048, 674, 30)
LEFT, TOP = (562, 375)
DIGEST = "b0b4e8bb1cca8668e535291eb1c570b74c61510800e57a128eba9c2f60a6a468"


def large(x):
    return cv.resize(x, (S, S), interpolation=cv.INTER_CUBIC)


def read(root):
    p = Path(root) / "source.video"
    if hashlib.sha256(p.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("source version")
    stream = cv.VideoCapture(str(p), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    if abs(stream.get(cv.CAP_PROP_FPS) - 30.0) > 0.05:
        raise ValueError("capture clock")
    frames, pos, confidence = ([], [], [])
    for k in range(90):
        ok, f = stream.read()
        if not ok or f.shape != (1080, 1920, 3):
            raise ValueError("source frame")
        g = cv.cvtColor(f, cv.COLOR_BGR2GRAY)
        if k == 0:
            template = g[347:471, 914:1124].copy()
        _, score, _, (x, y) = cv.minMaxLoc(
            cv.matchTemplate(g[314:545, 814:1150], template, cv.TM_CCOEFF_NORMED)
        )
        pos.append([x - 100, y - 33])
        confidence.append(score)
        frames.append(f[TOP - 44 : TOP + D, LEFT : LEFT + D + 56].copy())
    stream.release()
    if min(confidence) < 0.83:
        raise ValueError(("nozzle landmark", min(confidence)))
    return (frames, np.float32(pos), float(min(confidence)))


class Scene:
    def __init__(self, root):
        wide, pos, score = read(root)
        self.frames = [f[44:, :D] for f in wide]
        self.clock = np.minimum(89.0, np.arange(N) * 90.0 / N)

    def reference(self, t):
        return large(self.frames[min(89, int(self.clock[t] + 0.5))])
