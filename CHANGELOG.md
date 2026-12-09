# Changes between paper versions

## V3 to V4 (December 2026), tag `v4-runs` for the simulations

Code
- `eval_requests.m` now also returns, per measured request, the completion time
  under the strict rule (`tc`) and under an accumulating rule where a transfer
  resumes after a handover (`tc_acc`, `eff_acc`), and the number of SBSs with a
  stay of at least `Ds` before the deadline (`kr`). The existing outputs are
  unchanged: rerunning the main sweep reproduced every stored V3 run exactly
  (`check_reproduction.py`; 340 runs re-executed, all fields identical).
- `run_mismatch.m` now uses exactly the training run, `W`, `piB`, test paths,
  requests and cache warm-up of `run_one.m`. In V3 the mismatch table (Table 9)
  had not been regenerated after the warm-up was added, and its training shares
  were computed over slightly more columns; its diagonal was 0.001 to 0.003 above
  the MA column of Table 7. The diagonal now equals Table 7 exactly. Speeds 5 and
  20 m/s were added.
- New: `run_d2d_hetero.m` (D2D formula with static and moving users, g pooled,
  per pair type and per pair), `run_trainlen.m` (W from 10 min, 1 h, 6 h, or the
  users' own previous hour), `run_rules.m` (strict and accumulating rules for
  Ds = 5 and 20 s), `v4_analysis.py` (delay over all requests, co-hit delay,
  reference averaged over the per-request reach, paired intervals),
  `prepare_trace_city.py` and `city_trace.py` / `city_trace_summary.py` (GeoLife
  on 200 m cells over the whole city, without folding, by speed and transport
  mode), `check_reproduction.py`.

Why Table 6 moved between V2 and V3
- The mobility code did not change. From V3 on, the measured hour starts after a
  one-hour cache warm-up, so the statistics are taken from 5600 s to 9200 s of
  each run instead of from 2000 s to 5600 s. A three-hour stationarity test
  (`run_stationarity.m`, 3 seeds, `results/revision/stationarity.csv`) gives hour-to-hour differences below 0.3% at 10 m/s
  and up to 4% in mean sojourn at 1 m/s, where the handovers of slow users are
  strongly correlated; Gauss-Markov's first hour is about 4% longer in sojourn.

Literature
- OpenAlex search for 2025-2026 with counts per stage (`corpus/search_update_2025_2026.md`);
  two studies and six surveys added.
- Corrected coding of AlNagar et al. (2022): the paper reports that latency rises
  with speed; V3 coded the effect as a gain that grows with speed.
