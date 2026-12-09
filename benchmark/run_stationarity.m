% RUN_STATIONARITY  Mobility statistics of every moving model hour by hour over three
% hours (hour 1 starts after P.Twarm). Writes results/revision/stationarity.csv.
% Stats of each moving model per hour over three hours (hour 1 starts after P.Twarm).
% Run from the benchmark folder.
P = bench_config();
P3 = P; P3.Tsim = 3*3600;
mods = P.models(2:end); out = {};
for mi = 1:numel(mods)
  for v = [1 10]
    for s = 1:3
      [X, Y] = gen_mobility(mods{mi}, v, P3, s); S = sbs_assoc(X, Y, P3);
      for h = 1:3
        c = (h-1)*3600 + (1:3600);
        st = mobility_stats(X(:,c), Y(:,c), S(:,c), P, s);
        out(end+1,:) = {mods{mi}, v, s, h, st.mean_speed, st.mean_sojourn_all, st.handovers_per_hour, st.mean_reach, st.mean_contact};
      end
    end
    fprintf('%s v=%g done\n', mods{mi}, v); fflush(stdout);
  end
end
fid = fopen('results/revision/stationarity.csv','w');
fprintf(fid,'model,v,seed,hour,speed,sojourn,handovers,reach,contact\n');
for i=1:size(out,1), fprintf(fid,'%s,%g,%d,%d,%g,%g,%g,%g,%g\n', out{i,:}); end
fclose(fid);
