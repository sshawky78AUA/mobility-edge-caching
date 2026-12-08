"""User-level bootstrap interval for the GeoLife gain of the mobility-aware
placement over MPC (Section 6, trace subsection).

Each run draws 200 one-hour windows; several windows can come from the same
GeoLife user, so windows are not independent. We resample GeoLife users with
replacement and recompute the gain from the per-user hit counts that
eval_requests stores (user_eff, user_K) and the window ids (trace_idx).
"""
import glob
import os

import numpy as np
from scipy.io import loadmat

HERE = os.path.dirname(os.path.abspath(__file__))


def load_runs(folder):
    runs = []
    for f in sorted(glob.glob(os.path.join(folder, "main_trace_*.mat"))):
        r = loadmat(f, squeeze_me=True, struct_as_record=False)["res"]
        runs.append((np.atleast_2d(r.user_eff), np.ravel(r.user_K), np.ravel(r.trace_idx).astype(int) - 1))
    return runs


def main(folder=None, B=2000, seed=1):
    folder = folder or os.path.join(HERE, "results", "revision", "trace")
    segU = np.ravel(loadmat(os.path.join(HERE, "results", "trace", "geolife_segments.mat"))["segU"])
    runs = load_runs(folder)
    # hits of MPC (column 0) and MA (column 1) per GeoLife user, summed over runs
    users = np.unique(segU)
    pos = {u: i for i, u in enumerate(users)}
    hm = np.zeros(users.size); ha = np.zeros(users.size)
    for eff, K, idx in runs:
        g = np.array([pos[u] for u in segU[idx]])
        np.add.at(hm, g, eff[:, 0]); np.add.at(ha, g, eff[:, 1])
    used = (hm + ha) > 0
    hm, ha = hm[used], ha[used]
    gain = 100 * (ha.sum() / hm.sum() - 1)
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        s = rng.integers(0, hm.size, hm.size)
        bs.append(100 * (ha[s].sum() / hm[s].sum() - 1))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(runs=len(runs), users=int(used.sum()), gain=gain, lo=lo, hi=hi)


if __name__ == "__main__":
    print(main())
