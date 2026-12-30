"""STEP 3: draw the figures from results.csv.   Usage: python 3_plot.py"""
import csv, os, statistics as S
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
R = list(csv.DictReader(open('results.csv')))
periods = list(dict.fromkeys(r['period'] for r in R)); shares = sorted({int(r['share']) for r in R})
for metric, label in [('delay', 'Delay (s per car)'), ('stops', 'Stops per car')]:
    fig, ax = plt.subplots(1, len(periods), figsize=(10, 3.6), sharey=True, squeeze=False)
    for a, p in zip(ax[0], periods):
        v = [[float(r[metric]) for r in R if r['period'] == p and int(r['share']) == s] for s in shares]
        a.errorbar(shares, [S.mean(x) for x in v], yerr=[S.stdev(x) if len(x) > 1 else 0 for x in v], color='#2a78d6', marker='o', lw=2, capsize=3)
        a.set_title(p, loc='left', fontsize=11); a.set_xlabel('Share of self-driving cars (%)'); a.grid(axis='y', color='#e6e6e6')
        a.spines[['top', 'right']].set_visible(False)
    ax[0][0].set_ylabel(label); ax[0][0].set_ylim(bottom=0)
    fig.tight_layout(); fig.savefig(f'plot_{metric}.png', dpi=200); print('Saved', os.path.abspath(f'plot_{metric}.png'))
