function rows = run_d2d_hetero(speeds, seeds, P)
% RUN_D2D_HETERO  Does the D2D formula survive pairs that are not alike?
% Population: a share P.mix_static of static users, the rest random walkers.
% For every pair the usable-contact probability g(Dd) is measured directly:
% the share of window starts in the measured hour whose window [t+1, t+1+Td]
% holds Dd consecutive seconds within range. Three predictions of the
% offloading ratio are compared with the simulated one:
%   pooled : one pair-averaged g for every pair (Eq. (6) as in the paper)
%   typed  : one g per pair type (static-static, static-walker, walker-walker)
%   pair   : every pair its own g
% Columns: v, seed, Dd, simulated, pooled, typed, pair, gSS, gSW, gWW.
if nargin < 3, P = bench_config(); end
if nargin < 1 || isempty(speeds), speeds = [1 5 10 20]; end
if nargin < 2 || isempty(seeds), seeds = 1:5; end
p = zipf_pmf(P.N, P.gamma); p = p(:);
q = inclusion_prob(p, P.c, 40000);
Xmpc = repmat((1:P.N) <= P.C, P.nSBS, 1);
rows = [];
for v = speeds
  for s = seeds
    set_seed(20000 + s);                          % user caches as in run_mixed
    Yd2d = false(P.U, P.N);
    for u = 1:P.U
      w = p.'; for k = 1:P.c
        f = find(cumsum(w)/sum(w) >= rand, 1, 'first'); Yd2d(u, f) = true; w(f) = 0;
      end
    end
    Pe = P; Pe.Tsim = P.Tsim + P.Tcw; Pe.Tcw_used = P.Tcw;
    [X, Y] = gen_mobility('mix_randwalk', v, Pe, s);
    set_seed(s + 777); stat = false(P.U, 1);      % the static users, as in gen_mobility
    stat(randperm(P.U, round(P.mix_static * P.U))) = true;
    S = sbs_assoc(X, Y, P);
    R = gen_requests(Pe, s);
    a = eval_requests(X, Y, S, R, Xmpc, Xmpc, Yd2d, Pe);
    cols = P.Tcw + 1 : P.Tcw + P.Tsim + P.Td + 1;   % measured hour plus the last window
    nT = P.Tsim;                                  % window starts
    for k = 1:numel(P.Dd_list)
      Dd = P.Dd_list(k);
      G = zeros(P.U);
      for u = 1:P.U - 1
        j = (u+1:P.U).';
        dx = X(j, cols) - X(u, cols); dy = Y(j, cols) - Y(u, cols);
        c = double(dx.^2 + dy.^2 <= P.rD2D^2);
        hit = any(c, 2);
        if ~any(hit), continue; end
        c = c(hit, :); jj = j(hit);
        e = conv2(c, ones(1, Dd), 'valid') >= Dd - 0.5;   % e(:,i): seconds i..i+Dd-1 all in range
        % window start t (1..nT) covers seconds t+1..t+1+Td: runs starting at t+1..t+2+Td-Dd
        g = zeros(numel(jj), 1);
        for t = 1:nT
          g = g + any(e(:, t+1 : t+2+P.Td-Dd), 2);
        end
        G(u, jj) = g / nT; G(jj, u) = g / nT;
      end
      off = ~eye(P.U);
      ss = stat & stat.'; ww = ~stat & ~stat.'; sw = xor(stat, stat.');
      gSS = mean(G(ss & off)); gWW = mean(G(ww & off)); gSW = mean(G(sw));
      gbar = mean(G(off));
      pooled = sum(p .* (q + (1 - q) .* (1 - (1 - gbar * q).^(P.U - 1))));
      nS = sum(stat); nW = P.U - nS;
      pS = sum(p .* (q + (1 - q) .* (1 - (1 - gSS*q).^(nS-1) .* (1 - gSW*q).^nW)));
      pW = sum(p .* (q + (1 - q) .* (1 - (1 - gSW*q).^nS .* (1 - gWW*q).^(nW-1))));
      typed = (nS * pS + nW * pW) / P.U;
      pr = zeros(P.U, 1);
      for u = 1:P.U
        gu = G(u, [1:u-1, u+1:P.U]);
        miss = exp(sum(log(1 - q * gu), 2));      % N x 1: no peer delivers file f
        pr(u) = sum(p .* (q + (1 - q) .* (1 - miss)));
      end
      pair = mean(pr);
      rows = [rows; v, s, Dd, a.d2d(k), pooled, typed, pair, gSS, gSW, gWW]; %#ok<AGROW>
    end
    fprintf('d2d hetero v=%g s=%d done\n', v, s); fflush(stdout);
  end
end
save('-v7', fullfile(P.outdir, 'revision', 'd2d_hetero.mat'), 'rows', 'P');
end

function q = inclusion_prob(p, c, reps)
set_seed(1); cnt = zeros(size(p));
for r = 1:reps
  w = p;
  for k = 1:c
    f = find(cumsum(w)/sum(w) >= rand, 1, 'first'); cnt(f) = cnt(f) + 1; w(f) = 0;
  end
end
q = cnt / reps;
end
