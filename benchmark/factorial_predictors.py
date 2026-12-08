"""Factorial reach test (random walk at 5 m/s; cell side x Td x Ds): how well
each candidate statistic predicts the gain of the mobility-aware placement.

Besides reach, handover rate and P(stay >= Ds), two statistics that also see
the deadline (review round 2, N5): expected handovers within Td
(handover rate x Td) and distance covered within Td divided by the cell side.
Reports R^2 of a straight-line fit and the error of leave-one-cell-size-out
prediction (fit on two cell sizes, predict the third).
"""
import glob
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def table(root=None):
    root = root or os.path.join(HERE, "results", "revision")
    rows = []
    for d in sorted(glob.glob(os.path.join(root, "factorial_*"))):
        f = os.path.join(d, "raw.csv")
        if not os.path.exists(f):
            continue
        n, td, ds = map(int, re.findall(r"\d+", os.path.basename(d)))
        r = pd.read_csv(f)
        m = r[r.model != "static"].mean(numeric_only=True)
        side = 1000.0 / n
        rows.append(dict(nSide=n, side=side, Td=td, Ds=ds,
                         gain=100 * (m.eff_ma / m.eff_mpc - 1),
                         reach=m.mean_reach, handover=m.handovers_per_hour,
                         p_stay=m.p_stay_first,
                         handovers_in_Td=m.handovers_per_hour * td / 3600.0,
                         dist_over_side=m.mean_speed * td / side))
    return pd.DataFrame(rows)


def evaluate(F):
    out = []
    for c in ["reach", "handovers_in_Td", "dist_over_side", "handover", "p_stay"]:
        x, y = F[c].values, F.gain.values
        r2 = np.corrcoef(x, y)[0, 1] ** 2
        err = []
        for s in F.side.unique():               # leave one cell size out
            tr, te = F.side != s, F.side == s
            a, b = np.polyfit(x[tr], y[tr], 1)
            err.append(np.abs(a * x[te] + b - y[te]))
        out.append(dict(statistic=c, R2=r2, leave_one_size_out_mae=np.concatenate(err).mean()))
    return pd.DataFrame(out)


if __name__ == "__main__":
    F = table()
    print(len(F), "configurations")
    E = evaluate(F)
    print(E.round(3).to_string(index=False))
    E.to_csv(os.path.join(HERE, "results", "revision", "factorial_predictors.csv"), index=False)
