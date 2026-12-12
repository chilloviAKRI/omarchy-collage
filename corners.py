import json, math, os, socket, subprocess, time, select
from pathlib import Path

def settings():
    query = 'j/getoption decoration:rounding ; j/getoption decoration:rounding_power ; j/monitors'
    data = subprocess.check_output(['hyprctl','--batch',query],text=True,timeout=3)
    decoder = json.JSONDecoder()
    values = []
    for _ in range(3):
        data = data.lstrip()
        obj, end = decoder.raw_decode(data)
        values.append(obj)
        data = data[end:]
    radius = values[0]['int']
    if not radius:
        return [0,2]
    monitors = values[2]
    m = next((m for m in monitors if m['focused']),monitors[0])
    w,h = m['width'],m['height']
    if m['transform'] % 2:
        w,h = h,w
    return [round(radius*m['scale']/max(w/3840,h/2160),3),values[1]['float']]

def mask(w,h,r,power):
    if not r:
        return []
    r = min(r,(w-1)/2,(h-1)/2)
    points = []
    for k,(cx,cy) in enumerate(((w-1-r,r),(w-1-r,h-1-r),(r,h-1-r),(r,r))):
        for j in range(25):
            a=(k-1+j/24)*math.pi/2
            def coord(x):
                return math.copysign(abs(x)**(2/power)*r,x)
            points.append(f'{cx+coord(math.cos(a)):.4f},{cy+coord(math.sin(a)):.4f}')
    return ['(', '-size',f'{w}x{h}','xc:black','-fill','white','-draw',
            'polygon '+' '.join(points),')','-alpha','off','-compose','CopyOpacity',
            '-composite','-compose','Over']

def watch():
    root=Path(__file__).resolve().parent
    sock=socket.socket(socket.AF_UNIX)
    sock.connect(f"{os.environ['XDG_RUNTIME_DIR']}/hypr/{os.environ['HYPRLAND_INSTANCE_SIGNATURE']}/.socket2.sock")
    deadline=0
    while True:
        if time.monotonic()>=deadline:
            try:
                now=settings()
                saved=root/'state/corners.json'
                if not saved.exists() or json.loads(saved.read_text())!=now:
                    subprocess.run([root/'rotate','--sync'],check=True)
            except (ValueError,KeyError,IndexError,subprocess.SubprocessError) as err:
                print(err,flush=True)
            deadline=time.monotonic()+15
        if select.select([sock],[],[],max(0,deadline-time.monotonic()))[0]:
            data=sock.recv(65536)
            if not data:
                return
            if any(event in data for event in (b'configreloaded>>',b'monitoradded>>',b'monitorremoved>>',b'focusedmon>>')):
                deadline=time.monotonic()+0.35

if __name__=='__main__':
    watch()
