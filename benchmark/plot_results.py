"""Render the Section VI figures from the MATLAB benchmark output.

Inputs : raw.csv            (one row per model, speed and seed)
         d2d_prediction.csv (written by analysis.py)
Outputs: ../paper/figures/fig_sbs_hit.pdf, fig_d2d.pdf, fig_predict.pdf

Usage:  python plot_results.py                 # paper figures from results/
        python plot_results.py results/my_run  # figures in results/my_run/figures,
                                               # axes scaled to the data

Points are means over seeds; error bars are 95% confidence intervals
(Student t over seeds). The equivalent MATLAB plotting code is plot_results.m.
Palette: validated categorical slots 1-6; the static model is the gray reference.
"""
import glob
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
OUT = next((d for d in (os.path.join(HERE, "..", "paper", "figures"),
                       os.path.join(HERE, "..", "figures")) if os.path.isdir(d)),
           os.path.join(RES, "figures"))
AUTO = False          # True for results other than the paper's: axes follow the data
PRESENT = None        # models found in the results (set in __main__)


def present(*lists):
    """Style lists restricted to the models found in the results."""
    return [t for t in zip(*lists) if t[0] in PRESENT]


def save(fig, name):
    if AUTO:
        for ax in fig.axes:
            ax.relim()
            ax.autoscale(enable=True)
            ax.autoscale_view()
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)
MODELS = ["static", "randwalk", "rwp", "gaussmarkov", "markovcell", "manhattan", "levy"]
NAMES = ["Static", "Random walk", "RWP", "Gauss-Markov", "Markov cell", "Manhattan", "Lévy walk"]
COLORS = ["#8a8a85", "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]
MARKERS = ["", "o", "s", "^", "D", "v", "P"]
SPEEDS = [0.5, 1, 2, 5, 10, 20]
T95 = {3: 4.303, 5: 2.776, 10: 2.262}

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": "#6b6b66", "axes.linewidth": 0.6, "grid.color": "#e2e1dc",
    "grid.linewidth": 0.5, "pdf.fonttype": 42,
})


def stats(raw, key):
    g = raw.groupby(["model", "speed"])[key]
    n = raw.groupby(["model", "speed"]).size().iloc[0]
    return g.mean(), g.std(ddof=1) * T95.get(n, 2.0) / np.sqrt(n)


def clean(ax):
    ax.grid(True, which="major")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def speed_axis(ax):
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator(SPEEDS))
    ax.xaxis.set_major_formatter(FixedFormatter([("%g" % v) for v in SPEEDS]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlim(0.4, 25)
    ax.set_xlabel("Travel speed $v$ (m/s)")
    clean(ax)


def draw_models(ax, raw, key):
    mean, ci = stats(raw, key)
    handles = []
    for m, n, c, mk in zip(MODELS, NAMES, COLORS, MARKERS):
        if m not in PRESENT:
            continue
        y = np.array([mean[(m, v)] for v in SPEEDS])
        e = np.array([ci[(m, v)] for v in SPEEDS])
        if m == "static":
            h, = ax.plot(SPEEDS, y, color=c, lw=1.2, ls="--", label=n)
        else:
            h = ax.errorbar(SPEEDS, y, yerr=e, color=c, lw=1.4, marker=mk, ms=4.2,
                            markeredgecolor="white", markeredgewidth=0.6,
                            elinewidth=0.8, capsize=1.6, label=n)
        handles.append(h)
    return handles


def legend(fig, handles):
    names = [n for m, n in present(MODELS, NAMES)]
    fig.legend(handles, names, loc="outside lower center", ncol=len(names), frameon=False,
               handlelength=2.2, columnspacing=1.2)


def fig_sbs(raw):
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.25), constrained_layout=True)
    axs = axs.ravel()
    mpc = raw.eff_mpc.mean()
    g = raw.groupby(["model", "speed"]).eff_mpc.mean()
    mpc_flat = g.max() - g.min() < 0.01   # MPC reference line only when MPC does not vary
    panels = [("eff_ma", "(a) Mobility-aware, effective hit ratio", (0.405, 0.55)),
              ("snap_ma", "(b) Mobility-aware, snapshot hit ratio", (0.305, 0.435)),
              ("eff_lru", "(c) LRU, effective hit ratio", (0.24, 0.47))]
    for ax, (key, title, yl) in zip(axs[:3], panels):
        handles = draw_models(ax, raw, key)
        if key != "eff_lru" and mpc_flat:
            ax.axhline(mpc, color="#2b2b28", lw=0.8, ls=":")
            below = key == "eff_ma"          # place the label where no curve runs
            ax.text(21, mpc - 0.005 if below else mpc + 0.003, "Most popular", fontsize=6.5,
                    color="#2b2b28", ha="right", va="top" if below else "bottom")
        ax.set_title(title, loc="left"); ax.set_ylim(*yl)
        ax.set_ylabel("Hit ratio")
        speed_axis(ax)
    legend(fig, handles)
    save(fig, "fig_sbs_hit.pdf")


