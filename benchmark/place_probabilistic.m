function Xc = place_probabilistic(W, piB, p, P, seed)
% PLACE_PROBABILISTIC  Mobility-aware probabilistic placement that uses one
% statistic, the mean reach k (SBSs a user can be served by before the
% deadline). Every SBS caches file f independently with probability q_f, where
%   q = argmax sum_f p_f [1 - (1 - q_f)^k]  subject to  sum_f q_f = C, 0 <= q_f <= 1,
% the hit probability when a user reaches k independent caches. The optimum is
% q_f = min(1, max(0, 1 - (lambda / (k p_f))^(1/(k-1)))), with lambda set by
% bisection. Each SBS then holds exactly C files, drawn with the systematic
% scheme of Blaszczyszyn and Giovanidis (ICC 2015).
B = P.nSBS; N = P.N; C = P.C;
p = p(:).';
k = sum(piB(:) .* sum(W, 2));                 % mean reach
if k <= 1 + 1e-6
  q = double((1:N) <= C);                     % no reach beyond one cell: MPC
else
  qf = @(lam) min(1, max(0, 1 - (lam ./ (k * p)).^(1 / (k - 1))));
  lo = 0; hi = k * max(p);
  for it = 1:100
    mid = (lo + hi) / 2;
    if sum(qf(mid)) > C, lo = mid; else, hi = mid; end
  end
  q = qf((lo + hi) / 2);
  q = q * C / sum(q);                         % remove the bisection residue
  q = min(q, 1);
end
cs = [0, cumsum(q)];
set_seed(seed);
Xc = false(B, N);
for b = 1:B
  pts = rand + (0:C-1);
  pts = min(pts, cs(end) - 1e-9);
  for x = pts
    f = find(cs(2:end) > x, 1, 'first');
    Xc(b, f) = true;
  end
end
end
