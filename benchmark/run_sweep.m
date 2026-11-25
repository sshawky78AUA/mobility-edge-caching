function run_sweep(part, nparts, P)
% RUN_SWEEP  Main sweep: every model x speed x seed. Results go to P.outdir.
% Run with run_sweep(1,1), or split across processes with run_sweep(k, n).
% run_sweep(1, 1, P) uses the parameter set P from bench_config(...).
if nargin < 1, part = 1; end
if nargin < 2, nparts = 1; end
if nargin < 3, P = bench_config(); end
jobs = [];
for mi = 1:numel(P.models)
  for v = P.speeds
    for s = P.seeds
      jobs = [jobs; mi, v, s]; %#ok<AGROW>
    end
  end
end
for j = part:nparts:size(jobs,1)
  mi = jobs(j,1); v = jobs(j,2); s = jobs(j,3);
  fn = fullfile(P.outdir, sprintf('main_%s_v%g_s%d.mat', P.models{mi}, v, s));
  if exist(fn, 'file'), continue; end
  res = run_one(mi, v, s, P); %#ok<NASGU>
  save('-v7', fn, 'res');
  fprintf('%s done\n', fn);
end
end
