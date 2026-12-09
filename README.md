# User Mobility in Edge Caching

Code, data and LaTeX source for

> S. Hosny and J. Tadrous, "Does User Mobility Help or Hurt Edge Caching?
> A Benchmark Study with a Structured Literature Review," manuscript prepared
> for *Computer Communications* (Elsevier), 2026.

## Contents

| Folder | What it holds |
|---|---|
| `benchmark/` | MATLAB simulation code of Section 6 (runs in MATLAB and GNU Octave), Python analysis and plotting |
| `benchmark/results/` | Per-run results (`main_*.mat`), per-seed table (`raw.csv`), contact-length histograms; `revision/` holds the road, trace, controls, factorial, sensitivity, mismatch, mixed and static-share runs |
| `corpus/` | Coding sheet of the 24 caching studies (Table 3) |
| `paper/` | LaTeX source (elsarticle 5p), bibliography and figures; `V2/`, `V3/` and `V4/` are single-file snapshots sent for review |

## Running the simulations

Everything in Section 6 is simulated from scratch by the MATLAB code in
`benchmark/`, which also runs in GNU Octave. In MATLAB or Octave:

```matlab
cd benchmark
run_all(bench_config('quick'))   % all experiments at a small scale, about 3-4 minutes
run_all()                        % the paper's settings, about 2-3 hours on one core
make_tables()                    % print the benchmark tables from the stored results
run_round2()                     % road layout, GeoLife trace, reactive-cache controls, factorial,
                                 % sensitivity, mixed and static-share runs (resumable)
run_d2d_hetero(); run_trainlen(); run_rules();   % round-3 checks (see CHANGELOG.md)
```

To change parameters (number of users, deadline, cache sizes, speeds, mobility
models, D2D range and so on), override them by name and pick an output folder:

```matlab
P = bench_config('U', 400, 'Ds', 20, 'outdir', 'results/U400_Ds20');
run_all(P)                       % tables on screen, figures in results/U400_Ds20/figures
```

`benchmark/README.md` lists every parameter, every script and its output. The
paper figures were drawn with `python3 analysis.py` and `python3 plot_results.py`
(numpy, pandas, matplotlib), which accept the same result folders.

## Checking a rerun

`python3 benchmark/check_reproduction.py NEW_DIR OLD_DIR` compares rerun results with stored ones field by field. `python3 benchmark/v4_analysis.py` computes the delay, accumulating-rule and reference results; `python3 benchmark/city_trace.py` and `city_trace_summary.py` run GeoLife on the unfolded city grid (needs `prepare_trace_city.py` first).

## Building the paper

```
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## License

Code: MIT (`LICENSE`). Results and coding sheet: CC BY 4.0 (`LICENSE-DATA.md`).
