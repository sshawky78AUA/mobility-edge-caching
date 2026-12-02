"""Summarize the one-factor sensitivity runs (results/revision/sens_*)."""
import glob, os
import numpy as np, pandas as pd
rows = []
for d in sorted(glob.glob("results/revision/sens_*")):
    f = os.path.join(d, "raw.csv")
    if not os.path.exists(f):
        continue
    r = pd.read_csv(f)
    r = r[r.speed.isin([5, 20])]
    m = r.groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
    m["gain"] = 100 * (m.eff_ma / m.eff_mpc.where(m.eff_mpc > 0) - 1)
    mv = m[(m.model != "static")].dropna(subset=["gain"])
    k = (mv.gain * (mv.mean_reach - 1)).sum() / ((mv.mean_reach - 1) ** 2).sum()
    r2 = np.corrcoef(mv.mean_reach, mv.gain)[0, 1] ** 2
    g20 = mv[mv.speed == 20].set_index("model").gain
    g5 = mv[mv.speed == 5].set_index("model").gain
    st = m[m.model == "static"].eff_mpc.mean()
    mpc20 = m[(m.speed == 20) & (m.model != "static")].eff_mpc
    lru = m[m.speed == 20].set_index("model")
    rows.append(dict(cfg=os.path.basename(d)[5:], n=len(r), gain5_min=g5.min(), gain5_max=g5.max(), gain20_min=g20.min(), gain20_max=g20.max(),
                     mpc_static=st, mpc20_min=mpc20.min(), reach20_min=mv[mv.speed == 20].mean_reach.min(),
                     best=g20.idxmax(), worst=g20.idxmin(), slope=k, r2=r2,
                     snap_below_mpc=(lru.snap_ma < lru.snap_mpc - 1e-3).drop("static").all(),
                     lru_gain=(lru.eff_lru.drop("static") > lru.eff_lru["static"]).all(),
                     lrus_loss=(lru.eff_lru_serving.drop("static") < lru.eff_lru_serving["static"]).all()))
S = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(S.round(2).to_string())
S.to_csv("results/revision/sensitivity_summary.csv", index=False)
