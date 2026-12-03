# Benchmark: user mobility models in edge caching

MATLAB code for Section VI of "Does User Mobility Help or Hurt Edge Caching?
A Survey and a Unified Benchmark". It simulates the network, the users'
movement, the requests and the caching policies from scratch; nothing is
precomputed. The code also runs unchanged in GNU Octave (tested with Octave 8).
The Python scripts are optional and only analyze and plot results.

## Quick start

Download or clone the repository, then in MATLAB or Octave:

```matlab
cd benchmark
run_all(bench_config('quick'))   % every experiment at a small scale, about 3-4 minutes
```

This runs the main sweep, the D2D prediction, the train/test mismatch and the
mixed-population experiment, prints the numbers behind Tables VI-VIII and
writes Figs. 2-4 to `results/quick/figures/`.

## Reproducing the paper

```matlab
run_all()        % paper settings; about 2-3 hours on one core in Octave
make_tables()    % print Tables VI-VIII and the headline numbers
```

The repository already contains every result file of the paper in `results/`,
so `make_tables()` and `plot_results()` work without rerunning anything, and
`run_all()` skips runs whose result file exists. To rerun from scratch, delete
`results/main_*.mat` first. The simulation is seeded, so a rerun gives the same
numbers.

To use several cores, start `run_sweep(k, n)` for `k = 1..n` in `n` separate
MATLAB or Octave sessions, then call `run_all()` once they have finished.

## Running with your own parameters

Every parameter is in `bench_config.m` and can be overridden by name. Give each
parameter set its own output folder:

```matlab
P = bench_config('U', 400, 'outdir', 'results/U400');            % more users
run_all(P)

P = bench_config('Ds', 20, 'Td', 120, 'outdir', 'results/Ds20_Td120');
run_all(P)

P = bench_config('models', {'static','randwalk','manhattan'}, ...
                 'names',  {'Static','Random walk','Manhattan'}, ...
                 'speeds', [1 3 10], 'seeds', 1:3, ...
                 'mismatch_speeds', 10, 'outdir', 'results/three_models');
run_all(P)
```

Each folder receives the per-run results, `summary.csv`, `raw.csv` (one row
per model, speed and seed), `params.mat`, the printed tables and the figures
in `<outdir>/figures/`. Axes are scaled to the data for any folder other than
the paper's.

The figures can also be drawn in Python from the same folder:

```
python3 analysis.py results/U400       # D2D prediction of Eqs. (4)-(5)
python3 plot_results.py results/U400   # Figs. 2-4 in results/U400/figures
```

### Main parameters

| Name | Paper value | Meaning |
|---|---|---|
| `L` | 1000 | Side of the square area (m) |
| `U` | 200 | Number of users |
| `Tsim` | 3600 | Simulated period in which requests arrive (s) |
| `Twarm` | 2000 | Warm-up discarded before `Tsim` (s) |
| `Td` | 60 | Delivery deadline after a request (s) |
| `nSide` | 5 | SBS grid is `nSide` x `nSide` |
| `N`, `gamma` | 1000, 0.8 | Library size and Zipf exponent |
| `C`, `c` | 50, 10 | SBS and user (D2D) cache sizes (files) |
| `lambda` | 1/120 | Requests per user per second |
| `Ds` | 10 | Seconds of uninterrupted SBS association needed to deliver a file |
| `Dd_list` | 2 5 10 20 30 | D2D transfer times evaluated (s) |
| `rD2D` | 50 | D2D range (m) |
| `speeds` | 0.5 1 2 5 10 20 | Travel speeds swept (m/s) |
| `seeds` | 1:10 | Independent runs per point |
| `models` | all seven | Any subset of `static`, `randwalk`, `rwp`, `gaussmarkov`, `markovcell`, `manhattan`, `levy` (set `names` to match) |
| `mix_static` | 0.7 | Share of static users in the mixed population (Table VIII) |
| `mismatch_speeds`, `mixed_speeds` | [1 10], [1 2 5 10 20] | Speeds of the mismatch and mixed-population experiments |

Model-specific parameters (pause times, Gauss-Markov memory, street spacing,
Lévy exponents) are listed at the end of `bench_config.m`.

## What each script does

