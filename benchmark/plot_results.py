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
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.4), constrained_layout=True)
    axs = axs.ravel()
    mpc = raw.eff_mpc.mean()
    g = raw.groupby(["model", "speed"]).eff_mpc.mean()
    mpc_flat = g.max() - g.min() < 0.01   # MPC reference line only when MPC does not vary
    panels = [("eff_ma", "(a) Mobility-aware, effective hit ratio", (0.405, 0.535)),
              ("snap_ma", "(b) Mobility-aware, snapshot hit ratio", (0.315, 0.435)),
              ("eff_lru", "(c) LRU, effective hit ratio", (0.04, 0.26))]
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
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.4), constrained_layout=True)
    axs = axs.ravel()
    dds = sorted(int(c.split("Dd")[1]) for c in raw.columns if c.startswith("d2d_Dd"))
    show = [dds[0], dds[(len(dds) - 1) // 2], dds[-1]]            # shortest, middle, longest
    for ax, dd, lab, yl in zip(axs[:3], show, "abc",
                               [(0.14, 0.50), (0.11, 0.27), (0.07, 0.19)]):
        handles = draw_models(ax, raw, "d2d_Dd%d" % dd)
        ax.set_title("(%s) Transfer time $D_d$ = %d s" % (lab, dd), loc="left")
        ax.set_ylabel("D2D offloading ratio"); ax.set_ylim(*yl)
        speed_axis(ax)
    legend(fig, handles)
    save(fig, "fig_d2d.pdf")


def fig_predict(raw, P):
    """The two former (d) panels: SBS gain against reach, D2D offloading against g(Dd)."""
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.5), constrained_layout=True)
    # (d) gain against the measured reach
    ax = axs[0]
    m = raw.groupby(["model", "speed"]).mean(numeric_only=True).reset_index()
    m["gain"] = 100 * (m.eff_ma / m.eff_mpc - 1)
    for mod, c, mk in present(MODELS, COLORS, MARKERS):
        d = m[m.model == mod]
        ax.plot(d.mean_reach, d.gain, ls="none", marker=mk if mk else "o", ms=4.5,
                color=c, markeredgecolor="white", markeredgewidth=0.6)
    mv = m[(m.model != "static") & (m.model != "rwp")]
    k = (mv.gain * (mv.mean_reach - 1)).sum() / ((mv.mean_reach - 1) ** 2).sum()
    xs = np.linspace(1, 3.4, 50)
    ax.plot(xs, k * (xs - 1), color="#2b2b28", lw=0.8, ls=":")
    if AUTO:   # axes follow the data, so place the label in axes coordinates
        ax.text(0.03, 0.93, "Dotted: %.1f%% per extra SBS" % k, fontsize=6.5,
                color="#2b2b28", transform=ax.transAxes)
    else:
        ax.text(1.05, 23.5, "Dotted: %.1f%% per extra SBS" % k, fontsize=6.5, color="#2b2b28")
    ax.set_xlim(0.95, 3.4); ax.set_ylim(-1, 27)
    ax.set_xlabel("Reach (SBSs usable before deadline)")
    ax.set_ylabel("Gain (%)")
    ax.set_title("(a) MA gain against reach", loc="left")
    clean(ax)
    # (b) LRU effective hit ratio against the probability of finishing in the first cell
    ax = axs[1]
    for mod, c, mk in present(MODELS, COLORS, MARKERS):
        d = m[m.model == mod]
        ax.plot(d.p_stay_first, d.eff_lru, ls="none", marker=mk if mk else "o", ms=4.5,
                color=c, markeredgecolor="white", markeredgewidth=0.6)
    xs = np.linspace(0, 1, 20)
    ax.plot(xs, raw.snap_lru.mean() * xs, color="#2b2b28", lw=1.0)
    ax.set_xlim(0.2, 1.02); ax.set_ylim(0.04, 0.26)
    ax.set_xlabel(r"P(stay $\geq D_s$ in the first cell)")
    ax.set_ylabel("LRU effective hit ratio")
    ax.set_title("(b) LRU against P(stay $\\geq D_s$)", loc="left")
    clean(ax)
    ax = axs[2]
    M = P.groupby(["model", "speed", "Dd"])[["g", "sim", "pred"]].mean().reset_index()
    for mod, c, mk in present(MODELS, COLORS, MARKERS):
        d = M[M.model == mod]
        ax.plot(d.g, d.sim, ls="none", marker=mk if mk else "o", ms=3.8, color=c,
                markeredgecolor="white", markeredgewidth=0.5)
    gs = np.logspace(-3.3, -0.7, 80)
    import sys
    sys.path.insert(0, HERE)
    from analysis import zipf, inclusion_prob, predict_offload
    p = zipf(); q = inclusion_prob(p, reps=40000)
    ax.plot(gs, [predict_offload(g, p, q) for g in gs], color="#2b2b28", lw=1.0)
    ax.set_xscale("log"); ax.set_xlim(5e-4, 0.2); ax.set_ylim(0.07, 0.52)
    ax.set_xlabel(r"Usable-contact probability $g(D_d)$")
    ax.set_ylabel("D2D offloading ratio")
    ax.set_title("(c) D2D offloading against $g(D_d)$", loc="left")
    clean(ax)
    hs = [plt.Line2D([], [], color=c, ls="none", marker=mk if mk else "o", ms=4.5,
                     markeredgecolor="white", markeredgewidth=0.6) for _, c, mk in present(MODELS, COLORS, MARKERS)]
    legend(fig, hs)
    save(fig, "fig_predict.pdf")
    return k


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
