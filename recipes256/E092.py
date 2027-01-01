from pathlib import Path
import cv2 as cv
import numpy as np
import decode as fit

N, S = (120, 2048)
START, SPAN = (6.78, 2.82)
ANCHOR = 7.9
K = 1.875
X0, Y0 = (186.0, 79.0)
D = 824


def _u(a):
    return np.uint8(np.clip(np.rint(a), 0, 255))


def _large(a):
    return cv.resize(_u(a), (S, S), interpolation=cv.INTER_CUBIC)


def _camera(root):
    cv.setRNGSeed(287)
    path = Path(root) / "source.video"

    def seq(start, count):
        return fit.frames({}, path, start, SPAN, frames=count, w=1920, h=1080)

    def small(a):
        return cv.cvtColor(
            cv.resize(a, (1024, 576), interpolation=cv.INTER_AREA), cv.COLOR_BGR2GRAY
        )

    ref = small(next(seq(ANCHOR, 1)))
    select = np.zeros_like(ref)
    select[175:461, 270:470] = 255
    select[240:437, 157:259] = 255
    select[300:459, 480:618] = 255
    points = cv.goodFeaturesToTrack(ref, 380, 0.001, 6, mask=select, blockSize=7)
    patch = ref[162:342, 298:471]
    support = []
    frames = []
    for t, im in enumerate(seq(START, N)):
        g = small(im)

        def match(k):
            tpl = cv.resize(patch, None, fx=k, fy=k)
            _, score, _, loc = cv.minMaxLoc(
                cv.matchTemplate(g, tpl, cv.TM_CCOEFF_NORMED)
            )
            return (score, loc, k)

        score, loc, k = max((match(k) for k in np.arange(0.87, 1.131, 0.025)))
        guess = np.ascontiguousarray(
            (points - [298.0, 162.0]) * k + np.float32(loc), dtype="f"
        )
        q, ok, err = cv.calcOpticalFlowPyrLK(
            ref,
            g,
            points,
            guess,
            flags=cv.OPTFLOW_USE_INITIAL_FLOW,
            winSize=(23, 23),
            maxLevel=3,
        )
        good = (ok[:, 0] > 0) & (err[:, 0] < 25.0)
        p, q = (points[good, 0], q[good, 0])
        if len(p) < 9:
            raise ValueError(("trestle tracking", t, len(p), loc, score))
        M, inliers = cv.estimateAffinePartial2D(
            p, q, ransacReprojThreshold=3.3, refineIters=12
        )
        if M is None or inliers.sum() < 5:
            raise ValueError(("structure registration", t, len(p), loc, score))
        residual = np.linalg.norm(q - p @ M[:, :2].T - M[:, 2], axis=1)
        M[:, 2] = K * (M[:, 2] + M[:, :2] @ [X0, Y0])
        corners = np.array([[x, y, 1.0] for x in (0, D - 1) for y in (0, D - 1)]) @ M.T
        support.append(
            [
                inliers.sum(),
                np.median(residual[inliers[:, 0] > 0]),
                corners[:, 1].min(),
                corners[:, 1].max(),
            ]
        )
        frames.append(
            cv.warpAffine(
                im,
                M,
                (D, D),
                flags=cv.WARP_INVERSE_MAP | cv.INTER_CUBIC,
                borderMode=cv.BORDER_REPLICATE,
            )
        )
    return (np.stack(frames), np.array(support))


class Scene:
    def __init__(self, root):
        self.images, support = _camera(root)

    def reference(self, t):
        return _large(self.images[t])
