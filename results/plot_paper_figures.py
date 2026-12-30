"""Draws the four result charts of the paper from the raw results in this folder.
Usage: python plot_paper_figures.py      (needs numpy, pandas and matplotlib)
Lines: mean of five runs. Shaded areas: 95 % confidence interval (Student's t). Dashed line: value without AVs."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'figures' / 'charts'
OUT.mkdir(parents=True, exist_ok=True)
T95 = 2.776                                   # t-value for 5 runs
SHARES = [0, 10, 25, 50, 75, 100]
STYLE = {'ACC': ('#2a78d6', 'o'), 'CACC': ('#eb6834', 's')}
RUSH = 'Rush hour (16-17h)'
TITLE = {'Off-peak (9-10h)': 'Off-peak, 9–10 h', 'Morning (7-8h)': 'Morning, 7–8 h',
         'Midday (12-13h)': 'Midday, 12–13 h', RUSH: 'Rush hour, 16–17 h'}
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Liberation Serif', 'Times New Roman', 'Times', 'DejaVu Serif'],
                     'font.size': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'axes.titlesize': 9,
                     'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42})

gs = pd.concat([pd.read_csv(HERE / f'raw_goethe_schiller_{k.lower()}.csv').assign(type=k) for k in STYLE])
a9 = pd.read_csv(HERE / 'raw_a9_thi.csv')


def gs_runs(kind, period):
    return gs[(gs.type == kind) & (gs.period == period)]


def a9_runs(kind, period, direction=None):
    """The 0 % runs are stored once, as ACC. Without a direction, both directions are averaged per run."""
    d = a9[(a9.period == period) & ((a9.type == kind) | (a9.share == 0))]
    return d if direction is None else d[d.direction == direction]


def panel(ax, runs, metric, title, from_zero=True, xlabel=True):
    for kind, (colour, marker) in STYLE.items():
        p = runs(kind).pivot_table(index='seed', columns='share', values=metric)[SHARES]
        mean, half = p.mean(), T95 * p.std(ddof=1) / len(p) ** .5
        ax.fill_between(SHARES, mean - half, mean + half, color=colour, alpha=.17, lw=0)
        ax.plot(SHARES, mean, color=colour, marker=marker, ms=3.8, lw=1.3, mec='white', mew=.4, label=kind, clip_on=False, zorder=3)
    ax.axhline(mean[0], color='#555', lw=.8, ls=(0, (3, 2)), zorder=1)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticks([10], minor=True)
    ax.set_xlim(-4, 104)
    ax.grid(axis='y', color='#e3e3e3', lw=.5)
    ax.set_axisbelow(True)
    if from_zero:
        ax.set_ylim(0)
    ax.set_title(title, loc='left')
    if xlabel:
        ax.set_xlabel('Share of ACC/CACC cars (%)')


def save(fig, ax, name):
    fig.legend(*ax.get_legend_handles_labels(), loc='outside upper center', ncols=2, frameon=False)
    fig.savefig(OUT / f'{name}.pdf')
    fig.savefig(OUT / f'{name}.png', dpi=200)
    plt.close(fig)
    print('Saved', name)


fig, ax = plt.subplots(1, 2, figsize=(6.1, 2.35), layout='constrained')
panel(ax[0], lambda k: gs_runs(k, RUSH), 'delay', '(a) Goethe-Schiller intersection')
panel(ax[1], lambda k: a9_runs(k, RUSH, 'A9 to THI'), 'travel_min', '(b) Commute from the A9 to THI')
ax[0].set_ylabel('Delay per vehicle (s)')
ax[1].set_ylabel('Travel time (min)')
save(fig, ax[0], 'main_rush_hour')

fig, ax = plt.subplots(1, 3, figsize=(6.1, 2.2), layout='constrained')
for a, period, letter in zip(ax, ['Off-peak (9-10h)', 'Midday (12-13h)', RUSH], 'abc'):
    panel(a, lambda k: gs_runs(k, period), 'delay', f'({letter}) {TITLE[period]}')
ax[0].set_ylabel('Delay per vehicle (s)')
save(fig, ax[0], 'gs_delay')

fig, ax = plt.subplots(2, 3, figsize=(6.1, 3.7), layout='constrained')
for i, way in enumerate(['A9 to THI', 'THI to A9']):
    for j, period in enumerate(['Morning (7-8h)', 'Midday (12-13h)', RUSH]):
        panel(ax[i, j], lambda k: a9_runs(k, period, way), 'travel_min', f'({"abcdef"[3 * i + j]}) {TITLE[period]}', xlabel=i == 1)
    ax[i, 0].set_ylabel(f'{way}\nTravel time (min)')
save(fig, ax[0, 0], 'a9_travel_time')

fig, ax = plt.subplots(1, 2, figsize=(6.1, 2.35), layout='constrained')
panel(ax[0], lambda k: a9_runs(k, RUSH), 'ev_kwh100', '(a) Electric cars', from_zero=False)
panel(ax[1], lambda k: a9_runs(k, RUSH), 'co2_gkm', '(b) Petrol cars', from_zero=False)
ax[0].set_ylabel('Electricity (kWh/100 km)')
ax[1].set_ylabel('CO$_2$ (g/km)')
save(fig, ax[0], 'a9_energy')
