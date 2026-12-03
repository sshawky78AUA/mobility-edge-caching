"""Per-window reach and mean speed of the GeoLife trace pool (Fig. 6).
Reach as in mobility_stats.m: distinct SBSs with which a user stays at least
Ds within the Td + 1 samples that follow an instant (instants every 20 s)."""
import numpy as np
from scipy.io import loadmat
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def reach_of(cells, Td=60, Ds=10, step=20):
    out = []
    for t in range(0, cells.size - Td - 1, step):
        w = cells[t:t + Td + 1]
        cut = np.flatnonzero(np.diff(w)) + 1
        starts = np.r_[0, cut]; lens = np.diff(np.r_[starts, w.size])
        out.append(np.unique(w[starts][lens >= Ds]).size)
    return np.mean(out)


def main(L=1000.0, side=200.0):
    d = loadmat(os.path.join(HERE, "results", "trace", "geolife_segments.mat"))
    X, Y = d["segX"], d["segY"]
    n = int(L // side)
    spd = np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)).mean(axis=1)
    cells = (np.minimum(X // side, n - 1) * n + np.minimum(Y // side, n - 1)).astype(int)
    reach = np.array([reach_of(c) for c in cells])
    np.savetxt(os.path.join(HERE, "results", "revision", "trace", "window_speed_reach.csv"),
               np.c_[spd, reach], delimiter=",", header="mean_speed,reach", comments="", fmt="%.4f")
    return spd, reach


if __name__ == "__main__":
    s, r = main()
    print(len(s), "windows; mean reach", r.mean().round(3))
    for lo, hi in [(0, .2), (.2, 2), (2, 5), (5, 10), (10, 20), (20, 50)]:
        m = (s >= lo) & (s < hi)
        print(f"{lo}-{hi} m/s: {m.mean():.3f} of windows, reach {r[m].mean():.2f}")
