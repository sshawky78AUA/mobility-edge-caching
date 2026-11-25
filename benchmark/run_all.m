function run_all(P, nparts)
% RUN_ALL  Run every simulation of Section VI for one parameter set, then
% print the tables and draw the figures.
%
%   run_all                          paper settings (several hours on one core)
%   run_all(bench_config('quick'))   small run, a few minutes; results/quick
%   P = bench_config('U', 400, 'Td', 120, 'outdir', 'results/U400_Td120');
%   run_all(P)                       your own parameters (see bench_config.m)
%
% run_all(P, n) splits the main sweep over n MATLAB/Octave sessions: start
% run_sweep(k, n, P) for k = 1..n in separate sessions, then call run_all(P)
% once they are done (finished runs are skipped).
if nargin < 1, P = bench_config(); end
if nargin < 2, nparts = 1; end
fprintf('Results go to %s\n', P.outdir);
save('-v7', fullfile(P.outdir, 'params.mat'), 'P');   % record the parameter set
t0 = tic;
if nparts == 1
  run_sweep(1, 1, P);                       % main sweep: models x speeds x seeds
end
collect_results(P);                         % summary.mat, raw.csv, summary.csv, contact_hist.csv
d2d_predict(P);                             % Eqs. (4)-(5) against simulation
for v = P.mismatch_speeds                   % Table VII
  if any(abs(P.speeds - v) < 1e-9)
    Pm = P; Pm.seeds = intersect(P.mismatch_seeds, P.seeds);
    run_mismatch(v, [], Pm);
  else
    warning('run_all: mismatch speed %g is not in P.speeds; skipped', v);
  end
end
run_mixed([], [], P);                       % Table VIII
make_tables(P);
try
  plot_results(P);
catch err
  warning('run_all: plotting failed (%s); the results are saved in %s', err.message, P.outdir);
end
fprintf('run_all finished in %.1f minutes\n', toc(t0) / 60);
end