def fig_d2d(raw):
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.25), constrained_layout=True)
    axs = axs.ravel()
    dds = sorted(int(c.split("Dd")[1]) for c in raw.columns if c.startswith("d2d_Dd"))
    show = [dds[0], dds[(len(dds) - 1) // 2], dds[-1]]            # shortest, middle, longest
    for ax, dd, lab, yl in zip(axs[:3], show, "abc",
                               [(0.14, 0.50), (0.11, 0.28), (0.07, 0.19)]):
        fz = os.path.join(RES, "revision", "frozen", "raw.csv")
        if os.path.exists(fz):              # frozen baselines: each model's positions, held still
            fr = pd.read_csv(fz).groupby("model")["d2d_Dd%d" % dd].mean()
            ax.axhspan(fr.min(), fr.max(), color="#8a8a85", alpha=0.18, lw=0)
            if lab == "a":
                ax.text(0.97, (fr.max() - yl[0]) / (yl[1] - yl[0]) + 0.015, "frozen users",
                        transform=ax.transAxes, ha="right", va="bottom", fontsize=6.3, color="#6b6b66")
        handles = draw_models(ax, raw, "d2d_Dd%d" % dd)
        ax.set_title("(%s) Transfer time $D_d$ = %d s" % (lab, dd), loc="left")
        ax.set_ylabel("D2D offloading ratio"); ax.set_ylim(*yl)
        speed_axis(ax)
    legend(fig, handles)
    save(fig, "fig_d2d.pdf")


def ideal_gain(reach, gamma=0.8, N=1000, C=50):
    """Relative gain of a placement that offers a user the top reach*C distinct
    files instead of the top C (single-user ideal diversity; a yardstick)."""
    w = np.arange(1, N + 1, dtype=float) ** (-gamma)
    cs = np.r_[0, np.cumsum(w / w.sum())]
    mass = lambda n: np.interp(n, np.arange(cs.size), cs)
    return 100 * (mass(np.maximum(np.asarray(reach, float), 1) * C) / mass(C) - 1)


def config_points():
    """Gain and ideal-diversity reference for the factorial and one-factor runs."""
    rows = []
    base = os.path.join(RES, "revision")
    for d in sorted(glob.glob(os.path.join(base, "factorial_*")) + glob.glob(os.path.join(base, "sens_*"))):
        f = os.path.join(d, "raw.csv")
        pf = os.path.join(d, "params.csv")
        if not (os.path.exists(f) and os.path.exists(pf)):
            continue
        prm = dict(pd.read_csv(pf).astype(str).values)
        r = pd.read_csv(f)
        m = r.groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
        m = m[m.model != "static"]
        m["gain"] = 100 * (m.eff_ma / m.eff_mpc - 1)
        m["ideal"] = ideal_gain(m.mean_reach, float(prm["gamma"]), int(float(prm["N"])),
                                int(float(prm["C"])))
        m["group"] = "factorial" if "factorial" in d else "one-factor"
        rows.append(m)
    return pd.concat(rows) if rows else None


def fig_predict(raw, P):
    """What predicts the outcome: SBS gain against reach and against the
    ideal-diversity reference, and peer-served D2D offloading against Eq. (5)."""
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.35), constrained_layout=True)
    m = raw.groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
    m["gain"] = 100 * (m.eff_ma / m.eff_mpc - 1)
    # (a) gain against the measured reach, with the ideal-diversity reference
    ax = axs[0]
    for mod, c, mk in present(MODELS, COLORS, MARKERS):
        d = m[m.model == mod]
        ax.plot(d.mean_reach, d.gain, ls="none", marker=mk if mk else "o", ms=4.5,
                color=c, markeredgecolor="white", markeredgewidth=0.6)
    # the probabilistic placement uses only the mean reach, not W: hollow gray markers
    mp = m[m.model != "static"]
    ax.plot(mp.mean_reach, 100 * (mp.eff_prob / mp.eff_mpc - 1), ls="none", marker="o", ms=3.2,
            markerfacecolor="none", markeredgecolor="#8a8a85", markeredgewidth=0.7, zorder=1)
    mv = m[(m.model != "static") & (m.model != "rwp")]
    k = (mv.gain * (mv.mean_reach - 1)).sum() / ((mv.mean_reach - 1) ** 2).sum()
    xs = np.linspace(1, 3.9, 50)
    ax.plot(xs, k * (xs - 1), color="#2b2b28", lw=0.8, ls=":")
    ax.plot(xs, ideal_gain(xs), color="#2b2b28", lw=0.8, ls="--")
    tf = os.path.join(RES, "revision", "trace", "raw.csv")
    if os.path.exists(tf):
        tr = pd.read_csv(tf).mean(numeric_only=True)
        ax.plot(tr.mean_reach, 100 * (tr.eff_ma / tr.eff_mpc - 1), ls="none", marker="*", ms=9,
                color="#2b2b28", markeredgecolor="white", markeredgewidth=0.5)
        ax.annotate("GeoLife", (tr.mean_reach, 100 * (tr.eff_ma / tr.eff_mpc - 1)),
                    xytext=(6, -3), textcoords="offset points", fontsize=6.5, color="#2b2b28")
    # dotted: fitted line; dashed: ideal-diversity reference (explained in the caption)
    if not AUTO:
        ax.set_xlim(0.95, 3.9); ax.set_ylim(-1, 32)
    ax.set_xlabel("Reach (SBSs usable before deadline)")
    ax.set_ylabel("Gain over MPC (%)")
    ax.set_title("(a) MA gain against reach", loc="left")
    clean(ax)
    # (b) gain against the ideal-diversity reference, across configurations
    ax = axs[1]
    mm = m[m.model != "static"].copy()
    mm["ideal"] = ideal_gain(mm.mean_reach)
    ax.plot(mm.ideal, mm.gain, ls="none", marker="o", ms=4, color="#b9b9b4",
            markeredgecolor="white", markeredgewidth=0.5, label="Main sweep (all models)")
    cp = config_points()
    if cp is not None:
        for g, c, mk in [("factorial", "#2b2b28", "D"), ("one-factor", "#8a8a85", "^")]:
            d = cp[cp.group == g]
            if len(d):
                ax.plot(d.ideal, d.gain, ls="none", marker=mk, ms=3.8, color=c,
                        markeredgecolor="white", markeredgewidth=0.5,
                        label="Factorial (cell, $T_d$, $D_s$)" if g == "factorial" else "One factor at a time")
        allpts = pd.concat([mm[["ideal", "gain"]], cp[["ideal", "gain"]]])
    else:
        allpts = mm[["ideal", "gain"]]
    hi = max(5, allpts.ideal.max() * 1.05)
    for eta in (0.25, 0.5):
        ax.plot([0, hi], [0, eta * hi], color="#8a8a85", lw=0.6, ls=":")
        ax.text(hi, eta * hi, "%g " % eta, fontsize=6.3, color="#6b6b66", va="bottom", ha="right")
    ax.set_xlabel("Ideal-diversity reference (%)")
    ax.set_ylabel("Gain over MPC (%)")
    ax.set_title("(b) Gain against ideal diversity", loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=6.3, handletextpad=0.2, borderaxespad=0.2)
    clean(ax)
    # (c) peer-served D2D offloading: prediction against simulation, log-log
    ax = axs[2]
    sys.path.insert(0, HERE)
    from analysis import zipf, inclusion_prob
    p = zipf(); q = inclusion_prob(p, reps=40000)
    own = float((p * q).sum())
    M = P.merge(raw[["model", "speed", "seed", "d2d_own"]], on=["model", "speed", "seed"]) \
        if "d2d_own" in raw.columns else P.assign(d2d_own=own)
    M = M.groupby(["model", "speed", "Dd"]).mean(numeric_only=True).reset_index()
    M["peer_sim"] = M.sim - M.d2d_own
    M["peer_pred"] = M.pred - own
    for mod, c, mk in present(MODELS, COLORS, MARKERS):
        d = M[(M.model == mod) & (M.peer_sim > 0) & (M.peer_pred > 0)]
        ax.plot(d.peer_pred, d.peer_sim, ls="none", marker=mk if mk else "o", ms=3.8, color=c,
                markeredgecolor="white", markeredgewidth=0.5)
    lo, hi = 1e-3, 0.6
    ax.plot([lo, hi], [lo, hi], color="#2b2b28", lw=0.8)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xlabel("Predicted, Eq. (5)")
    ax.set_ylabel("Simulated")
    ax.set_title("(c) D2D peer-served share", loc="left")
    clean(ax)
    hs = [plt.Line2D([], [], color=c, ls="none", marker=mk if mk else "o", ms=4.5,
                     markeredgecolor="white", markeredgewidth=0.6) for _, c, mk in present(MODELS, COLORS, MARKERS)]
    legend(fig, hs)
    save(fig, "fig_predict.pdf")
    return k


