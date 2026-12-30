import os, subprocess, sys, sumo
SHARE = next((int(a) for a in sys.argv if a.isdigit()), 100)
os.makedirs('demo_gs', exist_ok=True)
BIN = os.path.join(sumo.SUMO_HOME, 'bin')
env = dict(os.environ, SUMO_HOME=sumo.SUMO_HOME)
Y = 'vClass="passenger" jmDriveAfterYellowTime="1.8"'
HUMAN = 'carFollowModel="Krauss" tau="1.25" sigma="0.5" color="255,210,0"'
AVS = {'human': (0, 'carFollowModel="ACC" tau="1.4" color="0,190,255"'),
       'acc': (SHARE, 'carFollowModel="ACC" tau="1.4" color="0,190,255"'),
       'cacc': (SHARE, 'carFollowModel="CACC" tau="0.6" color="255,110,0"')}
for name, (p, av) in AVS.items():
    s = f'<additional><vTypeDistribution id="cars"><vType id="human" {Y} {HUMAN} probability="{1 - p/100}"/>'
    s += f'<vType id="av" {Y} {av} probability="{p/100}"/></vTypeDistribution></additional>'
    open(f'demo_gs/{name}.add.xml', 'w').write(s)
which = [n for n in AVS if n in sys.argv] or list(AVS)
BASE = ['-n', 'gs.net.xml', '-r', 'gs.rou.xml', '--step-length', '0.1', '--seed', '1', '--no-warnings',
        '--ignore-junction-blocker', '15', '--time-to-teleport', '300']
cars = '<vehicles vehicleMode="0" vehicleQuality="2" vehicle_exaggeration="1.8"/>'
open('demo_gs/view.xml', 'w').write(f'<viewsettings><scheme name="gs">{cars}</scheme><delay value="80"/>'
                                    '<viewport x="6728.8" y="5315.1" zoom="600"/></viewsettings>')
print('Simulating 15:50 to 16:24, please wait ...')
jobs = [subprocess.Popen([BIN + '/sumo', *BASE, '-a', f'demo_gs/{n}.add.xml,lights.add.xml', '-b', '57000', '-e', '59041', '--no-step-log',
        '--save-state.times', '59040', '--save-state.files', f'demo_gs/{n}.state.xml.gz', '--save-state.rng'], env=env) for n in which]
for j in jobs: j.wait()
wins = [subprocess.Popen([BIN + '/sumo-gui', *BASE, '-a', f'demo_gs/{n}.add.xml,lights.add.xml', '--load-state', f'demo_gs/{n}.state.xml.gz',
        '-b', '59040', '-e', '61200', '-g', 'demo_gs/view.xml', '--window-size', '900,700', '--window-pos', f'{40+60*k},{40+40*k}'], env=env) for k, n in enumerate(which)]
for x in wins: x.wait()
