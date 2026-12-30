"""STEP 1: cut the area between the A9 (Ingolstadt-Nord) and THI out of the Ingolstadt model.
Usage: python 1_prepare.py PATH/TO/sumo_ingolstadt-main/simulation"""
import os, re, subprocess, sys
import sumo                                  # from: pip install eclipse-sumo
SIM = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(sumo.SUMO_HOME, 'bin'); TOOLS = os.path.join(sumo.SUMO_HOME, 'tools')
env = dict(os.environ, SUMO_HOME=sumo.SUMO_HOME); NET = os.path.join(SIM, 'ingolstadt_24h.net.xml.gz')

# a strip of about 130 m on both sides of the route A9 - Goethestrasse - Heydeckstrasse - Esplanade
STRIP = '8439,5313,8500,5195,8507,5057,8480,4987,8407,4939,8280,4981,8242,5143,8107,5279,7389,5236,7066,5277,6694,5166,6375,4845,6402,4720,6324,4625,6186,4642,6089,4831,6117,4972,6540,5395,7002,5543,7384,5508,8298,5567,8368,5699,8513,5736,8647,5635,8673,5479,8602,5358,8439,5313'
print('1/3 cutting the road map ...', flush=True)
subprocess.run([os.path.join(BIN, 'netconvert'), '-s', NET, '--keep-edges.in-boundary', STRIP,
                '--no-warnings', '-o', 'a9.net.xml'], check=True, env=env, stdout=subprocess.DEVNULL)
print('2/3 cutting the traffic (takes a minute) ...', flush=True)
subprocess.run([sys.executable, os.path.join(TOOLS, 'route', 'cutRoutes.py'), 'a9.net.xml',
                os.path.join(SIM, 'motorized_routes_2020-09-16_24h.rou.xml.gz'), '--routes-output', 'cut.rou.xml', '--orig-net', NET,
                '--disconnected-action', 'keep', '--default.departLane', 'best', '--default.departSpeed', 'max'], check=True, env=env)
s = open('cut.rou.xml', encoding='utf-8').read()
s = re.sub(r' type="opti_driver_\d+"', ' type="cars"', s); os.remove('cut.rou.xml')
types = ''.join(re.findall(r'<vType .*?/>|<vType .*?</vType>', s))
vehicles = [(float(m.group(1)), m.group(0)) for m in re.finditer(r'<vehicle [^>]*depart="([\d.]+)".*?</vehicle>', s, re.S)]
for h in (7, 12, 16):                       # one smaller traffic file per hour, so each run starts faster
    part = [v for t, v in vehicles if h * 3600 - 900 <= t < h * 3600 + 5400]
    open(f'traffic_{h}h.rou.xml', 'w', encoding='utf-8').write('<routes>' + types + '\n'.join(part) + '</routes>')
print('3/3 traffic lights ...', flush=True)
w = open(os.path.join(SIM, 'tlLogics_WAUT_2020-09-16_24h.add.xml'), encoding='utf-8').read()
lights = set(re.findall(r'<tlLogic id="([^"]+)"', open('a9.net.xml', encoding='utf-8').read()))
out = ['<additional>']
for i, j in re.findall(r'<wautJunction wautID="([^"]+)" junctionID="([^"]+)"', w):
    if j in lights:
        out.append(re.search(r'<WAUT [^>]*id="%s".*?</WAUT>' % re.escape(i), w, re.S).group(0))
        out.append(f'<wautJunction wautID="{i}" junctionID="{j}"/>')
open('lights.add.xml', 'w', encoding='utf-8').write('\n'.join(out + ['</additional>']))
print('Done: a9.net.xml, traffic files, lights.add.xml')
