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
| `paper/` | LaTeX source (elsarticle 5p), bibliography and figures; `V2/` and `V3/` are single-file snapshots sent for review |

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

## Building the paper

```
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## License

Code: MIT (`LICENSE`). Results and coding sheet: CC BY 4.0 (`LICENSE-DATA.md`).
