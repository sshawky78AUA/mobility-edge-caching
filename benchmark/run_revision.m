function run_revision(part, nparts)
% RUN_REVISION  Extra experiments added after the internal review (Dec. 2026).
% Every job writes its own result files and is skipped when they exist, so the
% script can be stopped and restarted. Split over n sessions with
% run_revision(k, n), k = 1..n. Needs the main sweep (run_sweep) for the
% mismatch experiment. Results go to results/revision/.
%   mismatch    Table VII: train on one model, test on another (10 seeds, 1 and 10 m/s)
%   mixed       Table VIII: 70% static users (10 seeds)
%   static      static share swept from 0 to 1 at 10 and 20 m/s
%   frozen      D2D baseline: each model's user positions, held still
%   entropy     Markov-cell stay probability swept at fixed speed
%   factorial   random walk at 5 m/s: cell size x deadline x Ds
%   rwpfast     RWP at higher nominal speeds, to compare models at matched measured speed
%   sens_*      one parameter changed at a time (cell size, Td, Ds, gamma, C, U)
if nargin < 1, part = 1; end
if nargin < 2, nparts = 1; end
P0 = bench_config();
root = fullfile('results', 'revision');
if ~exist(root, 'dir'), mkdir(root); end
jobs = {};
for v = [10 1], for s = 1:10, jobs{end+1} = {'mismatch', v, s}; end, end %#ok<AGROW>
for v = [1 2 5 10 20], jobs{end+1} = {'mixed', v}; end %#ok<AGROW>
for v = [10 20], for fr = 0:0.1:1, jobs{end+1} = {'static', v, fr}; end, end %#ok<AGROW>
jobs{end+1} = {'frozen'};
for st = [0 0.3 0.6 0.9], jobs{end+1} = {'entropy', st}; end %#ok<AGROW>
for ns = [4 5 10], for td = [30 60 120], for ds = [5 10 20]
  jobs{end+1} = {'factorial', ns, td, ds}; %#ok<AGROW>
end, end, end
jobs{end+1} = {'rwpfast'};
sens = {'nSide', 10; 'nSide', 4; 'Td', 30; 'Td', 120; 'Ds', 5; 'Ds', 20; ...
        'gamma', 0.6; 'gamma', 1.0; 'C', 20; 'C', 100; 'U', 100; 'U', 400};
for i = 1:size(sens, 1), jobs{end+1} = {'sens', sens{i,1}, sens{i,2}}; end %#ok<AGROW>

for j = part:nparts:numel(jobs)
  J = jobs{j};
  switch J{1}
    case 'mismatch'
      P = P0; P.outdir = 'results';                      % uses the main-sweep runs
      fn = fullfile('results', sprintf('mismatch_v%g_part%d.mat', J{2}, J{3}));
      if ~exist(fn, 'file'), run_mismatch(J{2}, J{3}, P); end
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
    case 'frozen'
      P = bench_config('outdir', fullfile(root, 'frozen'), 'speeds', [1 10], ...
            'models', {'static','frozen_randwalk','frozen_rwp','frozen_gaussmarkov', ...
                       'frozen_markovcell','frozen_manhattan','frozen_levy'}, ...
            'names', {'Static','Random walk','RWP','Gauss-Markov','Markov cell','Manhattan','Levy walk'});
      run_sweep(1, 1, P); collect_results(P);
    case 'entropy'
      P = bench_config('outdir', fullfile(root, sprintf('entropy_%g', J{2})), 'mc_stay', J{2}, ...
            'speeds', [5 10], 'models', {'markovcell'}, 'names', {'Markov cell'});
      run_sweep(1, 1, P); collect_results(P);
    case 'factorial'
      P = bench_config('outdir', fullfile(root, sprintf('factorial_n%d_td%d_ds%d', J{2}, J{3}, J{4})), ...
            'nSide', J{2}, 'Td', J{3}, 'Ds', J{4}, 'speeds', 5, 'seeds', 1:5, ...
            'models', {'randwalk'}, 'names', {'Random walk'});
      run_sweep(1, 1, P); collect_results(P);
    case 'rwpfast'
      P = bench_config('outdir', fullfile(root, 'rwpfast'), 'speeds', [30 45], ...
            'models', {'rwp'}, 'names', {'RWP'});
      run_sweep(1, 1, P); collect_results(P);
    case 'sens'
      P = bench_config('outdir', fullfile(root, sprintf('sens_%s_%g', J{2}, J{3})), J{2}, J{3}, ...
            'speeds', [1 5 20], 'seeds', 1:3);
      run_sweep(1, 1, P); collect_results(P);
  end
  fprintf('job %d/%d done: %s\n', j, numel(jobs), J{1});
end
end
