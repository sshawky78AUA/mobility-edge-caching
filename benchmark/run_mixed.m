function rows = run_mixed(speeds, seeds, P, fracs)
% RUN_MIXED  Mixed population: a share of the users are static and the rest
% follow a random walk at speed v. On the same test runs (common random
% numbers) it compares MPC, LRU, LFU, the mobility-aware placement trained on
% the mixed population, its blend with MPC, the probabilistic placement, and
% the mobility-aware placement trained on an all-moving random walk (a
% mismatch that ignores the static users).
%   run_mixed([], [], P)            Table VIII: share P.mix_static
%   run_mixed(v, seeds, P, fracs)   sweep of the static share, e.g. 0:0.1:1
% Results: mixed.mat / mixed.csv (or mixed_sweep.*) in P.outdir, one row per
% static share, speed and seed.
if nargin < 3, P = bench_config(); end
if nargin < 1 || isempty(speeds), speeds = P.mixed_speeds; end
if nargin < 2 || isempty(seeds), seeds = P.mixed_seeds; end
sweep = nargin >= 4 && ~isempty(fracs);
if ~sweep, fracs = P.mix_static; end
p = zipf_pmf(P.N, P.gamma);
Xmpc = repmat((1:P.N) <= P.C, P.nSBS, 1);
nb = round(P.blend_beta * P.C);
rows = [];
for fr = fracs
  P.mix_static = fr;
  for v = speeds
    for s = seeds
      [Xt, Yt] = gen_mobility('mix_randwalk', v, P, 1000 + s);
      [Wm, pm] = estimate_reach(sbs_assoc(Xt, Yt, P), P);
      Xma_mix = place_mobility_aware(Wm, pm, p, P);
      Xblend  = place_mobility_aware(Wm, pm, p, P, repmat((1:P.N) <= nb, P.nSBS, 1));
      Xprob   = place_probabilistic(Wm, pm, p, P, 30000 + s);
      [Xt, Yt] = gen_mobility('randwalk', v, P, 1000 + s);
      [Wr, pr] = estimate_reach(sbs_assoc(Xt, Yt, P), P);
      Xma_mov = place_mobility_aware(Wr, pr, p, P);
      set_seed(20000 + s);
      Yd2d = false(P.U, P.N);
      for u = 1:P.U
        q = p; for k = 1:P.c
          f = find(cumsum(q)/sum(q) >= rand, 1, 'first'); Yd2d(u, f) = true; q(f) = 0;
        end
      end
      Pe = P; Pe.Tsim = P.Tsim + P.Tcw; Pe.Tcw_used = P.Tcw;   % cache warm-up
      [X, Y] = gen_mobility('mix_randwalk', v, Pe, s);
      S = sbs_assoc(X, Y, P);
      R = gen_requests(Pe, s);
      a = eval_requests(X, Y, S, R, Xmpc, Xma_mix, Yd2d, Pe, {Xblend, Xprob});
      b = eval_requests(X, Y, S, R, Xmpc, Xma_mov, Yd2d, Pe);
      % columns: share, v, seed, 7 policies (trained on the mix), MA trained on movers, D2D
      rows = [rows; fr, v, s, a.eff, b.eff(2), a.d2d(:).']; %#ok<AGROW>
      fprintf('mixed static=%.1f v=%g s=%d: MPC %.3f MA(mix) %.3f MA(movers) %.3f\n', ...
              fr, v, s, a.eff(1), a.eff(2), b.eff(2));
    end
  end
end
if sweep, name = 'mixed_sweep'; else, name = 'mixed'; end
pol = P.policies;
save('-v7', fullfile(P.outdir, [name '.mat']), 'rows', 'P', 'pol');
fid = fopen(fullfile(P.outdir, [name '.csv']), 'w');
tag = lower(strrep(pol, '-', '_'));
fprintf(fid, ['static_share,speed,seed', sprintf(',eff_%s', tag{:}), ',eff_ma_movers']);
fprintf(fid, ',d2d_Dd%d', P.Dd_list); fprintf(fid, '\n');
for k = 1:size(rows, 1)
  fprintf(fid, '%g,%g,%d', rows(k,1:3)); fprintf(fid, ',%.6g', rows(k,4:end)); fprintf(fid, '\n');
end
fclose(fid);
end
