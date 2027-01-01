from pathlib import Path
import numpy as np
import cv2 as cv
import decode as fit

N, S = (120, 2048)
START, SPAN = (33.3, 5.0)
X, Y, D = (274, 35, 1010)


def _large(im):
    a = np.uint8(np.clip(np.rint(im), 0.0, 255.0))
    return cv.resize(a, (S, S), interpolation=cv.INTER_CUBIC)


def _max_sub(a, b, c):
    return np.clip(0.5 * (c - a) / max(1e-06, 2.0 * b - c - a), -0.6, 0.6)


def _locks(frame, ref):
    pts = []
    for u in (435, 508, 584, 666, 743):
        y0, y1 = (199, 302)
        w = 67
        rx, ry = (99, 23)
        sample = ref[y0:y1, u - w : u + w]
        roi = frame[y0 - ry : y1 + ry, u - w - rx : u + w + rx]
        cost = cv.matchTemplate(roi, sample, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv.minMaxLoc(cost)
        if score < 0.66 or x <= 0 or y <= 0 or (x >= 2 * rx) or (y >= 2 * ry):
            continue
        dx = 2 * (x - rx + _max_sub(*cost[y, x - 1 : x + 2].tolist()))
        dy = 2 * (y - ry + _max_sub(*cost[y - 1 : y + 2, x].tolist()))
        pts.append([2 * u, dx, dy, score])
    if len(pts) < 3:
        raise ValueError("Insufficient observations of steel lands")
    pts = np.array(pts)
    origin = 1140.0
    design = np.column_stack([np.ones(len(pts)), pts[:, 0] - origin])
    target = pts[:, 1:3]
    initial = np.median(target, axis=0)
    robust = 1.0 / (1.0 + np.sum(((target - initial) / 4.0) ** 2, axis=1))
    for _ in range(3):
        w = (robust * pts[:, 3] ** 3)[:, None]
        mat = np.linalg.lstsq(design * w, target * w, rcond=None)[0]
        err = np.linalg.norm(design @ mat - target, axis=1)
        robust = 1.0 / (1.0 + (err / 1.8) ** 2)
    dx, dy = mat[0]
    sx, sy = mat[1]
    affine = np.array([[1.0 + sx, -sy], [sy, 1.0 + sx]])
    anchor = np.array([origin, 501.0])
    trans = anchor + [dx, dy] + affine @ ([X, Y] - anchor)
    M = np.column_stack([affine, trans])
    edge = np.array([[a, b, 1.0] for a in (0, D - 1) for b in (0, D - 1)]) @ M.T
    if np.any(edge < 2.0) or np.any(edge > [1917.0, 1077.0]) or np.median(err) > 3.5:
        raise ValueError(("Unstable tool registration", mat, err, edge))
    return (M, float(np.median(err)), float(np.median(pts[:, 3])))


def _stabilize(root):
    src = Path(root) / "source.video"
    views = list(fit.frames({}, src, START, SPAN, frames=N, w=1920, h=1080))

    def template(z):
        gray = cv.cvtColor(z, cv.COLOR_BGR2GRAY)
        return cv.resize(gray, (960, 540), interpolation=cv.INTER_AREA)

    reference = template(views[N // 2])
    poses = []
    errors = []
    for i, frame in enumerate(views):
        m, err, score = _locks(template(frame), reference)
        poses.append(m)
        errors.append((err, score))
        views[i] = cv.warpAffine(
            frame, m, (D, D), flags=cv.WARP_INVERSE_MAP | cv.INTER_CUBIC
        )
    return (views, np.array(poses), np.array(errors))


class Scene:
    def __init__(self, root):
        self.views, poses, accuracy = _stabilize(root)

    def reference(self, t):
        return _large(self.views[t])