| Script | Role | Output in `P.outdir` |
|---|---|---|
| `run_all(P)` | Runs everything below in order | all of the below |
| `run_sweep(k, n, P)` | Main sweep: models x speeds x seeds (Figs. 2-4, Table VI) | `main_<model>_v<speed>_s<seed>.mat` |
| `collect_results(P)` | Averages over seeds, 95% confidence intervals | `summary.mat`, `summary.csv`, `raw.csv`, `contact_hist.csv`, `params.csv` |
| `d2d_predict(P)` | Usable-contact probability g(D_d) and predicted offloading, Eqs. (4)-(5) | `d2d_prediction_matlab.csv` |
| `run_mismatch(v, [], P)` | Placement trained on one model, tested on another (Table VII) | `mismatch_v<speed>.mat` |
| `run_mixed([], [], P)` | 70% static users and 30% random walkers (Table VIII) | `mixed.mat`, `mixed.csv` |
| `make_tables(P)` | Prints Tables VI-VIII and the headline numbers | screen |
| `plot_results(P)` | Figs. 2-4 (MATLAB) | `figures/*.pdf` |
| `run_rwp_warmup(v, P)` | Classical vs stationary random waypoint (Sec. VI-A) | `rwp_warmup_v<speed>.mat` |
| `spatial_check(P)` | Share of time near the walls and at the center, per model | screen |

Building blocks:

| File | Role |
|---|---|
| `bench_config.m` | All parameters, presets and overrides |
| `gen_mobility.m` | Seven mobility models and the mixed population; reflection at the walls; warm-up discarded |
| `sbs_assoc.m` | Nearest-SBS association |
| `estimate_reach.m` | Reach matrix W used by the mobility-aware placement |
| `place_mobility_aware.m` | Greedy placement for objective (3) |
| `gen_requests.m`, `zipf_pmf.m` | Poisson requests, Zipf popularity |
| `eval_requests.m` | Snapshot and effective hit ratios (MPC, mobility-aware, LRU) and D2D offloading |
| `mobility_stats.m` | Speed, sojourn, handovers, reach, stay probability, contact statistics |
| `run_one.m` | One (model, speed, seed) point |
| `run_lengths.m`, `set_seed.m` | Helpers |
| `analysis.py`, `plot_results.py` | Python versions of the D2D prediction and of the figures (the paper figures were drawn with these) |

## Using a mobility trace

The paper's trace runs use the GeoLife Trajectories 1.3 dataset (Microsoft
Research). Its license forbids redistributing the data or anything derived from
it, so the trace pool is not in this repository. To rebuild it:

1. Download GeoLife Trajectories 1.3 from Microsoft Research and unzip it.
2. `python3 prepare_trace.py "<path>/Geolife Trajectories 1.3/Data" 1000`
   writes `results/trace/geolife_segments.mat` (about 40 s): every one-hour
   window of every trajectory, shifted to a random start and folded into the
   1 km square by reflection. Add `--square` to keep only windows that stay
   inside one real 1 km square of Beijing (few exist).
3. In MATLAB/Octave:
   `P = bench_config('outdir', fullfile('results','revision','trace'), 'models', {'trace'}, 'names', {'GeoLife trace'}, 'speeds', 1, 'seeds', 1:10); run_sweep(1,1,P); collect_results(P); d2d_predict(P);`

Any other trace works the same way: `gen_mobility` with model `'trace'` draws
U rows from `segX`/`segY` (positions in meters inside the `L` x `L` area, one
sample per second, `Tsim + Td + 1` columns).

## Revision runs

`run_revision.m` runs all experiments added after the internal review
(model mismatch and mixed populations with 10 seeds, static-share sweep,
frozen baselines, stay-probability sweep, factorial reach test, high-speed
RWP, one-factor sensitivity). It is resumable; outputs are in
`results/revision/`. `revision_analysis.py` and `sens_summary.py` summarize them.

## Notes

* Gauss-Markov users are reflected at the walls with a mirrored heading;
  random-walk and Lévy flights are sampled every second along the reflected path.
* Contacts longer than 600 s are counted in the last bin of the contact-length
  histogram.
* The extra runs at 1.5, 3, 4, 7 and 14 m/s in `results/` are not used in the
  paper; add these speeds to `speeds` to include them.
