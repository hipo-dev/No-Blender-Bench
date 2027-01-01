from pathlib import Path
import cv2 as cv
import numpy as np
import imageio_ffmpeg as ff

N, S, W = (120, 2048, 828)
START, SPAN = (3.75, 5.0)
OFFSET = np.float32([650, 70])
T = np.arange(N)
ROOT = np.float32([225, 88])
RIM = np.float32(
    [
        [215, 77],
        [232, 77],
        [249, 80],
        [265, 93],
        [271, 110],
        [278, 133],
        [284, 171],
        [284, 203],
        [280, 230],
        [272, 252],
        [260, 270],
        [241, 286],
        [215, 300],
        [194, 305],
        [175, 308],
        [154, 306],
        [141, 300],
        [124, 296],
        [104, 289],
        [87, 275],
        [70, 266],
        [54, 246],
        [48, 231],
        [50, 213],
        [59, 198],
        [76, 176],
        [103, 145],
        [132, 115],
        [147, 103],
        [160, 109],
        [169, 118],
        [187, 112],
        [201, 101],
    ]
)


def _gray(a):
    mono = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
    return cv.GaussianBlur(
        np.minimum(mono.astype("f") * 2.05, 255).astype("u1"), (7, 7), 1.35
    )


def _motion(views):
    initial = np.float32([[1.0, 0.0, 160.0], [0.0, 1.0, 285.0]])
    ref = views[100][285:655, 160:510]
    mask = np.zeros(ref.shape, "u1")
    cv.fillConvexPoly(mask, np.int32(RIM), 255)
    mask[:94] = 0
    mask[94:120, :198] = 0
    good = cv.goodFeaturesToTrack(
        ref, 220, 0.001, 8.0, mask=cv.erode(mask, np.ones((15, 15), "u1"))
    )[:, 0, :]
    frames = [None] * len(views)
    frames[100] = (initial, 1.0, len(good))
    for direction in [-1, 1]:
        M = initial.copy()
        prior = 100
        for t in range(100 + direction, 120 if direction > 0 else -1, direction):
            p0 = good @ M[:, :2].T + M[:, 2]
            dst, valid, e = cv.calcOpticalFlowPyrLK(
                views[prior], views[t], p0, None, winSize=(39, 39), maxLevel=3
            )
            ok = valid.ravel().astype(bool) & (e.ravel() < 45.0)
            if np.count_nonzero(ok) > 8:
                Next, _ = cv.estimateAffine2D(
                    good[ok], dst[ok], method=cv.RANSAC, ransacReprojThreshold=5.0
                )
                if Next is not None:
                    M = Next.astype("f")
            aligned = cv.warpAffine(
                views[t], M, (350, 370), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP
            )
            refined, valid, e = cv.calcOpticalFlowPyrLK(
                ref, aligned, good, None, winSize=(31, 31), maxLevel=2
            )
            ok = (
                valid.ravel().astype(bool)
                & (e.ravel() < 49.0)
                & (np.linalg.norm(refined - good, axis=1) < 26)
            )
            if ok.sum() > 12:
                P, _ = cv.estimateAffine2D(
                    good[ok], refined[ok], method=cv.RANSAC, ransacReprojThreshold=4.0
                )
                if P is not None and 0.84 < np.linalg.det(P[:, :2]) < 1.22:
                    M = np.float32(M @ np.vstack([P, [0, 0, 1]]))
            aligned = cv.warpAffine(
                views[t], M, (350, 370), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP
            )
            score = np.corrcoef(ref[mask > 0], aligned[mask > 0])[0, 1]
            frames[t] = (M.copy(), score, ok.sum())
            prior = t
    return frames


def _read(root, start=START, n=N):
    gen = ff.read_frames(
        str(Path(root) / "source.video"),
        pix_fmt="bgr24",
        input_params=["-threads", "3", "-ss", str(start)],
        output_params=["-filter_threads", "1", "-threads", "1", "-vf", "fps=24"],
    )
    try:
        if next(gen)["source_size"] != (1920, 1080):
            raise ValueError("Wrong monarch crop")
        for _ in range(n):
            yield np.frombuffer(next(gen), np.uint8).reshape(1080, 1920, 3)
    finally:
        gen.close()


def _smooth(v):
    t = np.clip(v, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _atlas(reference):
    ink = reference[285:655, 160:510].astype("f")
    mask = np.zeros(ink.shape[:2], "u1")
    cv.fillPoly(mask, [np.int32(RIM)], 1)
    dist = cv.distanceTransform(mask, cv.DIST_L2, 5) - cv.distanceTransform(
        1 - mask, cv.DIST_L2, 5
    )
    edge = _smooth((dist - 1.0) / 3.4)
    ink = ink * edge[..., None] + np.float32([18.0, 9.0, 17.0]) * (
        1.0 - edge[..., None]
    )
    return (ink, dist)


def _sigma(v, mask):
    x = cv.Laplacian(cv.cvtColor(v, cv.COLOR_BGR2GRAY), cv.CV_32F)
    rms = np.sqrt(np.mean(x[mask] ** 2))
    return float(np.clip(2.75 - 0.18 * rms, 0.4, 2.45))


def _fit(root):
    cv.setRNGSeed(20187)
    views = []
    gray = []
    for a in _read(root):
        patch = a[70:950, 650:1500].copy()
        views.append(patch)
        gray.append(_gray(patch))
    observations = _motion(gray)
    M = np.array([m for m, _, _ in observations])
    pivots = M[:, :, :2] @ ROOT + M[:, :, 2]
    matrices = cv.GaussianBlur(M[:, :, :2].reshape(N, 4), (1, 5), 0.59).reshape(N, 2, 2)
    M[:, :, :2] = matrices
    M[:, :, 2] = pivots - matrices @ ROOT
    texture, dist = _atlas(views[100])
    mask = (dist > 16.0) & (texture[:, :, 2] > 65)
    source_rgb = np.mean(texture[mask], 0)
    gains = []
    blur = []
    for view, tr in zip(views, M):
        tile = cv.warpAffine(
            view, tr, (350, 370), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP
        )
        blur.append(_sigma(tile, dist > 9.0))
        gains.append(np.clip(np.mean(tile[mask], 0) / source_rgb, 0.71, 1.4))
    fit = T % 5 != 2
    gains = np.array(gains, dtype="f")
    idx = T[~fit]
    gains[idx] = (gains[idx - 1] + gains[idx + 1]) * 0.5
    gains = cv.GaussianBlur(gains, (1, 5), 0.67)
    return (M, texture, dist, gains, blur, observations)


class Scene:
    def __init__(self, root):
        self.root = Path(root)
        self.M, self.texture, self.dist, self.gains, self.blur, obs = _fit(self.root)
        self.reader = None
        pivots = self.M[:, :, :2] @ ROOT + self.M[:, :, 2]
        origins = (
            cv.GaussianBlur(pivots, (1, 11), 1.82) + OFFSET - np.float32([415, 207])
        )
        self.crop = np.clip(np.rint(origins), 0, [1920 - W, 1080 - W]).astype("i")

    def _crop(self, t):
        if self.reader is None or t < self.next - 1:
            if self.reader is not None:
                self.reader.close()
            self.reader = _read(self.root)
            self.next = 0
        if t == self.next - 1:
            return self.cached
        while self.next <= t:
            frame = next(self.reader)
            self.next += 1
        x, y = self.crop[t]
        self.cached = frame[y : y + W, x : x + W].copy()
        if self.next == N:
            self.reader.close()
        return self.cached

    def reference(self, t):
        return cv.resize(self._crop(t), (S, S), interpolation=cv.INTER_CUBIC)
