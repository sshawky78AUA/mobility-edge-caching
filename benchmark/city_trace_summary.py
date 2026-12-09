"""Summary of city_trace.py: gain of MA over MPC by speed bin and transport mode,
with 95% intervals from a bootstrap over GeoLife users (2000 resamples)."""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
D = pd.read_csv(os.path.join(HERE, "results", "revision", "city_trace_windows.csv"))
bins = [0, 0.5, 2, 5, 10, 20, 60]
D["bin"] = pd.cut(D.speed, bins, right=False)
rng = np.random.default_rng(7)

def stat(g):
    u = g.groupby("user")[["n", "hit_mpc", "hit_ma", "K"]].sum()
    gain = 100 * (u.hit_ma.sum() / u.hit_mpc.sum() - 1)
    bs = []
    for _ in range(2000):
        s = u.iloc[rng.integers(0, len(u), len(u))]
        bs.append(100 * (s.hit_ma.sum() / max(s.hit_mpc.sum(), 1) - 1))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return pd.Series(dict(windows=g.idx.nunique(), users=len(u), mpc=u.hit_mpc.sum() / u.n.sum(),
                          ma=u.hit_ma.sum() / u.n.sum(), reach=u.K.sum() / u.n.sum(), gain=gain, lo=lo, hi=hi))

out = [("all", stat(D))]
out += [(f"speed {b}", stat(g)) for b, g in D.groupby("bin", observed=True)]
out += [(f"mode {m}", stat(g)) for m, g in D.groupby("mode") if g.idx.nunique() >= 5]
T = pd.DataFrame({k: v for k, v in out}).T
T.to_csv(os.path.join(HERE, "results", "revision", "city_trace_summary.csv"))
print(T.round(3).to_string())
