function merge_mismatch(v, P)
% MERGE_MISMATCH  Combine the part files written by run_mismatch(v, seeds, P).
if nargin < 1, v = 10; end
if nargin < 2, P = bench_config(); end
f = dir(fullfile(P.outdir, sprintf('mismatch_v%g_part*.mat', v)));
H = []; Hmpc = []; seeds = [];
for k = 1:numel(f)
  r = load(fullfile(P.outdir, f(k).name));
  H = cat(3, H, r.H); Hmpc = [Hmpc, r.Hmpc]; seeds = [seeds, r.P.seeds]; %#ok<AGROW>
end
[~, o] = sort(seeds); H = H(:,:,o); Hmpc = Hmpc(:,o);
P.seeds = sort(seeds);
save('-v7', fullfile(P.outdir, sprintf('mismatch_v%g.mat', v)), 'H', 'Hmpc', 'P');
end
