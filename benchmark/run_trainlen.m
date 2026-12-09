function rows = run_trainlen(speeds, seeds, P)
% RUN_TRAINLEN  How much does the mobility-aware placement lose when W and pi
% are estimated from a short history instead of the one-hour training run?
% Sources of W, each tested on the main sweep's measured hour (same paths,
% requests and warm-up as run_one):
%   1 independent run, 10 min      2 independent run, 1 h (the paper's setting)
%   3 independent run, 6 h         4 the same users' previous hour (the
%                                    warm-up hour of the test paths)
% Columns: model, v, seed, MPC, MA(10 min), MA(1 h), MA(6 h), MA(own past hour).
if nargin < 3, P = bench_config(); end
if nargin < 1 || isempty(speeds), speeds = [10 20]; end
if nargin < 2 || isempty(seeds), seeds = 1:5; end
p = zipf_pmf(P.N, P.gamma);
Xmpc = repmat((1:P.N) <= P.C, P.nSBS, 1);
noD2D = false(P.U, P.N);
rows = [];
for mi = 2:numel(P.models)
  for v = speeds
    for s = seeds
      Pe = P; Pe.Tsim = P.Tsim + P.Tcw; Pe.Tcw_used = P.Tcw;
      [X, Y] = gen_mobility(P.models{mi}, v, Pe, s);
      S = sbs_assoc(X, Y, P);
      R = gen_requests(Pe, s);
      Xs = {};
      for Ttr = [600 3600 21600]
        Pt = P; Pt.Tsim = Ttr;
        [Xt, Yt] = gen_mobility(P.models{mi}, v, Pt, 1000 + s);
        [W, piB] = estimate_reach(sbs_assoc(Xt, Yt, Pt), Pt);
        Xs{end+1} = place_mobility_aware(W, piB, p, P); %#ok<AGROW>
      end
      Ph = P; Ph.Tsim = P.Tcw - P.Td - 1;          % the users' own previous hour
      [W, piB] = estimate_reach(S(:, 1:P.Tcw), Ph);
      Xs{end+1} = place_mobility_aware(W, piB, p, P);
      out = eval_requests(X, Y, S, R, Xmpc, Xs{1}, noD2D, Pe, Xs(2:end));
      % eval columns: 1 MPC, 2 MA(10 min), 3-5 reactive, 6.. extra placements
      rows = [rows; mi, v, s, out.eff([1 2 6 7 8])]; %#ok<AGROW>
      fprintf('trainlen %s v=%g s=%d: %s\n', P.models{mi}, v, s, sprintf('%.3f ', out.eff([1 2 6 7 8])));
      fflush(stdout);
    end
  end
end
save('-v7', fullfile(P.outdir, 'revision', 'trainlen.mat'), 'rows', 'P');
end
