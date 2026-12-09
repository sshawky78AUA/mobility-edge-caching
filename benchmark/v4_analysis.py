"""V4 analyses from the per-request outputs of the main sweep (results/main_*.mat).

Writes results/revision/v4_*.csv:
  v4_delay.csv     per model and speed: hit ratio, mean delay over hits, mean
                   delay over all requests with a miss costing B seconds
                   (B = 20 and 60), delay on requests that MPC and MA both hit,
                   and the delay of MA-only hits; paired 95% intervals on the
                   MA - MPC differences
  v4_rules.csv     effective hit ratios and MA gain under the strict and the
                   accumulating rule
  v4_reference.csv ideal-diversity reference at the mean reach and averaged
                   over the per-request reach, and MA's share of each
  v4_gains.csv     gain of MA, blend, Prob over MPC with paired intervals
Policy columns: 0 MPC, 1 MA, 2 LRU, 3 LRU-s, 4 LFU, 5 blend, 6 Prob.
"""
import glob, os, sys
import numpy as np
import pandas as pd
from scipy.io import loadmat
from scipy.stats import t as tdist

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
OUT = os.path.join(RES, "revision")
N, C, GAMMA = 1000, 50, 0.8
p = np.arange(1, N + 1, dtype=float) ** -GAMMA; p /= p.sum(); cp = np.concatenate([[0], np.cumsum(p)])

def zmass(x):
    """Popularity mass of the x most popular files, linear between integers."""
    x = np.clip(x, 0, N); i = np.floor(x).astype(int); f = x - i
    return cp[i] + f * (cp[np.minimum(i + 1, N)] - cp[i])

def gstar(k):
    k = np.asarray(k, float)
    return np.where(k >= 1, zmass(k * C) / zmass(C) - 1, 0.0)

def ci(x):
    x = np.asarray(x, float); n = len(x)
    return x.mean(), tdist.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan

def load(f):
    r = loadmat(f, squeeze_me=True, struct_as_record=False)["res"]
    return r

def main():
    rows = []
    for f in sorted(glob.glob(os.path.join(RES, "main_*.mat"))):
        r = load(f)
        if not hasattr(r, "tc"):
            continue
        tc = np.asarray(r.tc, float); ta = np.asarray(r.tc_acc, float); kr = np.asarray(r.kr, float)
        hit = tc >= 0; hita = ta >= 0
        d = dict(model=r.model, v=float(r.v), seed=int(r.seed), reach_req=kr.mean())
        for j, nm in enumerate(["mpc", "ma", "lru", "lrus", "lfu", "blend", "prob"]):
            d[f"h_{nm}"] = hit[:, j].mean()
            d[f"ha_{nm}"] = hita[:, j].mean()
            d[f"dhit_{nm}"] = tc[hit[:, j], j].mean() if hit[:, j].any() else np.nan
            for B in (20, 60):
                d[f"dall{B}_{nm}"] = np.where(hit[:, j], tc[:, j], B).mean()
        both = hit[:, 0] & hit[:, 1]
        d["both"] = both.mean()
        d["dboth_mpc"] = tc[both, 0].mean() if both.any() else np.nan
        d["dboth_ma"] = tc[both, 1].mean() if both.any() else np.nan
        ma_only = hit[:, 1] & ~hit[:, 0]; mpc_only = hit[:, 0] & ~hit[:, 1]
        d["ma_only"] = ma_only.mean(); d["mpc_only"] = mpc_only.mean()
        d["d_ma_only"] = tc[ma_only, 1].mean() if ma_only.any() else np.nan
        d["d_mpc_only"] = tc[mpc_only, 0].mean() if mpc_only.any() else np.nan
        d["G_mean"] = float(gstar(kr.mean())); d["G_exp"] = float(gstar(kr).mean())
        rows.append(d)
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(OUT, "v4_per_run.csv"), index=False)
    out = []
    for (m, v), g in D.groupby(["model", "v"]):
        e = dict(model=m, v=v, n=len(g), reach=g.reach_req.mean())
        for nm in ["mpc", "ma", "lru", "lfu", "blend", "prob"]:
            e[f"h_{nm}"] = g[f"h_{nm}"].mean(); e[f"ha_{nm}"] = g[f"ha_{nm}"].mean()
        for k in ["ma", "blend", "prob"]:
            e[f"gain_{k}"], e[f"gain_{k}_hw"] = ci(100 * (g[f"h_{k}"] / g.h_mpc - 1))
            e[f"gaina_{k}"], e[f"gaina_{k}_hw"] = ci(100 * (g[f"ha_{k}"] / g.ha_mpc - 1))
        for nm in ["mpc", "ma"]:
            e[f"dhit_{nm}"] = g[f"dhit_{nm}"].mean()
            for B in (20, 60):
                e[f"dall{B}_{nm}"] = g[f"dall{B}_{nm}"].mean()
        for B in (20, 60):
            e[f"ddall{B}"], e[f"ddall{B}_hw"] = ci(g[f"dall{B}_ma"] - g[f"dall{B}_mpc"])
        e["both"] = g.both.mean(); e["dboth_mpc"] = g.dboth_mpc.mean(); e["dboth_ma"] = g.dboth_ma.mean()
        e["ddboth"], e["ddboth_hw"] = ci(g.dboth_ma - g.dboth_mpc)
        e["ma_only"] = g.ma_only.mean(); e["mpc_only"] = g.mpc_only.mean()
        e["d_ma_only"] = g.d_ma_only.mean(); e["d_mpc_only"] = g.d_mpc_only.mean()
        e["G_mean"] = g.G_mean.mean() * 100; e["G_exp"] = g.G_exp.mean() * 100
        out.append(e)
    T = pd.DataFrame(out)
    T.to_csv(os.path.join(OUT, "v4_summary.csv"), index=False)
    return T

if __name__ == "__main__":
    T = main()
    pd.set_option("display.width", 250)
    cols = sys.argv[1:] or ["model", "v", "n", "reach", "gain_ma", "gain_ma_hw", "gaina_ma", "dhit_mpc", "dhit_ma",
                            "dall60_mpc", "dall60_ma", "dboth_mpc", "dboth_ma", "d_ma_only", "G_mean", "G_exp"]
    print(T[cols].round(3).to_string())
