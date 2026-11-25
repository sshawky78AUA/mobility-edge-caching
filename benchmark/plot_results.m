function plot_results(P)
% PLOT_RESULTS  MATLAB version of the Section VI figures (same layout as
% plot_results.py, which rendered the figures in the paper). Run after
% collect_results(P). Writes fig_sbs_hit.pdf, fig_d2d.pdf and fig_predict.pdf
% to ../paper/figures/ for the paper settings, and to <P.outdir>/figures for
% any other parameter set (axes are then scaled to the data).
% Points are means over seeds; error bars are 95% confidence intervals.
if nargin < 1, P = bench_config(); end
S = load(fullfile(P.outdir, 'summary.mat')); A = S.A;
P.speeds = A.P.speeds; P.models = A.P.models; P.names = A.P.names;
v = P.speeds; nm = numel(P.models);
% fixed style per model, so a model keeps its color when others are left out
allm   = {'static','randwalk','rwp','gaussmarkov','markovcell','manhattan','levy'};
allcol = [138 138 133; 42 120 214; 235 104 52; 27 175 122; 237 161 0; 232 123 164; 98 80 214] / 255;
allmk  = {'none','o','s','^','d','v','p'};
idx = cellfun(@(m) find(strcmp(allm, m)), P.models);
col = allcol(idx, :); mk = allmk(idx); ls = repmat({'-'}, 1, nm);
ls(strcmp(P.models, 'static')) = {'--'};
mkp = mk; mkp(strcmp(mkp, 'none')) = {'o'};          % markers for the scatter panels
moving = find(~strcmp(P.models, 'static'));
names = P.names; names(strcmp(P.models, 'levy')) = {'L\''evy walk'};
paper = strcmp(P.outdir, 'results');           % paper settings: fixed axes as printed
if paper
  outdir = fullfile('..', 'paper', 'figures');
  if ~exist(outdir, 'dir'), outdir = fullfile('..', 'figures'); end
else
  outdir = fullfile(P.outdir, 'figures');
end
if ~exist(outdir, 'dir'), mkdir(outdir); end
mpc = mean(mean(A.eff(:,:,1)));

% Fig. 2: SBS caching
f = figure('Units', 'inches', 'Position', [1 1 7.16 2.4]);
panels = {A.eff(:,:,2), A.snap(:,:,2), A.eff(:,:,3)};
cis    = {A.eff_ci(:,:,2), A.t95 * A.snap_sd(:,:,2) / sqrt(numel(P.seeds)), A.eff_ci(:,:,3)};
ttl = {'(a) Mobility-aware, effective hit ratio', ...
       '(b) Mobility-aware, snapshot hit ratio', ...
       '(c) LRU, effective hit ratio'};
yl = {[0.405 0.535], [0.315 0.435], [0.04 0.26]};
for k = 1:3
  ax = subplot(1, 3, k); hold(ax, 'on');
  for mi = 1:nm
    h = errorbar(v, panels{k}(mi,:), cis{k}(mi,:));
    set(h, 'LineStyle', ls{mi}, 'Marker', mk{mi}, 'Color', col(mi,:), ...
        'MarkerFaceColor', col(mi,:), 'MarkerSize', 4, 'LineWidth', 1.2);
  end
  if k < 3 && max(max(A.eff(:,:,1))) - min(min(A.eff(:,:,1))) < 0.01   % MPC does not vary
    plot(ax, [0.4 25], [mpc mpc], ':', 'Color', [0.17 0.17 0.16], 'HandleVisibility', 'off');
    text(20, mpc, 'Most popular', 'FontSize', 7, 'HorizontalAlignment', 'right', ...
         'VerticalAlignment', 'bottom');
  end
  if paper, ylim(yl{k}); end
  style_axis(ax, v); title(ttl{k}, 'FontWeight', 'normal'); ylabel('Hit ratio');
end
add_legend(names);
save_pdf(f, fullfile(outdir, 'fig_sbs_hit.pdf'));

% Fig. 3: D2D offloading
f = figure('Units', 'inches', 'Position', [1 1 7.16 2.4]);
nD = numel(P.Dd_list); show = unique([1, ceil(nD/2), nD]);   % shortest, middle, longest
yl = {[0.14 0.50], [0.11 0.27], [0.07 0.19]};
for k = 1:numel(show)
  ax = subplot(1, 3, k); hold(ax, 'on');
  for mi = 1:nm
    h = errorbar(v, A.d2d(mi,:,show(k)), A.d2d_ci(mi,:,show(k)));
    set(h, 'LineStyle', ls{mi}, 'Marker', mk{mi}, 'Color', col(mi,:), ...
        'MarkerFaceColor', col(mi,:), 'MarkerSize', 4, 'LineWidth', 1.2);
  end
  if paper, ylim(yl{k}); end
  style_axis(ax, v); ylabel('D2D offloading ratio');
  title(sprintf('(%s) Transfer time D_d = %d s', char('a'+k-1), P.Dd_list(show(k))), 'FontWeight', 'normal');
end
add_legend(names);
save_pdf(f, fullfile(outdir, 'fig_d2d.pdf'));

% Fig. 4: the two predictors (former panels 2d and 3d)
f = figure('Units', 'inches', 'Position', [1 1 7.16 2.5]);
% (a) gain against reach
ax = subplot(1, 3, 1); hold(ax, 'on');
reach = A.stats(:,:,9); gain = 100 * (A.eff(:,:,2) ./ A.eff(:,:,1) - 1);
for mi = 1:nm
  plot(reach(mi,:), gain(mi,:), 'LineStyle', 'none', 'Marker', mkp{mi}, ...
       'Color', col(mi,:), 'MarkerFaceColor', col(mi,:), 'MarkerSize', 4);
end
fit = setdiff(moving, find(strcmp(P.models, 'rwp')));          % moving models except RWP
x = reach(fit,:) - 1; y = gain(fit,:);
kfit = sum(x(:) .* y(:)) / sum(x(:).^2);
xs = linspace(1, max(3.4, max(reach(:))), 50); plot(xs, kfit * (xs - 1), ':', 'Color', [0.17 0.17 0.16]);
text(0.04, 0.92, sprintf('Dotted: %.1f%% per additional SBS', kfit), 'Units', 'normalized', 'FontSize', 7);
if paper, xlim([0.95 3.4]); ylim([-1 27]); end
grid(ax, 'on'); box(ax, 'off');
xlabel('Reach: SBSs usable within the deadline (mean)'); ylabel('Gain (%)');
title('(a) MA gain against reach', 'FontWeight', 'normal');
% (b) LRU effective hit ratio against P(stay >= Ds in the first cell)
ax = subplot(1, 3, 2); hold(ax, 'on');
pst = A.stats(:,:,8);
for mi = 1:nm
  plot(pst(mi,:), A.eff(mi,:,3), 'LineStyle', 'none', 'Marker', mkp{mi}, ...
       'Color', col(mi,:), 'MarkerFaceColor', col(mi,:), 'MarkerSize', 4);
end
plot([0 1], mean(mean(A.snap(:,:,3))) * [0 1], 'k-');
if paper, xlim([0.2 1.02]); ylim([0.04 0.26]); end
grid(ax, 'on'); box(ax, 'off');
xlabel('P(stay \geq D_s in the first cell)'); ylabel('LRU effective hit ratio');
title('(b) LRU against P(stay \geq D_s)', 'FontWeight', 'normal');
% (c) every configuration against g(Dd), with the prediction of Eq. (5)
ax = subplot(1, 3, 3); hold(ax, 'on');
T = d2d_predict(P); R = T.rows;                    % model, speed, seed, Dd, g, pred, sim
[keys, ~, id] = unique(R(:, [1 2 4]), 'rows');
gm = accumarray(id, R(:,5), [], @mean); sm = accumarray(id, R(:,7), [], @mean);
for mi = 1:nm
  sel = keys(:,1) == mi;
  plot(gm(sel), sm(sel), 'LineStyle', 'none', 'Marker', mkp{mi}, 'Color', col(mi,:), ...
       'MarkerFaceColor', col(mi,:), 'MarkerSize', 3.5);
end
p = zipf_pmf(P.N, P.gamma); p = p(:);
gs = logspace(-3.3, -0.7, 80); q = inclusion_prob_local(p, P.c);
plot(gs, arrayfun(@(g) sum(p .* (q + (1 - q) .* (1 - (1 - g*q).^(P.U - 1)))), gs), 'k-', 'LineWidth', 1);
set(ax, 'XScale', 'log'); if paper, xlim([5e-4 0.2]); ylim([0.07 0.52]); end
grid(ax, 'on'); box(ax, 'off');
xlabel('Usable-contact probability per pair, g(D_d)'); ylabel('D2D offloading ratio');
title('(c) D2D offloading against g(D_d)', 'FontWeight', 'normal');
add_legend(names);
save_pdf(f, fullfile(outdir, 'fig_predict.pdf'));
fprintf('figures written to %s\n', outdir);
end

function add_legend(names)
lg = legend(names, 'Orientation', 'horizontal', 'Box', 'off');
try, set(lg, 'Location', 'southoutside'); catch, end
end

function save_pdf(f, fn)
% exportgraphics in MATLAB R2020a and later; print otherwise (and in Octave)
if exist('exportgraphics', 'file') == 2 || exist('exportgraphics', 'builtin')
  exportgraphics(f, fn, 'ContentType', 'vector');
else
  set(f, 'PaperUnits', 'inches', 'PaperPosition', [0 0 get(f, 'Position') * [0 0 1 0; 0 0 0 1]']);
  print(f, fn, '-dpdf');
end
close(f);
end

function q = inclusion_prob_local(p, c)
set_seed(1); reps = 40000; cnt = zeros(size(p));
for r = 1:reps
  w = p;
  for k = 1:c
    f = find(cumsum(w)/sum(w) >= rand, 1, 'first'); cnt(f) = cnt(f) + 1; w(f) = 0;
  end
end
q = cnt / reps;
end

function style_axis(ax, v)
set(ax, 'XScale', 'log', 'XTick', v, 'XTickLabel', arrayfun(@(x) sprintf('%g', x), v, 'UniformOutput', false), ...
    'XMinorTick', 'off', 'FontSize', 8);
xlim(ax, [0.4 25]); grid(ax, 'on'); box(ax, 'off');
xlabel(ax, 'Travel speed v (m/s)');
end
