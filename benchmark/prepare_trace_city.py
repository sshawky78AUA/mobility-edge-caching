"""GeoLife one-hour windows in real city coordinates (no folding), with the
transport mode of each window where the user labelled it.

Same windows as prepare_trace.py's fold mode (one-second resampling, gaps over
MAX_GAP or jumps over MAX_SPEED split a trajectory, non-overlapping windows of
T = 3600 + 60 + 1 s), but positions stay in metres around (39.98 N, 116.33 E).
The mode of a window is the label (walk, bike, bus, car, taxi, subway, train,
airplane, ...) covering most of its seconds, or 'none' when under half of the
window is labelled. Output: results/trace/geolife_city.npz
Usage: python3 prepare_trace_city.py <Geolife Trajectories 1.3 folder>
"""
import glob, os, sys
from datetime import datetime
import numpy as np
from prepare_trace import read_plt, to_xy, MAX_GAP, MAX_SPEED

T = 3600 + 60 + 1
DAY0 = datetime(1899, 12, 30)

def labels_of(userdir):
    f = os.path.join(userdir, "labels.txt")
    if not os.path.exists(f):
        return None
    out = []
    for line in open(f).read().splitlines()[1:]:
        a = line.split("\t")
        if len(a) < 3:
            continue
        s = (datetime.strptime(a[0], "%Y/%m/%d %H:%M:%S") - DAY0).total_seconds()
        e = (datetime.strptime(a[1], "%Y/%m/%d %H:%M:%S") - DAY0).total_seconds()
        out.append((s, e, a[2].strip()))
    return out

def main(root):
    files = sorted(glob.glob(os.path.join(root, "**", "Trajectory", "*.plt"), recursive=True))
    lat0, lon0 = 39.98, 116.33
    X, Y, U, M, S = [], [], [], [], []
    labcache = {}
    for f in files:
        try:
            lat, lon, t, d0 = read_plt(f)
        except Exception:
            continue
        if len(t) <= 10:
            continue
        udir = os.path.dirname(os.path.dirname(f)); uid = int(os.path.basename(udir))
        if uid not in labcache:
            labcache[uid] = labels_of(udir)
        labs = labcache[uid]
        x, y = to_xy(lat, lon, lat0, lon0)
        t0 = d0 * 86400.0
        dt = np.diff(t); v = np.hypot(np.diff(x), np.diff(y)) / np.maximum(dt, 1)
        cut = np.where((dt > MAX_GAP) | (v > MAX_SPEED))[0]
        start = 0
        for c in list(cut) + [len(t) - 1]:
            seg = slice(start, c + 1); tt = t[seg]
            if tt[-1] - tt[0] >= T:
                tq = np.arange(tt[0], tt[-1] + 1)
                px, py = np.interp(tq, tt, x[seg]), np.interp(tq, tt, y[seg])
                k = 0
                while k + T <= len(px):
                    ts = t0 + tq[k]
                    mode = "none"
                    if labs:
                        cover = {}
                        for s, e, m in labs:
                            ov = min(e, ts + T) - max(s, ts)
                            if ov > 0:
                                cover[m] = cover.get(m, 0) + ov
                        if cover:
                            m, ov = max(cover.items(), key=lambda kv: kv[1])
                            if ov >= T / 2:
                                mode = m
                    X.append(px[k:k + T].astype(np.float32)); Y.append(py[k:k + T].astype(np.float32))
                    U.append(uid); M.append(mode); S.append(ts)
                    k += T
            start = c + 1
    X, Y = np.array(X), np.array(Y)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "trace", "geolife_city.npz")
    np.savez_compressed(out, X=X, Y=Y, U=np.array(U), M=np.array(M), S=np.array(S))
    sp = np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)).mean(axis=1)
    modes, cnt = np.unique(M, return_counts=True)
    print(len(X), "windows,", len(set(U)), "users; mean speed", sp.mean().round(2))
    print(dict(zip(modes, cnt)))

if __name__ == "__main__":
    main(sys.argv[1])
