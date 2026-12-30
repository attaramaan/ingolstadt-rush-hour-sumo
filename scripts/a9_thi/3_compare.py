"""STEP 3: plots for A9 <-> THI, and the comparison with Goethe-Schiller.
Needs results.csv here, and results_acc.csv + results_cacc.csv in the goethe_schiller folder next to this one.
Usage: python 3_compare.py"""
import csv, os, statistics as S
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
GS = os.path.join('..', 'goethe_schiller'); COL = {'ACC': '#2a78d6', 'CACC': '#eb6834'}; MK = {'ACC': 'o', 'CACC': 's'}
NAME = {'ACC': 'Cautious (ACC)', 'CACC': 'Cooperative (CACC)'}; T95 = {2: 12.71, 3: 4.303, 4: 3.182, 5: 2.776}
R = list(csv.DictReader(open('results.csv')))
periods = list(dict.fromkeys(r['period'] for r in R)); shares = sorted({int(r['share']) for r in R}); ways = list(dict.fromkeys(r['direction'] for r in R))
ci = lambda v: T95.get(len(v), 2.0) * S.stdev(v) / len(v) ** .5 if len(v) > 1 else 0
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})

def a9(kind, period, share, metric, way=None):
    """one value per seed; without 'way' the average of both directions"""
    out = {}
    for r in R:
        if r['type'] == ('ACC' if share == 0 else kind) and r['period'] == period and int(r['share']) == share and way in (None, r['direction']) and r[metric] != '':
            out.setdefault(r['seed'], []).append(float(r[metric]))
    return {k: S.mean(v) for k, v in out.items()}
def line(a, xs, vals, **kw):
    ok = [(x, v) for x, v in zip(xs, vals) if v]
    a.errorbar([x for x, _ in ok], [S.mean(v) for _, v in ok], yerr=[ci(v) for _, v in ok], ms=6, lw=2, capsize=3, elinewidth=1, **kw)
def tidy(a):
    a.set_xticks([0, 25, 50, 75, 100]); a.grid(axis='y', color='#e6e6e6'); a.set_axisbelow(True)
def save(fig, name, note, legend_ax):
    h, l = legend_ax.get_legend_handles_labels(); fig.legend(h, l, loc='upper left', ncol=4, frameon=False)
    fig.text(.01, .008, note + ' Bars show the 95% confidence interval.', fontsize=8, color='#555')
    fig.tight_layout(rect=(0, .03, 1, .94)); fig.savefig(name, dpi=300); plt.close(fig); print('Saved', os.path.abspath(name))
change = lambda v, b: [100 * (v[k] - b[k]) / S.mean(b.values()) for k in v if k in b]

# 1) travel time
fig, ax = plt.subplots(2, len(periods), figsize=(10, 6.2), squeeze=False)
for i, w in enumerate(ways):
    for a, p in zip(ax[i], periods):
        for k in COL: line(a, shares, [list(a9(k, p, s, 'travel_min', w).values()) for s in shares], color=COL[k], marker=MK[k], label=NAME[k])
        a.set_title(f'{w}, {p}', loc='left', fontsize=10); a.set_ylim(bottom=0); tidy(a)
    ax[i][0].set_ylabel('Travel time (min)')
for a in ax[1]: a.set_xlabel('Share of self-driving cars (%)')
save(fig, 'a9_travel_time.png', 'Note the different vertical scales.', ax[0][0])

# 2) energy in rush hour
last = periods[-1]; fig, ax = plt.subplots(1, 2, figsize=(8, 3.8))
for a, m, t in [(ax[0], 'ev_kwh100', 'Electric cars: kWh per 100 km'), (ax[1], 'co2_gkm', 'Petrol cars: g CO$_2$ per km')]:
    for k in COL: line(a, shares, [list(a9(k, last, s, m).values()) for s in shares], color=COL[k], marker=MK[k], label=NAME[k])
    a.set_title(t, loc='left', fontsize=10); a.set_ylim(bottom=0); a.set_xlabel('Share of self-driving cars (%)'); tidy(a)
save(fig, 'a9_energy.png', last + ', both directions.', ax[0])

# 3) comparison with Goethe-Schiller (hours that exist in both)
G = {}
for k in COL:
    f = os.path.join(GS, f'results_{k.lower()}.csv')
    if os.path.exists(f): G[k] = list(csv.DictReader(open(f)))
if len(G) < 2: print('\nNo comparison yet: results_acc.csv and results_cacc.csv are missing in goethe_schiller.')
else:
    if any(r['period'].startswith('Rush') and r['share'] == '100' and r['seed'] == '1' and float(r['delay']) == 104.5 for r in G['CACC']):
        print('\n*** WARNING: the Goethe-Schiller results are still the OLD ones, without the yellow-light fix. Rerun them before using this comparison. ***')
    gs = lambda k, p, s: {r['seed']: float(r['delay']) for r in G[k] if r['period'] == p and int(r['share']) == s}
    both = [p for p in periods if gs('ACC', p, 0)]
    fig, ax = plt.subplots(2, len(both), figsize=(9, 6.2), squeeze=False)
    print(f"\nChange in delay compared with 0% self-driving cars\n{'':20}{'':6}{'share':>6}{'Goethe-Schiller':>18}{'A9-THI':>10}")
    for i, k in enumerate(COL):
        for a, p in zip(ax[i], both):
            g = [change(gs(k, p, s), gs(k, p, 0)) for s in shares]; n = [change(a9(k, p, s, 'delay'), a9(k, p, 0, 'delay')) for s in shares]
            line(a, shares, g, color='#555', marker='D', label='Goethe-Schiller intersection'); line(a, shares, n, color='#1b9e77', marker='^', label='A9-THI commute')
            a.axhline(0, color='#999', lw=1); a.set_title(f'{NAME[k]}, {p}', loc='left', fontsize=10); tidy(a)
            for s, x, y in zip(shares, g, n):
                if s and x and y: print(f'{p:20}{k:6}{s:>5}%{S.mean(x):>+17.1f}%{S.mean(y):>+9.1f}%')
        ax[i][0].set_ylabel('Change in delay (%)')
    for a in ax[1]: a.set_xlabel('Share of self-driving cars (%)')
    save(fig, 'compare_gs_a9.png', 'Note the different vertical scales.', ax[0][0])
print('\nTest cars that did not finish:', sum(int(r['test_cars']) - int(r['finished']) for r in R), 'of', sum(int(r['test_cars']) for r in R))
