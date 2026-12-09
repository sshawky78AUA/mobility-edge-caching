function P = bench_config(varargin)
% BENCH_CONFIG  Parameters of the unified mobility benchmark (Paper B, Sec. 6).
% All lengths in meters, times in seconds (one simulation slot = 1 s).
%
%   P = bench_config()                    paper settings, results in results/
%   P = bench_config('quick')             small run (about 2-3 minutes) in results/quick
%   P = bench_config('U', 400, 'Ds', 20, 'outdir', 'results/U400_Ds20')
%                                         any field below can be overridden by name
%
% Pass P to run_all(P) or to the individual scripts. Use a new outdir for every
% parameter set: the scripts skip runs whose result file already exists.

P.L        = 1000;          % side of the square area
P.U        = 200;           % number of users
P.Tsim     = 3600;          % simulated period in which requests arrive
P.Td       = 60;            % delivery deadline (window after a request)
P.Twarm    = 2000;          % warm-up discarded for every model
P.Tcw      = 3600;          % cache warm-up: requests in this period fill the LRU/LFU
                            % caches but are not counted (LFU keeps lifetime counts)
P.union_k  = 0;             % control: static users served by their k nearest SBSs (0 = off)

% Small cells: 5 x 5 grid of SBSs, nearest-SBS association
P.nSide    = 5;
P.nSBS     = P.nSide^2;
P.layout   = 'grid';        % 'grid' (5 x 5 SBS cells) or 'road' (RSUs on a ring road, model 'road')

% Content and caches
P.N        = 1000;          % library size
P.gamma    = 0.8;           % Zipf exponent
P.C        = 50;            % SBS cache size (files)
P.c        = 10;            % user (D2D) cache size (files)

% Requests
P.lambda   = 1/120;         % requests per user per second

% Delivery requirements
P.Ds       = 10;            % seconds of uninterrupted SBS association to deliver a file
P.Dd_list  = [2 5 10 20 30];     % seconds of uninterrupted D2D contact to deliver a file
P.rD2D     = 50;            % D2D range

% Sweeps
P.speeds   = [0.5 1 2 5 10 20];   % travel speed while moving (m/s)
P.seeds    = 1:10;
P.mix_static = 0.7;     % share of static users in the mixed population (run_mixed.m)
P.models   = {'static','randwalk','rwp','gaussmarkov','markovcell','manhattan','levy'};
P.names    = {'Static','Random walk','RWP','Gauss-Markov','Markov cell','Manhattan','Levy walk'};

P.trace_file = fullfile('results', 'trace', 'geolife_segments.mat');  % model 'trace'

% Output folder for all result files of this parameter set
P.outdir   = 'results';

% Model-specific parameters
P.rw_epoch    = 30;          % random walk: seconds per straight flight
P.rwp_pause   = 60;          % RWP: pause ~ U[0, rwp_pause]
P.gm_alpha    = 0.85;        % Gauss-Markov memory
P.gm_edge     = 50;          % Gauss-Markov: steer to center within this distance of an edge
P.mc_stay     = 0.3;         % Markov cell: probability of staying in the same cell
P.mh_block    = 100;         % Manhattan: street spacing
P.mh_offset   = 50;          % Manhattan: streets at mh_offset + k*mh_block, so no street
                             % runs along a cell edge (cell edges at multiples of L/nSide)
P.mh_straight = 0.5;         % Manhattan: probability of going straight
% Levy walk calibrated to the GPS walk traces of Rhee et al. (IEEE/ACM ToN 2011,
% tech. report TR-2007-28): CCDF exponents averaged over their five sites
% (flights 0.85, pauses 0.88), flight scale 10 m, truncation as in their 1 km x 1 km
% setting (flights 500 m, pauses 1000 s). Flights are flown at speed v.
P.levy_alpha  = 0.85;        % Levy: flight-length CCDF exponent
P.levy_beta   = 0.88;        % Levy: pause-time CCDF exponent
P.levy_lmin   = 10;  P.levy_lmax = 500;
P.levy_pmin   = 1;   P.levy_pmax = 1000;

% Mobility-aware placement: subsampling step used to estimate the reach matrix
P.ma_step  = 10;
% Further placements evaluated next to MPC and the greedy placement of Eq. (3)
P.blend_beta = 0.5;          % blend: this share of every cache holds the MPC files
P.policies   = {'MPC','MA','LRU','LRU-serving','LFU','MA-blend','Prob'};

% Extra experiments run by run_all
P.mismatch_speeds = [1 5 10 20];    % mismatch table (10 m/s), walking-speed check, 5 and 20 m/s
P.mismatch_seeds  = 1:10;
P.mixed_speeds    = [1 2 5 10 20];   % Table VIII
P.mixed_seeds     = 1:5;
P.table_speeds    = [1 10];          % speeds reported in Table VI

% ---- overrides
args = varargin;
if ~isempty(args) && ischar(args{1}) && strcmpi(args{1}, 'quick')
  P.U = 100; P.Tsim = 1200; P.speeds = [1 5 20]; P.seeds = 1:2;
  P.mismatch_speeds = 20; P.mismatch_seeds = 1:2;
  P.mixed_speeds = [1 20]; P.mixed_seeds = 1:2; P.table_speeds = [1 20];
  P.outdir = fullfile('results', 'quick');
  args = args(2:end);
end
if mod(numel(args), 2) ~= 0, error('bench_config: use name/value pairs'); end
for k = 1:2:numel(args)
  if ~isfield(P, args{k}), error('bench_config: unknown parameter %s', args{k}); end
  P.(args{k}) = args{k+1};
end
P.nSBS = P.nSide^2;
if ~exist(P.outdir, 'dir'), [~, ~] = mkdir(P.outdir); end
end
