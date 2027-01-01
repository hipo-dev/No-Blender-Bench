from pathlib import Path
import hashlib
import cv2 as cv
import numpy as np
import decode as fit

WIDTH, HEIGHT = (1280, 720)
INPUT = "76f9d5bee5273b052a803bf1ca7d603fa508a85803ec44d2fc70ad09e2c27e38"
X0, Y0, D = (347, 158, 452)
START, SPAN, FIRST = (7.5, 5, 24)
S, N = (2048, 120)
KEY = np.r_[np.arange(0, 119, 2), 119]


def capture(root):
    path = Path(root) / "source.video"
    if hashlib.sha256(path.read_bytes()).hexdigest() != INPUT:
        raise ValueError("input edition")
    samples = fit.frames({}, path, START, SPAN, N, w=WIDTH, h=HEIGHT)
    frames = [
        np.ascontiguousarray(im[Y0 : Y0 + D, X0 : X0 + D]).copy() for im in samples
    ]
    if len(frames) != N:
        raise ValueError("input truncated")
    return frames


def smooth(x):
    a = np.clip(x, 0.0, 1.0)
    return a * a * (3.0 - 2.0 * a)


def pixels(a):
    return np.uint8(np.clip(np.rint(a), 0.0, 255.0))


def enlarge(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


def relation(origin, nextimage, box=None):
    region = np.zeros_like(origin)
    if box is None:
        region[:] = 255
    else:
        x, y, w, h = box
        region[y : y + h, x : x + w] = 255
    pts = cv.goodFeaturesToTrack(origin, 240, 0.011, 7, mask=region)
    if pts is None or len(pts) < 8:
        raise ValueError("insufficient camera anchors")
    xy, status, err = cv.calcOpticalFlowPyrLK(
        origin, nextimage, pts, None, winSize=(31, 31), maxLevel=4
    )
    good = (status.ravel() > 0) & (err.ravel() < 30.0)
    if good.sum() < 7:
        raise ValueError("lost surface")
    rot, inliers = cv.estimateAffinePartial2D(
        pts[good], xy[good], ransacReprojThreshold=2.4
    )
    if rot is None or inliers.sum() < 5:
        raise ValueError("weak camera fit")
    pred = apply(pts[good].reshape(-1, 2), rot)
    ref = xy[good].reshape(-1, 2)
    return (rot, np.percentile(np.linalg.norm(pred - ref, axis=1), 65))


def apply(points, mat):
    return np.asarray(points) @ mat[:, :2].T + mat[:, 2]


def track(images, box=None):
    mono = [cv.cvtColor(im, cv.COLOR_BGR2GRAY) for im in images]
    pairs = [relation(mono[0], im, box) for im in mono]
    return (
        np.stack([p[0] for p in pairs]),
        float(np.percentile([p[1] for p in pairs], 95)),
    )


def sample(im, pose):
    return cv.warpAffine(
        im,
        pose,
        (D, D),
        flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP,
        borderMode=cv.BORDER_REFLECT,
    )


GUIDE = np.float32(
    [
        [323, 281],
        [338, 241],
        [354, 207],
        [374, 181],
        [400, 153],
        [436, 131],
        [470, 119],
        [491, 125],
        [512, 151],
        [522, 185],
        [522, 221],
        [516, 258],
        [506, 292],
    ]
) * (D / 620.0)
BOX = (198, 42, 221, 222)
R = D * 5.5 / 620.0


def path(knots):
    controls = np.vstack([knots[0], knots, knots[-1]])
    u = np.linspace(0.0, 1.0, 36, endpoint=False)[:, None]
    q = []
    for i in range(len(knots) - 1):
        a, b, c, d = controls[i : i + 4]
        q.append(
            0.5
            * (
                2.0 * b
                + (-a + c) * u
                + (2.0 * a - 5.0 * b + 4.0 * c - d) * u * u
                + (-a + 3.0 * b - 3.0 * c + d) * u * u * u
            )
        )
    return np.float32(np.vstack(q + [knots[-1]]))


def centroid(im, P):
    pts = path(GUIDE)
    tangents = np.gradient(pts, axis=0)
    normals = np.column_stack([-tangents[:, 1], tangents[:, 0]])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    distances = np.arange(-9, 10)
    offsets = pts[:, None, :] + distances[None, :, None] * normals[:, None, :]
    q = np.float32(apply(offsets.reshape(-1, 2), P).reshape(offsets.shape))
    values = cv.remap(im, q, None, cv.INTER_LINEAR)
    b, g, r = cv.split(np.float32(values))
    w = np.maximum(b - r - 23.0, 0.0) * smooth((190.0 - g) / 55.0)
    k = np.sum(w * distances, axis=1) / np.maximum(np.sum(w, axis=1), 1.0)
    offset = np.convolve(k, np.ones(15) / 15.0, mode="same")
    return np.float32(pts + offset[:, None] * normals)


def stroke(pts, r):
    mask = np.zeros((D, D), "u1")
    cv.polylines(
        mask,
        [np.int32(np.rint(pts * 16))],
        False,
        255,
        max(1, int(np.rint(2.0 * r))),
        cv.LINE_AA,
        shift=4,
    )
    return np.float32(mask) / 255.0


class Scene:
    def __init__(self, root):
        self.images = capture(root)
        self.pose, drift = track(self.images, BOX)
        observed = np.stack([centroid(im, M) for im, M in zip(self.images, self.pose)])
        self.wire = np.median(observed[KEY], axis=0)
        plate = np.float32(
            np.median(
                np.stack([sample(self.images[t], self.pose[t]) for t in KEY[::4]]),
                axis=0,
            )
        )
        hole = stroke(self.wire, R + 2.0)
        self.fill = cv.inpaint(
            pixels(plate), np.uint8(hole > 0.18), 4, cv.INPAINT_TELEA
        )

    def reference(self, t):
        return enlarge(self.images[t])
