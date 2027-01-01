from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (1.13725, 5.0)
ANCHOR = 60
K = 1920.0 / 1024.0
ORG = np.float64([505.0, 140.0])
D = 540
BOTTOM = 205.0
CX = 96.0


def _u(a):
    return np.uint8(np.clip(np.rint(a), 0.0, 255.0))


def _large(a):
    return cv.resize(_u(a), (S, S), interpolation=cv.INTER_CUBIC)


def _sensor(root, w, h):
    return fit.frames({}, Path(root) / "source.video", START, SPAN, frames=N, w=w, h=h)


def _pose(root):
    cv.setRNGSeed(735)
    seq = np.stack(
        [cv.cvtColor(a, cv.COLOR_BGR2GRAY) for a in _sensor(root, 1024, 576)]
    )
    ref = seq[ANCHOR]
    support = np.zeros_like(ref)
    support[294:352, 495:685] = 255
    support[282:338, 411:493] = 255
    support[147:276, 512:689] = 255
    p = cv.goodFeaturesToTrack(ref, 580, 0.002, 5, mask=support, blockSize=5)[:, 0]
    patch = ref[294:351, 509:682]
    pose = []
    variation = []
    report = []
    for t, g in enumerate(seq):
        scores = cv.matchTemplate(g[215:420, 218:844], patch, cv.TM_CCOEFF_NORMED)
        _, score, _, at = cv.minMaxLoc(scores)
        offset = np.float32(at) + [218.0 - 509.0, 215.0 - 294.0]
        q, ok, err = cv.calcOpticalFlowPyrLK(
            ref,
            g,
            p.reshape(-1, 1, 2).copy(),
            np.asarray(p + offset, dtype=np.float32).reshape(-1, 1, 2).copy(),
            flags=cv.OPTFLOW_USE_INITIAL_FLOW,
            winSize=(25, 25),
            maxLevel=3,
        )
        q = q[:, 0]
        ok = (
            (ok[:, 0] > 0)
            & (err[:, 0] < 24.0)
            & (np.linalg.norm(q - p - offset, axis=1) < 26.0)
        )
        fixed = ok & (p[:, 1] >= 294) & (p[:, 0] >= 495)
        cargo = ok & (p[:, 0] < 493)
        unseen = ok & (p[:, 1] < 277)
        if fixed.sum() < 16 or unseen.sum() < 10 or score < 0.41:
            raise ValueError(
                ("lost stern or bridge", t, score, fixed.sum(), unseen.sum())
            )
        M, mask = cv.estimateAffinePartial2D(
            p[fixed],
            q[fixed],
            ransacReprojThreshold=1.75,
            maxIters=1400,
            refineIters=10,
        )
        if M is None or mask.sum() < 14:
            raise ValueError(("insufficient deck support", t))
        pred = p @ M[:, :2].T + M[:, 2]
        error = np.linalg.norm(q - pred, axis=1)
        scale = np.linalg.norm(M[:, 0])
        if not 0.84 < scale < 1.19 or abs(M[1, 0]) > 0.12:
            raise ValueError(("invalid change in vessel attitude", t, scale, M))
        delta = np.median((q - pred)[cargo, 0]) if cargo.sum() >= 5 else 0.0
        variation.append(np.clip(delta / (133.0 * scale), -0.075, 0.075))
        report.append(
            [
                float(score),
                int(mask.sum()),
                float(np.median(error[fixed])),
                float(np.median(error[unseen])),
                int(cargo.sum()),
            ]
        )
        pose.append(M)
    a = np.asarray(variation)
    smooth = cv.GaussianBlur(a[None], (13, 1), 2.35)[0]
    return (np.stack(pose), smooth - smooth[ANCHOR], np.array(report))


def _camera(M):
    focus = ORG + [CX, BOTTOM]
    seen = M[:, :2] @ focus + M[:, 2]
    dx = np.clip((seen[0] - focus[0]) * 0.15, -15.0, 15.0)
    x, y = np.rint(K * (seen - [dx, 0.0]) - [D * 0.5, D]).astype(int)
    if min(x, y) < 1 or x + D >= 1919 or y + D >= 1079:
        raise ValueError(("camera leaving source", x, y))
    A = M.copy()
    A[:, 2] += M[:, :2] @ ORG
    A = A * K
    A[:, 2] -= [x, y]
    inv = cv.invertAffineTransform(A)
    corners = np.array([[i, j, 1.0] for i in (0, D - 1) for j in (0, D - 1)]) @ inv.T
    if corners[:, 1].max() > 219.0:
        raise ValueError(("crop close to vessel name", corners))
    return (x, y, A, inv)


class Scene:
    def __init__(self, root):
        poses, self.yaw, support = _pose(root)
        self.images = []
        self.cameras = []
        for t, img in enumerate(_sensor(root, 1920, 1080)):
            x, y, A, inv = _camera(poses[t])
            self.images.append(img[y : y + D, x : x + D].copy())
            self.cameras.append((A, inv))

    def reference(self, t):
        return _large(self.images[t])
