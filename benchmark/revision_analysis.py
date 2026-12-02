"""Analyses added in response to the internal review (Dec. 2026).

Reads the main sweep (raw.csv, contact_hist.csv) and writes
results/revision_numbers.json plus CSV tables used in the paper:

  B2  which statistic predicts the gain best (R^2, leave-one-model-out error)
  B1  gains of the models compared at matched measured speed
  B3  ideal-diversity reference and diversity efficiency per model
  B4  D2D predictor: peer-served error, naive baselines, out-of-sample g,
      error per model

Usage:  python3 revision_analysis.py [results_folder]
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import analysis as an

HERE = os.path.dirname(os.path.abspath(__file__))


def r2_and_lomo(df, xcol, ycol="gain", log=False):
    x = np.log(df[xcol].to_numpy()) if log else df[xcol].to_numpy()
    y = df[ycol].to_numpy()
    A = np.c_[np.ones_like(x), x]
    b = np.linalg.lstsq(A, y, rcond=None)[0]
    r2 = 1 - np.var(y - A @ b) / np.var(y)
    err = []
    for m in df.model.unique():
        tr, te = df.model != m, df.model == m
        bb = np.linalg.lstsq(A[tr], y[tr], rcond=None)[0]
        err += list(y[te] - A[te] @ bb)
    return r2, float(np.sqrt(np.mean(np.square(err))))


def predictor_comparison(M):
    mv = M[M.model != "static"].copy()
    rows = []
    for col, lab, log in [("mean_reach", "Reach", False),
                          ("mean_speed", "Measured mean speed", False),
                          ("p_stay_first", "P(stay >= Ds)", False),
                          ("handovers_per_hour", "Handover rate", False),
                          ("mean_sojourn_all", "Sojourn time (log)", True)]:
        r2, lomo = r2_and_lomo(mv, col, log=log)
        rows.append({"predictor": lab, "R2": round(r2, 3), "lomo_rmse_points": round(lomo, 2)})
    return pd.DataFrame(rows)


def matched_speed(M, targets=(1.0, 5.0, 10.0, 20.0)):
    """Gain of each model interpolated (in log speed) at a measured mean speed."""
    out = []
    for m, d in M[M.model != "static"].groupby("model"):
        d = d.sort_values("mean_speed")
        for t in targets:
            if d.mean_speed.min() <= t <= d.mean_speed.max():
                g = np.interp(np.log(t), np.log(d.mean_speed), d.gain)
                out.append({"model": m, "measured_speed": t, "gain": round(float(g), 2)})
    return pd.DataFrame(out)


def diversity_reference(M, p, C):
    """Relative gain of an ideal placement that offers a user the top reach*C
    distinct files, against the top C (single user, a yardstick, not a bound)."""
    cs = np.r_[0, np.cumsum(p)]
    mass = lambda n: np.interp(n, np.arange(cs.size), cs)
    d = M[M.model != "static"].copy()
    d["ideal_gain"] = 100 * (mass(d.mean_reach * C) / mass(C) - 1)
    d["efficiency"] = d.gain / d.ideal_gain
    return d


def d2d_checks(raw, h, own_pred):
    P = an.d2d_prediction(raw, h)                     # per run and Dd: g, pred, sim
    P = P.merge(raw[["model", "speed", "seed", "d2d_own"]], on=["model", "speed", "seed"])
    P["peer_sim"] = P.sim - P.d2d_own
    P["peer_pred"] = P.pred - own_pred
    Q = P.groupby(["model", "speed", "Dd"]).mean(numeric_only=True).reset_index()
    rel = (Q.peer_pred - Q.peer_sim).abs() / Q.peer_sim
    res = {"configurations": int(len(Q)),
           "total_abs_err_mean": float((Q.pred - Q.sim).abs().mean()),
           "total_abs_err_max": float((Q.pred - Q.sim).abs().max()),
           "peer_rel_err_median": float(rel.median()),
           "peer_rel_err_mean": float(rel.mean()),
           "peer_rel_err_p90": float(rel.quantile(0.9)),
           "peer_rel_err_mean_where_peer_ge_0.01": float(rel[Q.peer_sim >= 0.01].mean()),
           "own_cache_share": float(own_pred)}
    # per model
    Q["abs_err"] = (Q.pred - Q.sim).abs()
    res["max_abs_err_by_model"] = Q.groupby("model").abs_err.max().round(4).to_dict()
    i = Q.abs_err.idxmax()
    res["max_abs_err_config"] = {k: (float(v) if not isinstance(v, str) else v)
                                 for k, v in Q.loc[i, ["model", "speed", "Dd"]].items()}
    # out of sample: g taken from the next seed of the same model and speed
    seeds = sorted(P.seed.unique())
    nxt = {s: seeds[(i + 1) % len(seeds)] for i, s in enumerate(seeds)}
    G = P[["model", "speed", "seed", "Dd", "g"]].copy()
    G["seed"] = G.seed.map({v: k for k, v in nxt.items()})
    O = P.drop(columns="g").merge(G, on=["model", "speed", "seed", "Dd"])
    p = an.zipf(an.N, an.GAMMA)
    q = an.inclusion_prob(p, an.C_USER, reps=40000)
    O["pred_oos"] = [an.predict_offload(g, p, q, an.U) for g in O.g]
    # compared run by run (averaging over seeds would only permute the same g values)
    res["per_run_abs_err_mean_insample"] = float((O.pred - O.sim).abs().mean())
    res["per_run_abs_err_mean_oos"] = float((O.pred_oos - O.sim).abs().mean())
    ok = O.peer_sim >= 0.01
    res["per_run_peer_rel_err_median_insample"] = float(((O.pred - O.sim).abs() / O.peer_sim)[ok].median())
    res["per_run_peer_rel_err_median_oos"] = float(((O.pred_oos - O.sim).abs() / O.peer_sim)[ok].median())
    # naive baselines on the same configurations
    st = Q[Q.model == "static"].groupby("Dd").sim.mean()   # static does not depend on speed
    base_static = Q.Dd.map(st)
    res["baseline_own_only_abs_err_mean"] = float((own_pred - Q.sim).abs().mean())
    res["baseline_static_abs_err_mean"] = float((base_static - Q.sim).abs().mean())
    # regression on log speed and Dd, trained leaving the model out
    err = []
    Xf = lambda d: np.c_[np.ones(len(d)), np.log(d.speed), np.log(d.Dd), np.log(d.speed) * np.log(d.Dd)]
    for m in Q.model.unique():
        if m == "static":
            continue
        tr, te = Q[(Q.model != m) & (Q.model != "static")], Q[Q.model == m]
        b = np.linalg.lstsq(Xf(tr), tr.sim, rcond=None)[0]
        err += list(te.sim - Xf(te) @ b)
    res["baseline_regression_lomo_abs_err_mean"] = float(np.mean(np.abs(err)))
    Q.to_csv(os.path.join(an.RES, "d2d_prediction_configs.csv"), index=False)
    return res


def main(folder):
    an.set_results(folder)
    raw, h = an.load_all()
    M = raw.groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
    M["gain"] = 100 * (M.eff_ma / M.eff_mpc - 1)
    p = an.zipf(an.N, an.GAMMA)
    params = dict(pd.read_csv(os.path.join(folder, "params.csv")).astype(str).values)
    C = int(float(params["C"]))
    out = {}
    pc = predictor_comparison(M)
    pc.to_csv(os.path.join(folder, "predictor_comparison.csv"), index=False)
    out["predictors"] = pc.to_dict("records")
    ms = matched_speed(M)
    ms.to_csv(os.path.join(folder, "matched_speed.csv"), index=False)
    out["matched_speed"] = {f"{t:g}": [float(ms[ms.measured_speed == t].gain.min()),
                                       float(ms[ms.measured_speed == t].gain.max()),
                                       sorted(ms[ms.measured_speed == t].model)]
                            for t in sorted(ms.measured_speed.unique())}
    dv = diversity_reference(M, p, C)
    dv[["model", "speed", "mean_reach", "gain", "ideal_gain", "efficiency"]].round(3).to_csv(
        os.path.join(folder, "diversity_efficiency.csv"), index=False)
    hi = dv[dv.speed >= 5]
    out["diversity_efficiency_v>=5"] = hi.groupby("model").efficiency.mean().round(3).to_dict()
    q = an.inclusion_prob(p, an.C_USER, reps=40000)
    out["d2d"] = d2d_checks(raw, h, float((p * q).sum()))
    with open(os.path.join(folder, "revision_numbers.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results"))
