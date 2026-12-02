# Reporting checklist for caching studies with mobile users

From Section VII of "Does User Mobility Help or Hurt Edge Caching? A Survey and a
Unified Benchmark". The benchmark in `benchmark/` computes every quantity below
(`mobility_stats.m`, `make_tables.m`).

| # | Item | Why it matters | How to report or measure |
|---|------|----------------|--------------------------|
| 1 | Every model parameter, the boundary rule and the initial state | RWP drifts without a warm-up, and boundary rules change where users spend their time | List all parameters; start from the stationary regime or discard a warm-up, and say which |
| 2 | Mean speed including pauses | The nominal speed can exceed the measured one tenfold | Mean displacement per second over all users and times |
| 3 | Sojourn time and the probability of staying D_s in the current cell | They decide how much reactive caching loses to handovers | Total time divided by the number of stays; share of request instants followed by a stay of D_s |
| 4 | Reach over the deadline | It tracks the gain of mobility-aware placement | Mean number of cells in which a user stays D_s within T_d of a random instant |
| 5 | Contact-length distribution | It predicts D2D offloading (Eqs. 4-5) | Histogram of contact lengths per user pair; g(D_d) |
| 6 | Delivery requirement and a delivery-aware metric | The snapshot hit ratio can reverse the ranking of placements | State D_s, D_d and T_d; report the effective hit ratio and the delivery delay |
| 7 | Baselines under the same mobility and the same delivery rule | They separate the gain of using mobility from a baseline's exposure to it | MPC, and LRU or LFU judged by the same rule as the proposed scheme |
| 8 | A sweep of mobility over the target users, in physical units | The sign of the effect can change within the range | Speeds in m/s for walking, cycling or driving |
| 9 | Tests under mismatched mobility and with static users | A placement trained on moving users can fall below MPC | Train on one model and test on another; vary the share of static users |
| 10 | Seeds and confidence intervals | Differences between policies are often small | Common random numbers across policies and paired intervals |
