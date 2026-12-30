"""STEP 1: cut the Goethe-Schiller intersection out of the Ingolstadt model.
Usage: python 1_prepare.py PATH/TO/sumo_ingolstadt/simulation"""
import os, re, subprocess, sys
import sumo                                  # from: pip install eclipse-sumo
HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.abspath(sys.argv[1]); os.chdir(HERE)
BIN = os.path.join(sumo.SUMO_HOME, 'bin'); TOOLS = os.path.join(sumo.SUMO_HOME, 'tools')
env = dict(os.environ, SUMO_HOME=sumo.SUMO_HOME)
NET = os.path.join(SIM, 'ingolstadt_24h.net.xml.gz')

# 1a) keep only the roads within 400 m of the intersection (box in network coordinates)
subprocess.run([os.path.join(BIN, 'netconvert'), '-s', NET, '--keep-edges.in-boundary', '6328.8,4915.1,7128.8,5715.1',
                '--no-warnings', '-o', 'gs.net.xml'], check=True, env=env)

# 1b) keep only the part of each trip that is inside this area
subprocess.run([sys.executable, os.path.join(TOOLS, 'route', 'cutRoutes.py'), 'gs.net.xml',
                os.path.join(SIM, 'motorized_routes_2020-09-16_24h.rou.xml.gz'), '--routes-output', 'cut.rou.xml', '--orig-net', NET,
                '--disconnected-action', 'keep', '--default.departLane', 'best', '--default.departSpeed', 'max'], check=True, env=env)

# 1c) give every car the type "cars"; trucks and vans keep theirs
s = open('cut.rou.xml', encoding='utf-8').read()
s = re.sub(r' type="opti_driver_\d+"', ' type="cars"', s)
open('gs.rou.xml', 'w', encoding='utf-8').write(s)

# 1d) keep the hourly traffic-light switching for the lights inside this area
w = open(os.path.join(SIM, 'tlLogics_WAUT_2020-09-16_24h.add.xml'), encoding='utf-8').read()
lights = set(re.findall(r'<tlLogic id="([^"]+)"', open('gs.net.xml', encoding='utf-8').read()))
keep = [(i, j) for i, j in re.findall(r'<wautJunction wautID="([^"]+)" junctionID="([^"]+)"', w) if j in lights]
out = ['<additional>']
for i, j in keep:
    out.append(re.search(r'<WAUT [^>]*id="%s".*?</WAUT>' % re.escape(i), w, re.S).group(0))
    out.append(f'<wautJunction wautID="{i}" junctionID="{j}"/>')
open('lights.add.xml', 'w', encoding='utf-8').write('\n'.join(out + ['</additional>']))
# 1e) a ready-made file for watching it in sumo-gui (25% self-driving cars, shown in blue)
open('types.add.xml', 'w').write('''<additional><vTypeDistribution id="cars">
<vType id="human" vClass="passenger" color="yellow" jmDriveAfterYellowTime="1.8" carFollowModel="Krauss" tau="1.25" sigma="0.5" probability="0.75"/>
<vType id="av" vClass="passenger" color="0,110,255" carFollowModel="ACC" tau="1.4" probability="0.25"/></vTypeDistribution></additional>''')
open('gs.sumocfg', 'w').write('''<configuration><input><net-file value="gs.net.xml"/><route-files value="gs.rou.xml"/>
<additional-files value="types.add.xml,lights.add.xml"/></input><time><begin value="57000"/><end value="61200"/></time>
<processing><step-length value="0.25"/><ignore-junction-blocker value="15"/><time-to-teleport value="300"/></processing></configuration>''')
print('Done: gs.net.xml, gs.rou.xml, lights.add.xml, types.add.xml, gs.sumocfg')
