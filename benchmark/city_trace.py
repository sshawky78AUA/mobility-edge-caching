"""GeoLife on an unfolded city grid (R6): small-cell caching with real geometry.

200 m cells over the whole extent of the trace. The users are split in two
halves; W and pi are estimated from one half's windows (as in estimate_reach.m:
every 10 s, the cells where the user then stays at least Ds within Td) and the
other half is tested, then the halves swap. The mobility-aware placement
maximizes the objective of Eq. (3) cell by cell, in two passes over the cells
in decreasing order of pi; a cell no training user visits keeps MPC. Requests
are Poisson (1/120 per user and second) over each test window's hour, files
Zipf(0.8) over 1000, caches of 50, delivery by the strict rule (Ds = 10 s of
uninterrupted stay within Td = 60 s).
Output: results/revision/city_trace_windows.csv (per window and seed) and a
summary by speed bin and transport mode with user-level bootstrap intervals.
"""
import os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CELL, TD, DS, STEP, TSIM, C, N, LAM = 200.0, 60, 10, 10, 3600, 50, 1000, 1 / 120
p = np.arange(1, N + 1, dtype=float) ** -0.8; p /= p.sum()

def cells(X, Y):
    ix = np.floor(X / CELL).astype(np.int64); iy = np.floor(Y / CELL).astype(np.int64)
    return ix * 1_000_003 + iy

def runs(s):
    """Run starts, lengths and values of an integer sequence."""
    ch = np.r_[True, s[1:] != s[:-1]]
    st = np.flatnonzero(ch); ln = np.diff(np.r_[st, len(s)])
    return st, ln, s[st]

def stays(st, ln, vals, a, b):
    """Cells with an uninterrupted stay >= DS inside [a, b] (inclusive) and the
    time from a to the start of each stay (clipped)."""
    e = st + ln - 1
    k = np.flatnonzero((e >= a) & (st <= b))
    s0 = np.maximum(st[k], a); e0 = np.minimum(e[k], b)
    L = e0 - s0 + 1
    ok = L >= DS
    return vals[k][ok], (s0 - a)[ok]

def train(S_list):
    W, cnt, occ = {}, {}, {}
    for S in S_list:
        st, ln, vals = runs(S)
        u, c = np.unique(S[:TSIM], return_counts=True)
        for a, b in zip(u, c):
            occ[a] = occ.get(a, 0) + b
        for t in range(0, TSIM, STEP):
            b0 = S[t]
            ok, _ = stays(st, ln, vals, t, t + TD)
            row = W.setdefault(b0, {})
            for b2 in set(ok.tolist()):
                row[b2] = row.get(b2, 0) + 1
            cnt[b0] = cnt.get(b0, 0) + 1
    for b0, row in W.items():
        for b2 in row:
            row[b2] /= cnt[b0]
    tot = sum(occ.values())
    pi = {b: v / tot for b, v in occ.items()}
    return W, pi

def place(W, pi, passes=2):
    """Maximize sum_b pi_b sum_f p_f [1 - prod_b2 (1 - x(b2,f) W(b,b2))] cell by cell."""
    R = {}
    for b, row in W.items():
        for b2, w in row.items():
            R.setdefault(b2, []).append((b, min(w, 1 - 1e-6)))
    logM = {b: np.zeros(N) for b in W}
    X = {}
    order = sorted(R, key=lambda b2: -sum(pi.get(b, 0) * w for b, w in R[b2]))
    for _ in range(passes):
        for b2 in order:
            orig = R[b2]
            bs = [b for b, _ in orig]; ws = np.array([w for _, w in orig]); lw = np.log1p(-ws)
            if b2 in X:                                   # take this cell's files out
                for b, l in zip(bs, lw):
                    logM[b][X[b2]] -= l
            Mm = np.exp(np.vstack([logM[b] for b in bs]))  # miss prob per origin and file
            g = p * ((np.array([pi.get(b, 0) for b in bs]) * ws) @ Mm)
            sel = np.argpartition(-g, C)[:C]
            X[b2] = sel
            for b, l in zip(bs, lw):
                logM[b][sel] += l
    return {b: set(v.tolist()) for b, v in X.items()}

def evaluate(S_list, Xma, rng):
    out = []
    mpc = set(range(C))
    for S in S_list:
        st, ln, vals = runs(S)
        n = rng.poisson(LAM * TSIM)
        ts = rng.integers(0, TSIM, n); fs = rng.choice(N, n, p=p)
        h0 = h1 = 0; K = 0
        for t, f in zip(ts, fs):
            ok, _ = stays(st, ln, vals, t + 1, t + 1 + TD)
            K += len(set(ok.tolist()))
            if f < C and len(ok):
                h0 += 1
            if any(f in Xma.get(b, mpc) for b in ok):
                h1 += 1
        out.append((n, h0, h1, K))
    return np.array(out)

def main(seeds=(1, 2, 3)):
    d = np.load(os.path.join(HERE, "results", "trace", "geolife_city.npz"))
    X, Y, U, Mo = d["X"], d["Y"], d["U"], d["M"]
    S_all = [cells(x, y) for x, y in zip(X, Y)]
    speed = np.hypot(np.diff(X[:, :TSIM + 1], axis=1), np.diff(Y[:, :TSIM + 1], axis=1)).mean(axis=1)
    users = np.unique(U)
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        half = set(rng.permutation(users)[: len(users) // 2].tolist())
        for test_half in (0, 1):
            tr = [i for i in range(len(U)) if (U[i] in half) != (test_half == 0)]
            te = [i for i in range(len(U)) if (U[i] in half) == (test_half == 0)]
            W, pi = train([S_all[i] for i in tr])
            Xma = place(W, pi)
            res = evaluate([S_all[i] for i in te], Xma, rng)
            for i, r in zip(te, res):
                rows.append(dict(seed=seed, idx=i, user=int(U[i]), mode=str(Mo[i]), speed=speed[i],
                                 n=r[0], hit_mpc=r[1], hit_ma=r[2], K=r[3]))
            print(f"seed {seed} half {test_half}: {len(tr)} train, {len(te)} test windows, "
                  f"{len(Xma)} cells placed; MPC {res[:,1].sum()/res[:,0].sum():.3f} MA {res[:,2].sum()/res[:,0].sum():.3f}", flush=True)
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(HERE, "results", "revision", "city_trace_windows.csv"), index=False)
    return D

if __name__ == "__main__":
    main()
