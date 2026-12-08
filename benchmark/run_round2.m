function run_round2(part, nparts)
% RUN_ROUND2  Second revision (Dec. 2026): every experiment that reports a
% reactive-cache (LRU/LFU) number is rerun with a one-hour cache warm-up
% (P.Tcw), plus the reactive-cache controls, the vehicular road layout, the
% GeoLife trace with per-user output, and the sensitivity runs with more seeds.
% Resumable: runs whose result files exist are skipped. Split over n sessions
% with run_round2(k, n). Results go to results/ (main sweep) and results/revision/.
%   main       main sweep (7 models x 6 speeds x 10 seeds)
%   road200/500  vehicles on a ring road, one RSU every 200 or 500 m
%   trace      GeoLife windows (benchmark/prepare_trace.py)
%   union_k    control: static users served by their k nearest SBSs
%   lfu10h     control: ten-hour cache warm-up (LFU learning speed)
%   factorial  random walk at 5 m/s: cell size x deadline x Ds
%   mixed / static   70% static users; static share swept 0..1
%   sens_*     one parameter changed at a time, 5 seeds (10 for the two
%              settings in which the reach falls below one at 20 m/s)
if nargin < 1, part = 1; end
if nargin < 2, nparts = 1; end
P0 = bench_config();
root = fullfile('results', 'revision');
shared = {};   % jobs whose runs are split over all sessions
whole  = {};   % jobs run by a single session (job index mod nparts)
shared{end+1} = {'main'};
shared{end+1} = {'road', 200}; shared{end+1} = {'road', 500};
shared{end+1} = {'trace'};
for k = 1:4, shared{end+1} = {'union', k}; end %#ok<AGROW>
shared{end+1} = {'lfu10h'};
for ns = [4 5 10], for td = [30 60 120], for ds = [5 10 20]
  shared{end+1} = {'factorial', ns, td, ds}; %#ok<AGROW>
end, end, end
sens = {'nSide', 10; 'nSide', 4; 'Td', 30; 'Td', 120; 'Ds', 5; 'Ds', 20; ...
        'gamma', 0.6; 'gamma', 1.0; 'C', 20; 'C', 100; 'U', 100; 'U', 400};
for i = 1:size(sens, 1), shared{end+1} = {'sens', sens{i,1}, sens{i,2}}; end %#ok<AGROW>
for v = [1 2 5 10 20], whole{end+1} = {'mixed', v}; end %#ok<AGROW>
for v = [10 20], for fr = 0:0.1:1, whole{end+1} = {'static', v, fr}; end, end %#ok<AGROW>

for j = 1:numel(shared)
  J = shared{j}; P = [];
  switch J{1}
    case 'main'
      P = P0;
    case 'road'
      P = bench_config('outdir', fullfile(root, sprintf('road%d', J{2})), 'layout', 'road', ...
            'L', 5 * J{2}, 'speeds', [0 5 10 15 20 25 30], 'models', {'road'}, 'names', {'Road'});
    case 'trace'
      P = bench_config('outdir', fullfile(root, 'trace'), 'models', {'trace'}, ...
            'names', {'GeoLife trace'}, 'speeds', 1);
    case 'union'
      P = bench_config('outdir', fullfile(root, sprintf('union_k%d', J{2})), 'union_k', J{2}, ...
            'models', {'static'}, 'names', {'Static'}, 'speeds', 1);
    case 'lfu10h'
      P = bench_config('outdir', fullfile(root, 'lfu10h'), 'Tcw', 36000, ...
            'models', {'static', 'randwalk'}, 'names', {'Static', 'Random walk'}, ...
            'speeds', [10 20], 'seeds', 1:3);
    case 'factorial'
      P = bench_config('outdir', fullfile(root, sprintf('factorial_n%d_td%d_ds%d', J{2}, J{3}, J{4})), ...
            'nSide', J{2}, 'Td', J{3}, 'Ds', J{4}, 'speeds', 5, 'seeds', 1:5, ...
            'models', {'randwalk'}, 'names', {'Random walk'});
    case 'sens'
      nseed = 5; if (strcmp(J{2}, 'nSide') && J{3} == 10) || (strcmp(J{2}, 'Ds') && J{3} == 20), nseed = 10; end
      P = bench_config('outdir', fullfile(root, sprintf('sens_%s_%g', J{2}, J{3})), J{2}, J{3}, ...
            'speeds', [5 20], 'seeds', 1:nseed);
  end
  run_sweep(part, nparts, P);
  fprintf('shared job %d/%d (%s) done by part %d\n', j, numel(shared), J{1}, part);
end
for j = part:nparts:numel(whole)
  J = whole{j};
  switch J{1}
    case 'mixed'
      fn = fullfile(root, sprintf('mixed_v%g.mat', J{2}));
      if ~exist(fn, 'file')
        P = P0; P.outdir = root;
        rows = run_mixed(J{2}, 1:10, P); save('-v7', fn, 'rows');
      end
    case 'static'
      fn = fullfile(root, sprintf('static_v%g_f%g.mat', J{2}, J{3}));
      if ~exist(fn, 'file')
        P = P0; P.outdir = root;
        rows = run_mixed(J{2}, 1:5, P, J{3}); save('-v7', fn, 'rows');
      end
  end
  fprintf('whole job %d/%d (%s) done by part %d\n', j, numel(whole), J{1}, part);
end
end