def fig_static(path=None):
    """Static-user share swept from 0 to 1 (Section VI-F): effective hit ratio of
    each policy at 10 and 20 m/s, mean of 5 seeds with 95% intervals."""
    try:
        from scipy.io import loadmat
    except ImportError:
        return
    path = path or os.path.join(RES, "revision")
    files = glob.glob(os.path.join(path, "static_v*_f*.mat"))
    if not files:
        return
    r = np.vstack([loadmat(f)["rows"] for f in files])
    cols = [(3, "MPC", "#2b2b28", "o", "--"), (4, "MA, trained on the mix", "#2a78d6", "s", "-"),
            (10, "MA, trained on movers", "#eb6834", "v", "-"), (8, "Blend", "#1baf7a", "D", "-"),
            (9, "Prob", "#8a5cc2", "^", "-")]
    speeds = sorted(set(r[:, 1]))
    fig, axs = plt.subplots(1, len(speeds), figsize=(3.5, 2.3), constrained_layout=True, sharey=True)
    axs = np.atleast_1d(axs)
    for ax, v in zip(axs, speeds):
        for c, name, col, mk, ls in cols:
            fr, mu, hw = [], [], []
            for share in sorted(set(r[r[:, 1] == v, 0])):
                d = r[(r[:, 1] == v) & (r[:, 0] == share), c]
                fr.append(100 * share); mu.append(d.mean())
                hw.append(1.96 * d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0)
            ax.errorbar(fr, mu, yerr=hw, color=col, marker=mk, ms=3.0, lw=1.0, ls=ls,
                        capsize=1.5, label=name, markeredgecolor="white", markeredgewidth=0.5,
                        zorder=6 if c == 4 else 3)
        ax.set_xlabel("Static users (%)")
        ax.set_title("(%s) $v=%g$ m/s" % ("abc"[list(speeds).index(v)], v), loc="left")
        clean(ax)
    axs[0].set_ylabel("Effective hit ratio")
    hs, ls_ = axs[0].get_legend_handles_labels()
    fig.legend(hs, ls_, loc="outside lower center", ncol=3, frameon=False, fontsize=6.3,
               handletextpad=0.3, columnspacing=0.8, handlelength=1.6)
    save(fig, "fig_static.pdf")


