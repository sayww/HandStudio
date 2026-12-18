"""Local profiles, static gesture matching and time-based commands."""
import ctypes
import os
import json
from pathlib import Path
from collections import deque
from math import hypot
import numpy as np

PREFS = Path(os.environ.get("LOCALAPPDATA", "."))/"HandStudio"/"studio.json"
MODES = {"Обзор":False, "Рабочий стол":"dual", "Художник":"ink",
         "Презентация":"slides", "Мультимедиа":"media", "Обучение":"learn", "Тренировка":"practice"}
DEFAULT_KEYS = {"Вперёд":"RIGHT", "Назад":"LEFT", "Громче":"VOLUP", "Тише":"VOLDOWN",
                "Воспроизведение":"PLAY", "Окна":"ALT+TAB"}
KEYS = {"LEFT":37,"RIGHT":39,"UP":38,"DOWN":40,"TAB":9,"SPACE":32,"ENTER":13,"ESC":27,
        "PLUS":187,"MINUS":189,"PLAY":179,"VOLUP":175,"VOLDOWN":174,"NEXT":176,"PREV":177,
        **{f"F{i}":111+i for i in range(1,13)},
        **{c:ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}}
MODS = {"CTRL":17, "SHIFT":16, "ALT":18}


def load_settings(path=PREFS):
    try:
        data = json.loads(path.read_text(encoding="utf8"))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):
        return {}


def save_settings(data,path=PREFS):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
    temp.replace(path)


def calibrate(span):
    return round(min(1.9,max(.7,.18/max(span,.01))),2)


def chord(text):
    *mods,key = [k.strip().upper() for k in text.split("+")]
    if key not in KEYS or len(set(mods))!=len(mods) or not set(mods)<=set(MODS):
        raise ValueError("Пример сочетания — CTRL+SHIFT+S")
    return [MODS[m] for m in mods]+[KEYS[key]]


def send(key):
    keys = chord(key)
    for k in keys:
        ctypes.windll.user32.keybd_event(k,0,int(k in (37,38,39,40,174,175,176,177,179)),0)
    for k in reversed(keys):
        ctypes.windll.user32.keybd_event(k,0,2+int(k in (37,38,39,40,174,175,176,177,179)),0)


def feature(points):
    v = points-points[0]
    return np.round((v/max(1,np.linalg.norm(v[9]),np.linalg.norm(v[5]-v[17]))).flatten(),4).tolist()


def identify(vector, library):
    scores = []
    for name, row in library.items():
        distances = np.sqrt(np.mean((np.array(row["samples"])-vector)**2,axis=1))
        scores.append((float(np.mean(sorted(distances)[:3])),name))
    if not scores:
        return None,0
    scores.sort()
    d,name = scores[0]
    if d>.16 or (len(scores)>1 and scores[1][0]-d<.025):
        return None,0
    return name,round(100*max(0,1-d/.32))


class Hands(dict):
    def __init__(self):
        super().__init__()
        self.points = {}
        self.scores = {}


def extra(points, fallback):
    p = points
    d = lambda i,j: hypot(*(p[i]-p[j]))
    size = max(1,d(0,9),d(5,17))
    if fallback=="Кулак" and abs(p[4,1]-p[2,1])>.48*size and d(4,5)>.62*size:
        return "Громче" if p[4,1]<p[2,1] else "Тише"
    if d(4,8)<.34*size and all(d(i,0)>1.15*d(i-2,0) for i in (12,16,20)):
        return "ОК"
    return fallback


class Actions:
    def __init__(self,emit=send):
        self.emit = emit
        self.path = deque()
        self.until = -1
        self.base = None
        self.current = None
        self.fired = False

    def hold(self,key,now):
        if key != self.current:
            self.current,self.since,self.fired = key,now,False
        if key and not self.fired and now-self.since>=.55:
            self.fired = True
            self.emit(key)

    def slide(self,pose,x,now,keys=DEFAULT_KEYS):
        if pose!="Ладонь" or now<self.until:
            self.path.clear()
            return
        self.path.append((now,x))
        while self.path and now-self.path[0][0]>.55:
            self.path.popleft()
        dx = x-self.path[0][1]
        if abs(dx)>.23 and len(self.path)>=4:
            self.emit(keys["Вперёд" if dx>0 else "Назад"])
            self.until = now+.85
            self.path.clear()

    def zoom(self,distance,now):
        if distance is None or self.base is None:
            self.base = distance
        elif abs(distance-self.base)>.09 and now>=self.until:
            self.emit("CTRL+PLUS" if distance>self.base else "CTRL+MINUS")
            self.base,self.until = distance,now+.22
