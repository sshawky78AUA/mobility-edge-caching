function spatial_check(P)
% SPATIAL_CHECK  Share of user-time near the edges and at the center of the
% area, for the Gauss-Markov, RWP and random walk models (seed 1). Used in
% Section 6 to explain the Gauss-Markov and RWP contact results.
if nargin < 1, P = bench_config(); end
L = P.L; b = 0.05 * L; c = 0.15 * L;
for v = [2 20]
  for m = {'gaussmarkov', 'rwp', 'randwalk', 'levy', 'markovcell', 'manhattan'}
    [X, Y] = gen_mobility(m{1}, v, P, 1);
    x = X(:, 1:P.Tsim); y = Y(:, 1:P.Tsim);
    edge = mean(x(:) < b | x(:) > L - b | y(:) < b | y(:) > L - b);
    cen  = mean(abs(x(:) - L/2) < c & abs(y(:) - L/2) < c);
    fprintf('%-12s v=%2d  border strip 50 m: %.3f (area 0.19)  central 300 m square: %.3f (area 0.09)\n', ...
            m{1}, v, edge, cen);
  end
end
end
