"""Compare re-run results with a stored copy, field by field.

Usage: python3 check_reproduction.py NEW_DIR OLD_DIR [pattern]
Every main_*.mat in OLD_DIR that also exists in NEW_DIR is compared on the
fields the paper reports (snapshot and effective hit ratios, delays, D2D
offloading, mobility statistics). Prints the largest absolute difference.
"""
import glob, os, sys
import numpy as np
from scipy.io import loadmat

FIELDS = ["snap", "eff", "delay", "d2d", "d2d_own", "K"]
STATS = ["mean_speed", "mean_sojourn", "handovers_per_hour", "mean_contact",
         "mean_intercontact", "p_stay_first", "mean_reach"]

def load(f):
    return loadmat(f, squeeze_me=True, struct_as_record=False)["res"]

def main(new, old, pat="main_*.mat"):
    worst, n, bad = 0.0, 0, []
    for fo in sorted(glob.glob(os.path.join(old, pat))):
        fn = os.path.join(new, os.path.basename(fo))
        if not os.path.exists(fn):
            continue
        a, b = load(fn), load(fo)
        d = 0.0
        for k in FIELDS:
            x, y = np.atleast_1d(getattr(a, k)).astype(float), np.atleast_1d(getattr(b, k)).astype(float)
            d = max(d, np.nanmax(np.abs(x - y)) if x.size else 0.0)
        for k in STATS:
            x, y = float(getattr(a.stats, k)), float(getattr(b.stats, k))
            if not (np.isnan(x) and np.isnan(y)):
                d = max(d, abs(x - y))
        n += 1; worst = max(worst, d)
        if d > 1e-9:
            bad.append((os.path.basename(fo), d))
    print(f"{n} runs compared; largest difference {worst:.3g}; {len(bad)} differ")
    for f, d in bad[:20]:
        print("  ", f, d)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
