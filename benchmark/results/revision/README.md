# Revision runs (December 2026)

Outputs of `run_revision.m` and the GeoLife trace run, used in Section 6 of the paper.
Each folder holds the per-run `.mat` files, `raw.csv` (one row per run) and `params.csv`.

| Folder | What it varies | Paper |
|---|---|---|
| `mismatch_v*.mat`, `mixed_v*.mat` | train on one model, test on another; 70% static users | Tables 8 and 9 |
| `static_v*_f*.mat` | share of static users 0 to 100% | Fig. 5 |
| `frozen/` | each model's users held still (D2D baseline) | Section 6.4 |
| `entropy_*` | Markov-cell stay probability at fixed speed | Section 6.3 |
| `factorial_n*_td*_ds*` | cell side x deadline x D_s at 5 m/s | Fig. 4b |
| `sens_<param>_<value>` | one parameter at a time | Section 6.3, Fig. 4b |
| `rwpfast/` | RWP at 30 and 45 m/s | Section 6.3 |
| `trace/` | GeoLife trace (summary statistics only) | Section 6.6, Fig. 4a |
| `sensitivity_summary.csv` | one row per sensitivity case | Section 6.3 |

The GeoLife trajectories themselves are not included: their license (Microsoft Research
License Agreement) does not allow redistribution. Download GeoLife Trajectories 1.3 from
Microsoft Research, then run

    python3 benchmark/prepare_trace.py "<path>/Geolife Trajectories 1.3/Data" 1000

to rebuild `results/trace/geolife_segments.mat` (about 40 s), and run the `trace` model.