def fig_trace():
    """GeoLife windows: reach against mean speed, with the synthetic models."""
    p = os.path.join(RES, "revision", "trace", "window_speed_reach.csv")
    if not os.path.exists(p):
        return
    d = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(3.5, 2.2), constrained_layout=True)
    x = np.maximum(d.mean_speed, 0.05)
    ax.plot(x, d.reach, ls="none", marker="o", ms=2.2, color="#b9b9b4", alpha=0.45,
            markeredgewidth=0, label="GeoLife window")
    edges = np.array([0.05, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 50])
    mid, mu = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (x >= lo) & (x < hi)
        if m.sum() >= 15:
            mid.append(np.sqrt(lo * hi)); mu.append(d.reach[m].mean())
    ax.plot(mid, mu, color="#2b2b28", marker="*", ms=6, lw=1.2, label="GeoLife folded, binned")
    cf = os.path.join(RES, "revision", "city_trace_windows.csv")
    if os.path.exists(cf):
        c = pd.read_csv(cf).groupby("idx")[["speed", "n", "K"]].sum()
        c["speed"] = c.speed / pd.read_csv(cf).groupby("idx").size()
        cx = np.maximum(c.speed, 0.05); cr = c.K / c.n
        mid2, mu2 = [], []
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (cx >= lo) & (cx < hi)
            if m.sum() >= 15:
                mid2.append(np.sqrt(lo * hi)); mu2.append(cr[m].mean())
        ax.plot(mid2, mu2, color="#2b2b28", marker="D", ms=3.2, lw=1.0, ls="--", label="GeoLife city grid, binned")
    raw = pd.read_csv(os.path.join(RES, "raw.csv"))
    for mod, c, mk, lab in [("randwalk", "#2a78d6", "o", "Random walk"), ("manhattan", "#e87ba4", "v", "Manhattan")]:
        m = raw[raw.model == mod].groupby("speed").mean(numeric_only=True)
        ax.plot(m.mean_speed, m.mean_reach, color=c, marker=mk, ms=3.5, lw=1.1, label=lab)
    ax.set_xscale("log")
    ax.set_xlim(0.05, 50); ax.set_ylim(0.8, 4.2)
    ax.set_xlabel("Measured mean speed (m/s)")
    ax.set_ylabel("Reach (SBSs before deadline)")
    ax.legend(loc="upper left", frameon=False, fontsize=6.5, handletextpad=0.3)
    clean(ax)
    save(fig, "fig_trace.pdf")


