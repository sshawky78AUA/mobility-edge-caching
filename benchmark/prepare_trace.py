"""Turn the GeoLife GPS trajectories (Zheng et al., Microsoft Research Asia,
release 1.3) into one-hour user segments for the benchmark's 'trace' model.

Every .plt file is read, converted to local metres, resampled to one sample per
second by linear interpolation (gaps longer than MAX_GAP seconds end a piece),
and cut into non-overlapping windows of T = Tsim + Td + 1 seconds that stay
inside an L x L square. The square is centred on the densest 250 m cell of all
fixes, unless a centre is given. The windows come from different users and
days and are replayed together as concurrent users.

Usage:
  python3 prepare_trace.py <Geolife Trajectories 1.3 folder> [L_m] [out.mat]
"""
import glob
import os
import sys

import numpy as np
from scipy.io import savemat

TSIM, TD = 3600, 60
# window length: measured hour + deadline + 1 (TCW adds seconds in front;
# default 0, because gen_mobility warms the caches with other windows)
TCW = int(os.environ.get("TCW", 0))
T = TSIM + TCW + TD + 1
MAX_GAP = 60          # seconds; longer gaps split a trajectory
MAX_SPEED = 50.0      # m/s; faster jumps are GPS errors and split a trajectory
R_EARTH = 6371000.0


def read_plt(path):
    d = np.genfromtxt(path, delimiter=",", skip_header=6, usecols=(0, 1, 4))
    if d.ndim == 1:
        d = d[None, :]
    lat, lon, days = d[:, 0], d[:, 1], d[:, 2]
    t = np.round((days - days[0]) * 86400.0)
    keep = np.r_[True, np.diff(t) > 0]
    return lat[keep], lon[keep], t[keep], days[0]


def to_xy(lat, lon, lat0, lon0):
    x = np.radians(lon - lon0) * R_EARTH * np.cos(np.radians(lat0))
    y = np.radians(lat - lat0) * R_EARTH
    return x, y


def pieces(x, y, t):
    """Split at long gaps and implausible jumps; resample every second."""
    dt = np.diff(t)
    v = np.hypot(np.diff(x), np.diff(y)) / np.maximum(dt, 1)
    cut = np.where((dt > MAX_GAP) | (v > MAX_SPEED))[0]
    start = 0
    for c in list(cut) + [len(t) - 1]:
        seg = slice(start, c + 1)
        tt = t[seg]
        if tt[-1] - tt[0] >= T:
            tq = np.arange(tt[0], tt[-1] + 1)
            yield np.interp(tq, tt, x[seg]), np.interp(tq, tt, y[seg])
        start = c + 1


def fold(v, L):
    """Reflect a coordinate into [0, L] (mirror boundaries): the path stays
    continuous and keeps its speed; only its direction flips at an edge."""
    m = np.mod(v, 2 * L)
    return np.where(m <= L, m, 2 * L - m)


def main_fold(root, L=1000.0, out=None, seed=1):
    """Every one-hour window of every GeoLife trajectory, shifted to a random
    start point and folded into the L x L square. Movement (speeds, pauses,
    turns) is real; positions relative to other users are not."""
    rng = np.random.default_rng(seed)
    files = sorted(glob.glob(os.path.join(root, "**", "Trajectory", "*.plt"), recursive=True))
    print(f"{len(files)} trajectory files")
    lat0, lon0 = 39.98, 116.33
    segX, segY, src = [], [], []
    for f in files:
        try:
            lat, lon, t, d0 = read_plt(f)
        except Exception:
            continue
        if len(t) <= 10:
            continue
        x, y = to_xy(lat, lon, lat0, lon0)
        for px, py in pieces(x, y, t):
            k = 0
            while k + T <= len(px):
                wx, wy = px[k:k + T] - px[k], py[k:k + T] - py[k]
                x0, y0 = rng.uniform(0, L, 2)
                segX.append(fold(wx + x0, L)); segY.append(fold(wy + y0, L)); src.append(f)
                k += T
    segX, segY = np.array(segX), np.array(segY)
    sp = np.hypot(np.diff(segX, axis=1), np.diff(segY, axis=1)).mean(axis=1)
    users = sorted({os.path.normpath(s).split(os.sep)[-3] for s in src})
    info = {"mode": "fold", "n_segments": len(segX), "n_users": len(users), "L": L,
            "speed_quantiles_10_50_90": [float(q) for q in np.quantile(sp, [.1, .5, .9])],
            "share_below_0.2_mps": float(np.mean(sp < 0.2))}
    print(info)
    out = out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "trace",
                              "geolife_segments.mat")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    segU = np.array([int(os.path.normpath(x).split(os.sep)[-3]) for x in src])
    savemat(out, {"segX": segX, "segY": segY, "segU": segU, "L": L}, do_compression=True)
    with open(out.replace(".mat", "_info.txt"), "w") as fh:
        fh.write(repr(info) + "\n")
    return info


