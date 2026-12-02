function make_tables(P)
% MAKE_TABLES  Print the numbers behind Tables VI-VIII and the headline results
% of Section VI for the parameter set P (default: the paper settings).
% Run after run_all(P), or after collect_results(P) for the main sweep alone.
if nargin < 1, P = bench_config(); end
S = load(fullfile(P.outdir, 'summary.mat')); A = S.A; Q = A.P;
nm = numel(Q.models);
fprintf('\n=== Results in %s (U = %d, Td = %g s, Ds = %g s, C = %d, c = %d, seeds = %d)\n', ...
        P.outdir, Q.U, Q.Td, Q.Ds, Q.C, Q.c, numel(Q.seeds));

% Table VI: measured mobility statistics
for v = P.table_speeds
  vi = find(abs(Q.speeds - v) < 1e-9, 1);
  if isempty(vi), continue; end
  fprintf('\nTable VI, v = %g m/s\n%-14s %7s %8s %9s %8s %9s %6s %6s\n', v, 'Model', 'Speed', ...
          'Sojourn', 'Handov/h', 'Contact', 'Intercont', 'Reach', 'Pstay');
  for mi = 1:nm
    s = squeeze(A.stats(mi, vi, :));
    fprintf('%-14s %7.2f %8.1f %9.1f %8.1f %9.0f %6.2f %6.2f\n', Q.names{mi}, s(1), s(2), ...
            s(3), s(4), s(5), s(9), s(8));
  end
end

% Hit ratios and gain of the mobility-aware placement over most popular
fprintf('\nEffective hit ratio of the mobility-aware placement (MPC = %.3f)\n%-14s', ...
        mean(mean(A.eff(:,:,1))), 'Model');
fprintf(' %7g', Q.speeds); fprintf('   (m/s)\n');
for mi = 1:nm
  fprintf('%-14s', Q.names{mi}); fprintf(' %7.3f', A.eff(mi,:,2)); fprintf('\n');
end
gain = 100 * (A.eff(:,:,2) ./ A.eff(:,:,1) - 1);
moving = find(~strcmp(Q.models, 'static'));
fprintf('Gain over MPC at %g m/s: %.1f%% to %.1f%% across models\n', Q.speeds(end), ...
        min(gain(moving, end)), max(gain(moving, end)));
reach = A.stats(:,:,9); fit = setdiff(moving, find(strcmp(Q.models, 'rwp')));
x = reach(fit,:) - 1; y = gain(fit,:);
fprintf('Gain per additional reachable SBS (all moving models but RWP): %.1f%%\n', ...
        sum(x(:).*y(:)) / sum(x(:).^2));
lru = A.eff(:,:,3); pred = mean(mean(A.snap(:,:,3))) * A.stats(:,:,8);
fprintf('LRU: max |effective - snapshot x P(stay >= Ds)| = %.4f\n', max(abs(lru(:) - pred(:))));

% D2D offloading
fprintf('\nD2D offloading ratio (rows: models; columns: speeds)\n');
for k = 1:numel(Q.Dd_list)
  fprintf('Dd = %g s\n', Q.Dd_list(k));
  for mi = 1:nm
    fprintf('  %-14s', Q.names{mi}); fprintf(' %7.3f', A.d2d(mi,:,k)); fprintf('\n');
  end
end
f = fullfile(P.outdir, 'd2d_prediction_matlab.csv');
if exist(f, 'file')
  T = d2d_predict(P); R = T.rows;                 % model, speed, seed, Dd, g, pred, sim
  [~, ~, id] = unique(R(:, [1 2 4]), 'rows');
  e = abs(accumarray(id, R(:,6), [], @mean) - accumarray(id, R(:,7), [], @mean));
  fprintf('Prediction of Eq. (5), seed-averaged: mean |error| %.4f, max %.4f over %d configurations\n', ...
          mean(e), max(e), numel(e));
end

% Table VII: training on the wrong model
for v = P.mismatch_speeds
  f = fullfile(P.outdir, sprintf('mismatch_v%g.mat', v));
  if ~exist(f, 'file'), continue; end
  M = load(f); H = mean(M.H, 3);
  fprintf('\nTable VII, v = %g m/s: effective hit ratio, rows = trained on, columns = tested on\n%-14s', v, '');
  fprintf(' %6.6s', Q.names{:}); fprintf('\n');
  for i = 1:nm
    fprintf('%-14s', Q.names{i}); fprintf(' %6.3f', H(i,:)); fprintf('\n');
  end
  fprintf('%-14s', 'MPC'); fprintf(' %6.3f', mean(M.Hmpc, 2)); fprintf('\n');
end

% Table VIII: mixed population (static share P.mix_static, the rest random walk)
f = fullfile(P.outdir, 'mixed.mat');
if exist(f, 'file')
  M = load(f); r = M.rows;                     % share, v, seed, 7 policies, MA(movers), D2D
  fprintf('\nTable VIII: %g%% static users, the rest random walk (mean, and paired difference to MPC with 95%% CI)\n', 100 * r(1,1));
  fprintf('%6s %7s %26s %26s %26s %26s %7s\n', 'v', 'MPC', 'MA (mix)', 'MA (movers)', 'Blend', 'Prob', 'LRU');
  for v = unique(r(:,2)).'
    k = r(:,2) == v; n = sum(k); t = tinv95(n - 1);
    mpc = r(k, 4);
    cols = [r(k,5), r(k,11), r(k,9), r(k,10)];   % MA mix, MA movers, blend, prob
    fprintf('%6g %7.3f', v, mean(mpc));
    for c = 1:4
      d = cols(:,c) - mpc;
      fprintf('  %.3f (%+.4f +- %.4f)', mean(cols(:,c)), mean(d), t * std(d) / sqrt(n));
    end
    fprintf(' %7.3f\n', mean(r(k,6)));
  end
end

% Policies side by side (effective hit ratio / mean delivery delay of hits)
if isfield(A, 'policies')
  for v = P.table_speeds
    vi = find(abs(Q.speeds - v) < 1e-9, 1);
    if isempty(vi), continue; end
    fprintf('\nPolicies at %g m/s: effective hit ratio / delay of hits (s)\n%-14s', v, 'Model');
    fprintf(' %15s', A.policies{:}); fprintf('\n');
    for mi = 1:nm
      fprintf('%-14s', Q.names{mi});
      fprintf('   %.3f / %5.1f', [squeeze(A.eff(mi,vi,:)).'; squeeze(A.delay(mi,vi,:)).']);
      fprintf('\n');
    end
  end
end
fprintf('\n');
end

function t = tinv95(df)
tab = [12.706 4.303 3.182 2.776 2.571 2.447 2.365 2.306 2.262 2.228];
if df < 1, t = NaN; elseif df <= numel(tab), t = tab(df); else, t = 1.96; end
end
