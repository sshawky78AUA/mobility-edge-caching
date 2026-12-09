function out = eval_requests(X, Y, S, R, Xmpc, Xma, Yd2d, P, Xextra)
% EVAL_REQUESTS  Serve every request under each policy and return hit metrics.
%   Snapshot hit   : file cached at the SBS serving the user at request time.
%   Effective hit  : file delivered from an SBS cache, i.e. the user stays with
%                    some SBS caching the file for P.Ds consecutive seconds
%                    within P.Td seconds of the request (a handover interrupts
%                    the transfer). Every policy is judged by this same rule.
%   Delay          : seconds from the request until a cache delivery completes
%                    (averaged over effective hits).
%   D2D offloading : file in the user's own cache, or a user caching it stays
%                    within P.rD2D for Dd consecutive seconds within P.Td.
% Policies, in this order (P.policies):
%   1 MPC          most popular files in every cache
%   2 MA           greedy mobility-aware placement of Eq. (3)
%   3 LRU          reactive LRU cache at every SBS, updated by the requests it
%                  receives; delivery from any SBS reached before the deadline
%   4 LRU-serving  the same caches, but delivery only from the serving SBS
%   5 LFU          reactive LFU cache at every SBS (request counts seen at that
%                  SBS); delivery from any SBS reached before the deadline
%   6.. Xextra     further static placements (cell array), e.g. the blend of MA
%                  with MPC and the probabilistic placement
if nargin < 9, Xextra = {}; end
SP = [{Xmpc, Xma}, Xextra(:).'];              % static placements
nS = numel(SP); nP = nS + 3;                   % + LRU, LRU-serving, LFU
col = [1, 2, 6:(5 + numel(Xextra))];           % output column of each static placement
K  = size(R, 1);
nD = numel(P.Dd_list);
snap = zeros(K, nP); eff = zeros(K, nP); dly = nan(K, nP);
acc = zeros(K, nP); dacc = nan(K, nP);       % accumulating-progress rule
kr = zeros(K, 1);                              % per-request reach: SBSs with a stay >= Ds
d2d = zeros(K, nD); own = zeros(K, 1);
lruF = zeros(P.nSBS, P.C); lruT = zeros(P.nSBS, P.C);
lfuF = zeros(P.nSBS, P.C); lfuN = zeros(P.nSBS, P.N);
Tcw = 0; if isfield(P, 'Tcw_used'), Tcw = P.Tcw_used; end
uk = 0; if isfield(P, 'union_k'), uk = P.union_k; end
if uk > 0                                      % k nearest SBSs of every SBS cell
  w = P.L / P.nSide; [ci, cj] = meshgrid(1:P.nSide); cx = (ci(:)-0.5)*w; cy = (cj(:)-0.5)*w;
  near = zeros(P.nSBS, uk);
  for b = 1:P.nSBS
    [~, o] = sort((cx - cx(b)).^2 + (cy - cy(b)).^2 + 1e-9*(1:P.nSBS)'); near(b,:) = o(1:uk)';
  end
end
measured = R(:,2) >= Tcw;
for k = 1:K
  u = R(k,1); t = R(k,2); f = R(k,3);
  win = t+1 : t+1+P.Td;
  s = S(u, win);
  [vals, lens] = run_lengths(s);
  long = lens(:).' >= P.Ds;
  if uk > 0 && numel(vals) == 1                % static user: any of its k nearest SBSs
    vals = near(vals, :); long = true(1, uk); lens = repmat(lens, 1, uk);
  end
  if ~measured(k)                              % cache warm-up: update LRU/LFU only
    b = s(1);
    j = find(lruF(b,:) == f, 1);
    if isempty(j), [~, j] = min(lruT(b,:)); lruF(b,j) = f; end
    lruT(b,j) = k;
    lfuN(b, f) = lfuN(b, f) + 1;
    if ~any(lfuF(b,:) == f)
      cnt = zeros(1, P.C) - 1; full = lfuF(b,:) > 0;
      cnt(full) = lfuN(b, lfuF(b, full)); [m, j] = min(cnt);
      if lfuN(b, f) > m, lfuF(b, j) = f; end
    end
    continue
  end
  start = [0, cumsum(lens(1:end-1))];          % seconds from the request to each stay
  if uk > 0 && numel(unique(s)) == 1, start = zeros(1, numel(vals)); end
  vals = vals(:).'; lens = lens(:).';
  kr(k) = numel(unique(vals(long)));
  % static placements
  for i = 1:nS
    has = SP{i}(vals, f).';
    hit = long & has;
    snap(k, col(i)) = SP{i}(s(1), f);
    if any(hit)
      eff(k, col(i)) = 1; dly(k, col(i)) = start(find(hit, 1)) + P.Ds;
    end
    [acc(k, col(i)), dacc(k, col(i))] = accum_hit(has, start, lens, P.Ds);
  end
  % reactive caches: look up the state at request time, then update the serving SBS
  b = s(1);
  inLRU = any(lruF(vals, :) == f, 2).';
  inLFU = any(lfuF(vals, :) == f, 2).';
  snap(k, [3 4]) = inLRU(1); snap(k, 5) = inLFU(1);
  hit = long & inLRU;
  if any(hit), eff(k, 3) = 1; dly(k, 3) = start(find(hit, 1)) + P.Ds; end
  if inLRU(1) && long(1), eff(k, 4) = 1; dly(k, 4) = P.Ds; end
  hit = long & inLFU;
  if any(hit), eff(k, 5) = 1; dly(k, 5) = start(find(hit, 1)) + P.Ds; end
  [acc(k, 3), dacc(k, 3)] = accum_hit(inLRU, start, lens, P.Ds);
  if inLRU(1), acc(k, 4) = lens(1) >= P.Ds; if acc(k, 4), dacc(k, 4) = P.Ds; end, end
  [acc(k, 5), dacc(k, 5)] = accum_hit(inLFU, start, lens, P.Ds);
  j = find(lruF(b,:) == f, 1);
  if isempty(j), [~, j] = min(lruT(b,:)); lruF(b,j) = f; end
  lruT(b,j) = k;
  lfuN(b, f) = lfuN(b, f) + 1;
  if ~any(lfuF(b,:) == f)
    cnt = zeros(1, P.C) - 1;                   % empty slots count as -1
    full = lfuF(b,:) > 0;
    cnt(full) = lfuN(b, lfuF(b, full));
    [m, j] = min(cnt);
    if lfuN(b, f) > m, lfuF(b, j) = f; end
  end
  % D2D
  if Yd2d(u, f)
    d2d(k,:) = 1; own(k) = 1;
  else
    J = find(Yd2d(:, f)); J(J == u) = [];
    if ~isempty(J)
      dx = X(J, win) - repmat(X(u, win), numel(J), 1);
      dy = Y(J, win) - repmat(Y(u, win), numel(J), 1);
      cnt = double(dx.^2 + dy.^2 <= P.rD2D^2);
      for i = 1:nD
        Dd = P.Dd_list(i);
        d2d(k,i) = any(any(conv2(cnt, ones(1, Dd), 'valid') >= Dd - 0.5));
      end
    end
  end
end
snap = snap(measured, :); eff = eff(measured, :); dly = dly(measured, :);
acc = acc(measured, :); dacc = dacc(measured, :); kr = kr(measured);
d2d = d2d(measured, :); own = own(measured); K = sum(measured);
out.snap  = mean(snap, 1);
out.eff   = mean(eff, 1);
out.delay = zeros(1, nP);
for i = 1:nP
  d = dly(~isnan(dly(:, i)), i);
  if isempty(d), out.delay(i) = NaN; else, out.delay(i) = mean(d); end
end
out.d2d   = mean(d2d, 1);    % one entry per Dd
out.d2d_own = mean(own);     % share of requests served from the user's own cache
out.K     = K;
% per-request completion times (seconds after the request, -1 = no cache delivery)
% under the strict rule (tc) and the accumulating rule (tc_acc), and the
% per-request reach; int8 keeps one run's table near 50 kB
tc = dly; tc(isnan(tc)) = -1; out.tc = int8(tc);
ta = dacc; ta(isnan(ta)) = -1; out.tc_acc = int8(ta);
out.eff_acc = mean(acc, 1);
out.kr = int8(kr);
% per-user totals over measured requests (for user-level bootstrap intervals)
um = R(measured, 1);
out.user_K   = accumarray(um, 1, [P.U 1]).';
out.user_eff = zeros(P.U, nP);
for i = 1:nP, out.user_eff(:, i) = accumarray(um, eff(:, i), [P.U 1]); end
end

function [h, d] = accum_hit(has, start, lens, Ds)
% Accumulating-progress rule: the transfer resumes after a handover, so the
% file is delivered once the user has spent Ds seconds in total, within the
% window, with SBSs that cache it. d is the completion time after the request.
h = 0; d = NaN; got = 0;
for j = find(has)
  if got + lens(j) >= Ds
    h = 1; d = start(j) + (Ds - got); return;
  end
  got = got + lens(j);
end
end
