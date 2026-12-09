function res = run_one(mi, v, seed, P)
% RUN_ONE  One (model, speed, seed) point of the main sweep.
model = P.models{mi};
p = zipf_pmf(P.N, P.gamma);
% Mobility-aware placement is trained on an independent run of the same model
[Xt, Yt] = gen_mobility(model, v, P, 1000 + seed);
[W, piB] = estimate_reach(sbs_assoc(Xt, Yt, P), P);
Xma  = place_mobility_aware(W, piB, p, P);
Xmpc = repmat((1:P.N) <= P.C, P.nSBS, 1);
% blend: share blend_beta of every cache holds the MPC files, the rest is greedy
nb = round(P.blend_beta * P.C);
Xblend = place_mobility_aware(W, piB, p, P, repmat((1:P.N) <= nb, P.nSBS, 1));
Xprob  = place_probabilistic(W, piB, p, P, 30000 + seed);
% User caches: each user stores c distinct files drawn in proportion to popularity
set_seed(20000 + seed);
Yd2d = false(P.U, P.N);
for u = 1:P.U
  q = p; for k = 1:P.c
    f = find(cumsum(q)/sum(q) >= rand, 1, 'first'); Yd2d(u, f) = true; q(f) = 0;
  end
end
% Mobility and requests cover the cache warm-up (P.Tcw) plus the measured
% hour; warm-up requests only fill the reactive caches (eval_requests).
Pe = P; Pe.Tsim = P.Tsim + P.Tcw; Pe.Tcw_used = P.Tcw;
[X, Y, tidx] = gen_mobility(model, v, Pe, seed);
S = sbs_assoc(X, Y, P);
R = gen_requests(Pe, seed);
out = eval_requests(X, Y, S, R, Xmpc, Xma, Yd2d, Pe, {Xblend, Xprob});
m = P.Tcw + 1 : size(X, 2);                     % statistics on the measured hour
st  = mobility_stats(X(:, m), Y(:, m), S(:, m), P, seed);
res = struct('model', model, 'v', v, 'seed', seed, 'snap', out.snap, ...
             'eff', out.eff, 'delay', out.delay, 'd2d', out.d2d, ...
             'd2d_own', out.d2d_own, 'K', out.K, 'stats', st, 'W', W, ...
             'user_K', out.user_K, 'user_eff', out.user_eff, 'trace_idx', tidx, ...
             'tc', out.tc, 'tc_acc', out.tc_acc, 'eff_acc', out.eff_acc, 'kr', out.kr);
end
