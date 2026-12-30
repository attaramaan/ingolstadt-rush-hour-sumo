"""STEP 2: run the A9 <-> THI simulations.
Quick test:    python 2_run.py test
Everything:    python 2_run.py all        (you can stop with Ctrl+C and start again, it continues where it stopped)"""
import csv, os, subprocess, sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import sumo

# ------- things you can change -------
SHARES = [0, 10, 25, 50, 75, 100]                                   # % self-driving cars
HOURS  = {'Morning (7-8h)': 7, 'Midday (12-13h)': 12, 'Rush hour (16-17h)': 16}
SEEDS  = [1, 2, 3, 4, 5]
SAME   = 'vClass="passenger" jmDriveAfterYellowTime="1.8"'          # same for humans and self-driving cars
HUMAN  = 'carFollowModel="Krauss" tau="1.25" sigma="0.5"'
AV     = {'ACC': 'carFollowModel="ACC" tau="1.4"', 'CACC': 'carFollowModel="CACC" tau="0.6"'}
EVERY  = 120                                                        # one test car every 120 s in each direction
PARALLEL = max(1, (os.cpu_count() or 2) // 2)                       # simulations at the same time
# -------------------------------------
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('out', exist_ok=True)
BIN = os.path.join(sumo.SUMO_HOME, 'bin'); env = dict(os.environ, SUMO_HOME=sumo.SUMO_HOME)
WAY = {'A9 to THI': ('4058141', '145069303#3'), 'THI to A9': ('-145069303#3', '195073415')}   # first road, last road
VIA = {'A9 to THI': '-11014139#1', 'THI to A9': '11014139#1'}       # Heydeckstrasse: keeps test cars on the Goethestrasse route
FUEL = {'ev': 'Energy/unknown', 'petrol': 'HBEFA4/PC_petrol_Euro-6ab'}
WARMUP, EXTRA = 900, 1800                                           # 15 min before, 30 min after the measured hour

def fixed_routes():
    """find the fastest route once, so that every test car in every run drives exactly the same roads"""
    open('out/r_in.xml', 'w').write('<routes>' + ''.join(f'<trip id="{w.replace(" ", "_")}" depart="0" from="{a}" via="{VIA[w]}" to="{b}"/>' for w, (a, b) in WAY.items()) + '</routes>')
    subprocess.run([os.path.join(BIN, 'duarouter'), '-n', 'a9.net.xml', '-r', 'out/r_in.xml', '-o', 'out/r_out.xml', '--no-warnings', '--no-step-log'], check=True, env=env, stdout=subprocess.DEVNULL)
    return {v.get('id').replace('_', ' '): v.find('route').get('edges') for v in ET.parse('out/r_out.xml').getroot().iter('vehicle')}

def run(kind, share, period, seed):
    h = HOURS[period]; t0 = h * 3600; tag = f'out/{kind}_{h}h_av{share}_s{seed}'; p = share / 100
    em = '<param key="has.emissions.device" value="true"/>'
    s = f'<additional><vTypeDistribution id="cars"><vType id="human" {SAME} {HUMAN} probability="{1-p}"/><vType id="av" {SAME} {AV[kind]} probability="{p}"/></vTypeDistribution>'
    for f, c in FUEL.items():
        s += f'<vTypeDistribution id="test_{f}"><vType id="human_{f}" {SAME} {HUMAN} emissionClass="{c}" probability="{1-p}">{em}</vType><vType id="av_{f}" {SAME} {AV[kind]} emissionClass="{c}" probability="{p}">{em}</vType></vTypeDistribution>'
    open(tag + '.add.xml', 'w').write(s + '</additional>')
    s = '<routes>' + ''.join(f'<route id="w{i}" edges="{ROUTE[w]}"/>' for i, w in enumerate(WAY))
    for k in range(3600 // EVERY):
        for i in range(2):
            f = list(FUEL)[k % 2]
            s += f'<vehicle id="test_{i}_{f}_{k}" type="test_{f}" route="w{i}" depart="{t0 + k * EVERY}" departLane="best" departSpeed="max"/>'
    open(tag + '.rou.xml', 'w').write(s + '</routes>')
    subprocess.run([os.path.join(BIN, 'sumo'), '-n', 'a9.net.xml', '-a', f'{tag}.add.xml,lights.add.xml', '-r', f'traffic_{h}h.rou.xml,{tag}.rou.xml',
        '-b', str(t0 - WARMUP), '-e', str(t0 + 3600 + EXTRA), '--step-length', '0.1', '--seed', str(seed), '--ignore-junction-blocker', '15', '--time-to-teleport', '300',
        '--tripinfo-output', tag + '.trips.xml', '--tripinfo-output.write-unfinished', '--statistic-output', tag + '.stats.xml', '--no-warnings', '--no-step-log'], check=True, env=env)
    tele = ET.parse(tag + '.stats.xml').getroot().find('teleports').get('total'); all_trips = ET.parse(tag + '.trips.xml').getroot(); rows = []
    for i, w in enumerate(WAY):
        T = [t for t in all_trips if t.get('id').startswith(f'test_{i}_')]; n = lambda t, k: float(t.get(k)); mean = lambda v: sum(v) / len(v) if v else 0
        done = [t for t in T if n(t, 'arrival') >= 0]; use = [t for t in T if n(t, 'routeLength') > 0]
        def energy(f, k, scale):
            x = [t for t in done if f'_{f}_' in t.get('id')]
            return round(sum(float(t.find('emissions').get(k)) for t in x) / sum(n(t, 'routeLength') for t in x) * scale, 2) if x else ''
        rows.append(dict(type=kind, period=period, share=share, seed=seed, direction=w, test_cars=len(T), finished=len(done),
            travel_min=round(mean([n(t, 'duration') + n(t, 'departDelay') for t in use]) / 60, 3), delay=round(mean([n(t, 'timeLoss') + n(t, 'departDelay') for t in use]), 2),
            stops=round(mean([n(t, 'waitingCount') for t in use]), 3), ev_kwh100=energy('ev', 'electricity_abs', 100), co2_gkm=energy('petrol', 'CO2_abs', 1), teleports=tele))
    for x in ('.add.xml', '.rou.xml', '.trips.xml', '.stats.xml'): os.remove(tag + x)
    return rows

ROUTE = fixed_routes()
if __name__ == '__main__':
    if 'all' not in sys.argv:
        for r in run('ACC', 0, 'Rush hour (16-17h)', 1): print(r)
        sys.exit()
    # the 0% runs are the same for ACC and CACC, so they are only run once (as "ACC")
    jobs = [(k, s, p, d) for p in HOURS for k in AV for s in SHARES if not (s == 0 and k == 'CACC') for d in SEEDS]
    rows = list(csv.DictReader(open('results.csv'))) if os.path.exists('results.csv') else []
    ready = {(r['type'], int(r['share']), r['period'], int(r['seed'])) for r in rows}; todo = [j for j in jobs if j not in ready]
    print(f'{len(jobs)} simulations, {len(ready)} already done, {PARALLEL} at a time', flush=True)
    with ThreadPoolExecutor(PARALLEL) as ex:
        for k, (j, res) in enumerate(zip(todo, ex.map(lambda j: run(*j), todo)), 1):
            rows += res
            with open('results.csv', 'w', newline='') as fo:
                w = csv.DictWriter(fo, list(res[0])); w.writeheader(); w.writerows(rows)
            print(f'{len(ready) + k}/{len(jobs)}', *j, '| minutes:', res[0]['travel_min'], '/', res[1]['travel_min'], flush=True)
    print('All done: results.csv')