def main(root, L=1000.0, out=None, centre=None):
    files = sorted(glob.glob(os.path.join(root, "**", "Trajectory", "*.plt"), recursive=True))
    print(f"{len(files)} trajectory files")
    raw = []
    for f in files:
        try:
            lat, lon, t, d0 = read_plt(f)
        except Exception:
            continue
        if len(t) > 10:
            raw.append((lat, lon, t, f))
    lat0 = np.median(np.concatenate([r[0] for r in raw]))
    lon0 = np.median(np.concatenate([r[1] for r in raw]))
    allx, ally = [], []
    xy = []
    for lat, lon, t, f in raw:
        x, y = to_xy(lat, lon, lat0, lon0)
        xy.append((x, y, t, f))
        allx.append(x[::10]); ally.append(y[::10])
    allx, ally = np.concatenate(allx), np.concatenate(ally)
    if centre is None:
        H, xe, ye = np.histogram2d(allx, ally, bins=[np.arange(-30000, 30001, 250)] * 2)
        i, j = np.unravel_index(np.argmax(H), H.shape)
        centre = ((xe[i] + xe[i + 1]) / 2, (ye[j] + ye[j + 1]) / 2)
    cx, cy = centre
    segX, segY, src = [], [], []
    for x, y, t, f in xy:
        for px, py in pieces(x, y, t):
            px, py = px - cx + L / 2, py - cy + L / 2
            inside = (px >= 0) & (px <= L) & (py >= 0) & (py <= L)
            # non-overlapping windows of length T that stay inside the square
            k = 0
            while k + T <= len(px):
                if inside[k:k + T].all():
                    segX.append(px[k:k + T]); segY.append(py[k:k + T]); src.append(f)
                    k += T
                else:
                    k += max(1, int(np.argmin(inside[k:k + T])) + 1)
    segX, segY = np.array(segX), np.array(segY)
    sp = np.hypot(np.diff(segX, axis=1), np.diff(segY, axis=1)).mean(axis=1) if len(segX) else []
    users = sorted({os.path.normpath(s).split(os.sep)[-3] for s in src})
    info = {"n_segments": len(segX), "n_users": len(users), "L": L,
            "centre_lat_lon": [float(lat0 + np.degrees(cy / R_EARTH)),
                               float(lon0 + np.degrees(cx / (R_EARTH * np.cos(np.radians(lat0)))))],
            "mean_speed_median": float(np.median(sp)) if len(sp) else None,
            "share_static_segments": float(np.mean(np.asarray(sp) < 0.1)) if len(sp) else None}
    print(info)
    out = out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "trace",
                              "geolife_segments.mat")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    segU = np.array([int(os.path.normpath(x).split(os.sep)[-3]) for x in src])
    savemat(out, {"segX": segX, "segY": segY, "segU": segU, "L": L}, do_compression=True)
    with open(out.replace(".mat", "_info.txt"), "w") as fh:
        fh.write(repr(info) + "\n")
    return info


if __name__ == "__main__":
    # usage: prepare_trace.py <GeoLife Data folder> [L] [out.mat] [--square]
    # default: fold every one-hour window into the square; --square keeps only
    # windows that stay inside one real L x L square of Beijing (few exist).
    a = [x for x in sys.argv[1:] if x != "--square"]
    run = main if "--square" in sys.argv else main_fold
    run(a[0], float(a[1]) if len(a) > 1 else 1000.0, a[2] if len(a) > 2 else None)
