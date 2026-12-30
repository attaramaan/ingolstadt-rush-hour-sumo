"""Builds the summary tables in this folder from the raw results.
Usage: python make_summary.py   (run inside the results folder)"""
import csv, os, statistics as S
os.chdir(os.path.dirname(os.path.abspath(__file__)))
T = 2.776   # t-value, 95 % interval, 5 seeds
def ci(d): return T * S.stdev(d) / len(d) ** .5
GS = {k: list(csv.DictReader(open(f'raw_goethe_schiller_{k.lower()}.csv'))) for k in ('ACC', 'CACC')}
A9 = list(csv.DictReader(open('raw_a9_thi.csv')))
SH = [0, 10, 25, 50, 75, 100]

def row(vals, base, nd=2):
    d = [v - b for v, b in zip(vals, base)]; B = S.mean(base)
    meas = 'yes' if len(d) > 1 and any(d) and abs(S.mean(d)) > ci(d) else 'no'
    return [round(S.mean(vals), nd), round(100 * S.mean(d) / B, 1), round(100 * ci(d) / B, 1) if any(d) else 0, meas]

# Goethe-Schiller
out = [['av_type', 'period', 'share_%', 'delay_s', 'delay_change_%', 'delay_ci95_%', 'delay_measurable', 'stops', 'stops_change_%', 'stops_ci95_%', 'stops_measurable', 'teleports_per_run']]
for k, R in GS.items():
    for p in dict.fromkeys(r['period'] for r in R):
        get = lambda s, m: [float(r[m]) for r in sorted((r for r in R if r['period'] == p and int(r['share']) == s), key=lambda r: r['seed'])]
        for s in SH:
            out.append([k, p, s] + row(get(s, 'delay'), get(0, 'delay')) + row(get(s, 'stops'), get(0, 'stops'), 3) + [S.mean(get(s, 'teleports'))])
csv.writer(open('summary_goethe_schiller.csv', 'w', newline='')).writerows(out)

# A9-THI (per direction, plus both directions averaged)
def a9(k, p, s, m, w):
    t = 'ACC' if s == 0 else k; v = {}
    for r in A9:
        if r['type'] == t and r['period'] == p and int(r['share']) == s and (w == 'Both' or r['direction'] == w) and r[m] != '':
            v.setdefault(int(r['seed']), []).append(float(r[m]))
    return [S.mean(v[x]) for x in sorted(v)]
out = [['av_type', 'period', 'direction', 'share_%', 'travel_min', 'travel_change_%', 'travel_ci95_%', 'travel_measurable', 'delay_s', 'delay_change_%', 'delay_ci95_%', 'delay_measurable',
        'stops', 'stops_change_%', 'stops_ci95_%', 'stops_measurable', 'ev_kwh_per_100km', 'ev_change_%', 'ev_ci95_%', 'ev_measurable', 'co2_g_per_km', 'co2_change_%', 'co2_ci95_%', 'co2_measurable', 'test_cars_not_finished']]
for k in ('ACC', 'CACC'):
    for p in dict.fromkeys(r['period'] for r in A9):
        for w in ('A9 to THI', 'THI to A9', 'Both'):
            for s in SH:
                line = [k, p, w, s]
                for m, nd in (('travel_min', 2), ('delay', 1), ('stops', 2), ('ev_kwh100', 2), ('co2_gkm', 1)):
                    line += row(a9(k, p, s, m, w), a9(k, p, 0, m, w), nd)
                rr = [r for r in A9 if r['type'] == ('ACC' if s == 0 else k) and r['period'] == p and int(r['share']) == s and w in ('Both', r['direction'])]
                line.append(sum(int(r['test_cars']) - int(r['finished']) for r in rr))
                out.append(line)
csv.writer(open('summary_a9_thi.csv', 'w', newline='')).writerows(out)

# Comparison: change in delay, same AV type, same hour
out = [['av_type', 'period', 'share_%', 'goethe_schiller_delay_change_%', 'goethe_schiller_ci95_%', 'a9_thi_delay_change_%', 'a9_thi_ci95_%', 'a9_to_thi_travel_min']]
for k in ('ACC', 'CACC'):
    for p in ('Midday (12-13h)', 'Rush hour (16-17h)'):
        g = lambda s: [float(r['delay']) for r in sorted((r for r in GS[k] if r['period'] == p and int(r['share']) == s), key=lambda r: r['seed'])]
        for s in SH:
            out.append([k, p, s] + row(g(s), g(0))[1:3] + row(a9(k, p, s, 'delay', 'Both'), a9(k, p, 0, 'delay', 'Both'))[1:3] + [round(S.mean(a9(k, p, s, 'travel_min', 'A9 to THI')), 2)])
csv.writer(open('comparison_goethe_schiller_vs_a9_thi.csv', 'w', newline='')).writerows(out)
print('Saved summary_goethe_schiller.csv, summary_a9_thi.csv, comparison_goethe_schiller_vs_a9_thi.csv')
