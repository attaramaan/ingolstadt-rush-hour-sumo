import os, subprocess, sys, sumo
CARS = next((int(a) for a in sys.argv if a.isdigit()), 800)
os.makedirs('demo', exist_ok=True); os.chdir('demo')
BIN = os.path.join(sumo.SUMO_HOME, 'bin')
env = dict(os.environ, SUMO_HOME=sumo.SUMO_HOME)
ROADS = {'Human': ['human'], 'ACC': ['acc'], 'CACC': ['cacc'], 'Mix': ['human', 'cacc']}
same = 'speedDev="0" jmDriveAfterYellowTime="1.8"'
n = e = add = rou = ''
rou += f'<vType id="human" carFollowModel="Krauss" tau="1.25" sigma="0.5" color="255,210,0" {same}/>'
rou += f'<vType id="acc" carFollowModel="ACC" tau="1.4" color="0,110,255" {same}/>'
rou += f'<vType id="cacc" carFollowModel="CACC" tau="0.6" color="255,90,0" {same}/>'
for i, name in enumerate(ROADS):
    y = -14 * i
    n += f'<node id="a{i}" x="0" y="{y}"/><node id="c{i}" x="1800" y="{y}"/>'
    n += f'<node id="b{i}" x="1500" y="{y}" type="traffic_light"/>'
    e += f'<edge id="in{i}" from="a{i}" to="b{i}" numLanes="1" speed="13.89"/>'
    e += f'<edge id="out{i}" from="b{i}" to="c{i}" numLanes="1" speed="13.89"/>'
    add += f'<tlLogic id="b{i}" type="static" programID="demo" offset="0"><phase duration="52" state="r"/>'
    add += '<phase duration="35" state="G"/><phase duration="3" state="y"/></tlLogic>'
    add += f'<poi id="{name}" x="1530" y="{y+5}" color="black" width="1" height="1"/>'
    rou += f'<route id="r{i}" edges="in{i} out{i}"/>'
for k in range(CARS // 3):
    for i, (name, types) in enumerate(ROADS.items()):
        rou += f'<vehicle id="{name}_{k}" type="{types[k % len(types)]}" route="r{i}" depart="{k*3600/CARS:.1f}" departSpeed="desired"/>\n'
view = '<viewsettings><scheme name="demo"><vehicles vehicleMode="0" vehicleQuality="2" vehicle_exaggeration="1.2"/>'
view += '<pois poiName_show="1" poiName_size="90" poiName_color="black" poiName_constantSize="1"/></scheme>'
view += '<delay value="60"/><viewport x="1440" y="-21" zoom="850"/></viewsettings>'
cfg = '<configuration><input><net-file value="demo.net.xml"/><route-files value="rou.xml"/>'
cfg += '<additional-files value="add.xml"/></input><time><end value="1200"/></time>'
cfg += '<processing><step-length value="0.1"/><time-to-teleport value="-1"/></processing>'
cfg += '<gui_only><gui-settings-file value="view.xml"/></gui_only></configuration>'
for f, s in {'n.xml': f'<nodes>{n}</nodes>', 'e.xml': f'<edges>{e}</edges>', 'add.xml': f'<additional>{add}</additional>',
             'rou.xml': f'<routes>{rou}</routes>', 'view.xml': view, 'demo.sumocfg': cfg}.items():
    open(f, 'w').write(s)
subprocess.run([BIN + '/netconvert', '-n', 'n.xml', '-e', 'e.xml', '-o', 'demo.net.xml', '--offset.disable-normalization'], env=env, check=True)
subprocess.run([BIN + '/sumo-gui', '-c', 'demo.sumocfg'], env=env)
