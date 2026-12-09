function rows = run_rules(DsList, speeds, seeds, P)
% RUN_RULES  Strict against accumulating delivery for other transfer times.
% D_s = file size / rate, so changing D_s stands for a larger or smaller file.
% For every D_s the placement is retrained (W counts stays of at least D_s)
% and both delivery rules are evaluated on the same requests.
% Columns: model, v, seed, Ds, MPC, MA (strict), MPC, MA (accumulating),
%          mean delay of MPC and MA hits (strict), mean reach per request.
if nargin < 4, P = bench_config(); end
if nargin < 1 || isempty(DsList), DsList = [5 20]; end
if nargin < 2 || isempty(speeds), speeds = [5 10 20]; end
if nargin < 3 || isempty(seeds), seeds = 1:5; end
p = zipf_pmf(P.N, P.gamma);
Xmpc = repmat((1:P.N) <= P.C, P.nSBS, 1);
noD2D = false(P.U, P.N);
rows = [];
for Ds = DsList
  Pd = P; Pd.Ds = Ds;
  for mi = 2:numel(P.models)
    for v = speeds
      for s = seeds
        [Xt, Yt] = gen_mobility(P.models{mi}, v, Pd, 1000 + s);
        [W, piB] = estimate_reach(sbs_assoc(Xt, Yt, Pd), Pd);
        Xma = place_mobility_aware(W, piB, p, Pd);
        Pe = Pd; Pe.Tsim = P.Tsim + P.Tcw; Pe.Tcw_used = P.Tcw;
        [X, Y] = gen_mobility(P.models{mi}, v, Pe, s);
        S = sbs_assoc(X, Y, P);
        R = gen_requests(Pe, s);
        out = eval_requests(X, Y, S, R, Xmpc, Xma, noD2D, Pe);
        rows = [rows; mi, v, s, Ds, out.eff(1:2), out.eff_acc(1:2), out.delay(1:2), mean(double(out.kr))]; %#ok<AGROW>
        fprintf('rules Ds=%g %s v=%g s=%d: strict %.3f %.3f accum %.3f %.3f\n', Ds, P.models{mi}, v, s, ...
                out.eff(1:2), out.eff_acc(1:2)); fflush(stdout);
      end
    end
  end
end
save('-v7', fullfile(P.outdir, 'revision', 'rules.mat'), 'rows', 'P');
end