def fig_road():
    """Vehicles on a road with RSUs every 200 or 500 m: (a) gain of the
    mobility-aware placement over MPC against speed; (b) the same gains against
    reach, with the grid models of the main sweep."""
    runs = []
    for sp, c, mk in [(200, "#2a78d6", "o"), (500, "#eb6834", "s")]:
        f = os.path.join(RES, "revision", "road%d" % sp, "raw.csv")
        if os.path.exists(f):
            r = pd.read_csv(f)
            m = r.groupby("speed").mean(numeric_only=True).reset_index()
            g = r.assign(g=100 * (r.eff_ma / r.eff_mpc - 1)).groupby("speed").g
            m["gain"] = g.mean().values
            m["hw"] = (1.96 * g.std() / np.sqrt(g.count())).values
            runs.append((sp, c, mk, m))
    if not runs:
        return
    fig, axs = plt.subplots(1, 2, figsize=(3.5, 2.35), constrained_layout=True)
    ax = axs[0]
    for sp, c, mk, m in runs:
        ax.errorbar(m.speed, m.gain, yerr=m.hw, color=c, marker=mk, ms=3, lw=1.1,
                    capsize=1.5, label="RSU every %d m" % sp)
    ax.axhline(0, color="#8a8a85", lw=0.6)
    ax.set_xlabel("Vehicle speed (m/s)")
    ax.set_ylabel("Gain over MPC (%)")
    ax.set_title("(a) Gain against speed", loc="left")
    clean(ax)
    ax = axs[1]
    raw = pd.read_csv(os.path.join(RES, "raw.csv"))
    mm = raw[raw.model != "static"].groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
    ax.plot(mm.mean_reach, 100 * (mm.eff_ma / mm.eff_mpc - 1), ls="none", marker="o", ms=2.5,
            color="#b9b9b4", label="Grid models")
    for sp, c, mk, m in runs:
        k = m[m.speed > 0]
        ax.plot(k.mean_reach, k.gain, ls="none", marker=mk, ms=3.5, color=c,
                markeredgecolor="white", markeredgewidth=0.4)
    xs = np.linspace(1, max(3.5, max(m.mean_reach.max() for *_, m in runs)), 20)
    mv = mm[(mm.model != "rwp")]
    kk = ((100 * (mv.eff_ma / mv.eff_mpc - 1)) * (mv.mean_reach - 1)).sum() / ((mv.mean_reach - 1) ** 2).sum()
    ax.plot(xs, kk * (xs - 1), color="#2b2b28", lw=0.8, ls=":")
    ax.set_xlabel("Reach")
    ax.set_title("(b) Gain against reach", loc="left")
    clean(ax)
    h1, l1 = axs[0].get_legend_handles_labels(); h2, l2 = axs[1].get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="outside lower center", ncol=3, frameon=False, fontsize=6.3,
               handletextpad=0.3, columnspacing=0.8)
    save(fig, "fig_road.pdf")


if __name__ == "__main__":
    if len(sys.argv) > 1 and os.path.abspath(sys.argv[1]) != os.path.abspath(RES):
        RES = sys.argv[1]
        OUT = os.path.join(RES, "figures")
        SPEEDS = sorted(pd.read_csv(os.path.join(RES, "raw.csv")).speed.unique())
        os.makedirs(OUT, exist_ok=True)
        AUTO = True
    raw = pd.read_csv(os.path.join(RES, "raw.csv"))
    PRESENT = set(raw.model)
    P = pd.read_csv(os.path.join(RES, "d2d_prediction.csv"))
    fig_sbs(raw)
    fig_d2d(raw)
    k = fig_predict(raw, P)
    print("gain per extra reachable SBS (%%, excluding RWP): %.2f" % k)
    fig_static()
    fig_trace()
    fig_road()
