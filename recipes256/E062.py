from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

S = 2048
N = 120
START, SPAN = (8.0, 5.0)
CROP_LEFT, CROP_TOP, CROP_WIDTH = (398, 110, 386)


def _read(root):
    return np.stack(
        list(
            fit.frames(
                {}, Path(root) / "source.video", START, SPAN, frames=N, w=960, h=540
            )
        )
    )


def _camera(images, exclusions=(), origin=60):
    cv.setRNGSeed(315)
    grey = np.stack([cv.cvtColor(i, cv.COLOR_BGR2GRAY) for i in images])
    ref = grey[origin]
    mask = np.full_like(ref, 255)
    for xmin, ymin, xmax, ymax in exclusions:
        mask[ymin:ymax, xmin:xmax] = 0
    p = cv.goodFeaturesToTrack(ref, 400, 0.005, 9, mask=mask, blockSize=5)
    aligned = []
    transform = []
    errors = []
    for im, mon in zip(images, grey):
        q, ok, err = cv.calcOpticalFlowPyrLK(
            ref, mon, p, None, winSize=(25, 25), maxLevel=4
        )
        take = (ok[:, 0] > 0) & (err[:, 0] < 32)
        if take.sum() < 17:
            raise ValueError("Not enough fixed landmarks")
        observed = q[take, 0].copy()
        wanted = p[take, 0].copy()
        M, used = cv.estimateAffinePartial2D(
            observed, wanted, ransacReprojThreshold=2.4, refineIters=10
        )
        if M is None or used.sum() < 12:
            raise ValueError("Camera track lost")
        shift = wanted - observed @ M[:, :2].T - M[:, 2]
        e = np.linalg.norm(shift[used[:, 0] > 0], axis=1)
        errors.append([int(used.sum()), float(np.median(e)), float(e.max())])
        aligned.append(cv.warpAffine(im, M, ref.shape[::-1], flags=cv.INTER_CUBIC))
        transform.append(M)
    return (np.stack(aligned), np.stack(transform), np.array(errors))


CAL = np.array([i for i in range(120) if i % 5 != 2])


def _large(im):
    return cv.resize(im, (S, S), interpolation=cv.INTER_CUBIC)


class Scene:
    def __init__(self, root):
        self.a, _, quality = _camera(
            _read(root), [(320, 0, 540, 255), (428, 176, 730, 525)]
        )

    def reference(self, t):
        return _large(
            self.a[
                t, CROP_TOP : CROP_TOP + CROP_WIDTH, CROP_LEFT : CROP_LEFT + CROP_WIDTH
            ]
        )
