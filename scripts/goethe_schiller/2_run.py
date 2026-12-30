"""STEP 2: run the simulations.
Quick test:      python 2_run.py test
One scenario:    python 2_run.py 25          (25% self-driving cars, evening rush hour, seed 1)
Everything:      python 2_run.py all"""
import csv, os, subprocess, sys
import xml.etree.ElementTree as ET
import sumo

# ------- things you can change -------
SHARES = [0, 10, 25, 50, 75, 100]                                   # % self-driving cars
HOURS  = {'Off-peak (9-10h)': 9, 'Midday (12-13h)': 12, 'Rush hour (16-17h)': 16}
SEEDS  = [1, 2, 3, 4, 5]                                            # random repetitions
HUMAN  = 'carFollowModel="Krauss" tau="1.25" sigma="0.5"'
AV = 'jmDriveAfterYellowTime="1.8" carFollowModel="CACC" tau="0.6"'
# -------------------------------------
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('out', exist_ok=True)
SUMO = os.path.join(sumo.SUMO_HOME, 'bin', 'sumo')
APPROACHES = {'137463477#1', '25796398#1', '31342064#2', '814691984#1'}   # the 4 roads into Goethe-Schiller
WARMUP = 600                                                        # 10 min before the hour, not counted; runs 30 min longer so late cars can finish
MINE = {}
for v in ET.parse('gs.rou.xml').getroot().iter('vehicle'):
    if APPROACHES & set(v.find('route').get('edges').split()): MINE[v.get('id')] = float(v.get('depart'))

def run(share, name, seed):
    t0 = HOURS[name] * 3600; tag = f'out/{HOURS[name]}h_av{share}_s{seed}'
    open(tag + '.add.xml', 'w').write(f'''<additional><vTypeDistribution id="cars">
<vType id="human" vClass="passenger" jmDriveAfterYellowTime="1.8" {HUMAN} probability="{1 - share / 100}"/>
<vType id="av" vClass="passenger" {AV} probability="{share / 100}"/></vTypeDistribution></additional>''')
    subprocess.run([SUMO, '-n', 'gs.net.xml', '-a', f'{tag}.add.xml,lights.add.xml', '-r', 'gs.rou.xml', '-b', str(t0 - WARMUP), '-e', str(t0 + 5400),
        '--step-length', '0.1', '--seed', str(seed), '--ignore-junction-blocker', '15', '--time-to-teleport', '300', '--tripinfo-output', tag + '.trips.xml',
        '--tripinfo-output.write-unfinished', '--statistic-output', tag + '.stats.xml', '--no-warnings', '--no-step-log'], check=True)
    trips = [t for t in ET.parse(tag + '.trips.xml').getroot() if t.get('id') in MINE]
    due = lambda t: float(t.get('depart')) - float(t.get('departDelay'))
    trips = [t for t in trips if t0 <= due(t) < t0 + 3600]
    f = lambda k: sum(float(t.get(k)) for t in trips) / len(trips)
    st = ET.parse(tag + '.stats.xml').getroot()
    return dict(period=name, share=share, seed=seed, cars=len(trips), finished=sum(float(t.get('arrival')) >= 0 for t in trips),
        delay=round(f('timeLoss') + f('departDelay'), 2), stops=round(f('waitingCount'), 3),
        never_entered=sum(t0 <= d < t0 + 3600 for d in MINE.values()) - len(trips), teleports=st.find('teleports').get('total'))

arg = sys.argv[1] if len(sys.argv) > 1 else 'test'; R = 'Rush hour (16-17h)'
if arg == 'all': jobs = [(s, h, k) for h in HOURS for s in SHARES for k in SEEDS]
elif arg == 'test': jobs = [(0, R, 1)]
else: jobs = [(int(arg), R, 1)]
rows = []
for n, j in enumerate(jobs, 1):
    rows.append(run(*j)); print(f'{n}/{len(jobs)}', rows[-1], flush=True)
    if arg == 'all':
        with open('results.csv', 'w', newline='') as fo:
            w = csv.DictWriter(fo, rows[0]); w.writeheader(); w.writerows(rows)
