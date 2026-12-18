"""Click-through drawing surface on the Windows primary monitor."""
import ctypes
from math import hypot
import tkinter as tk
from art import Tools,pen_width

COLORS = ("#ff586f", "#ffae42", "#ffe556", "#42e6ad", "#4fc3ff", "#2870dc", "#ffffff")
NAMES = ("Коралл", "Апельсин", "Лимон", "Мята", "Небо", "Синий", "Белый")
KEY = "#010203"


def clamp(v):
    return min(1., max(0., v))


class Brush:
    def __init__(self):
        self.color = 3
        self.width = 6
        self.locked = False
        self.neutral = None
        self.wait_for_lift = False
        self.break_line()

    def break_line(self):
        self.last = self.candidate = None
        self.progress = 0
        self.time = -100

    def step(self, hands, now):
        if now-self.time > .20:
            self.break_line()
        self.time = now
        right, left = hands.get(0), hands.get(1)
        pointing = right and right[0] == "Указатель"
        if not pointing:
            self.wait_for_lift = False
        pose = left[0] if left else None
        delta = {"Указатель": 1, "Победа": -1}.get(pose)
        if pose is None or pose == "Ладонь":
            if self.neutral is None:
                self.neutral = now
            if now-self.neutral >= .15:
                self.locked = False
        else:
            self.neutral = None
        if delta:
            self.last = None
            if self.locked:
                return
            candidate = (self.color+delta) % len(COLORS)
            if candidate != self.candidate:
                self.candidate, self.since = candidate, now
            self.progress = clamp((now-self.since)/.35)
            if self.progress == 1:
                self.color = candidate
                self.locked = True
            return
        self.candidate = None
        self.progress = 0
        if not pointing or self.wait_for_lift:
            self.last = None
            return
        x, y = right[1]
        point = clamp((x-.48)/.45), clamp((y-.10)/.69)
        old = self.last
        if old is not None and hypot(point[0]-old[0], point[1]-old[1]) < .19:
            point = tuple(a*.35+b*.65 for a, b in zip(old, point))
        else:
            old = None
        self.last = point
        return old, point


class Overlay(Tools):
    def __init__(self, app, brush):
        self.brush = brush
        self.win = win = tk.Toplevel(app)
        win.withdraw()
        win.overrideredirect(True)
        self.w, self.h = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"{self.w}x{self.h}+0+0")
        win.configure(bg=KEY)
        win.attributes("-transparentcolor", KEY, "-topmost", True, "-toolwindow", True)
        self.c = tk.Canvas(win, highlightthickness=0, bg=KEY)
        self.c.pack(fill="both", expand=True)
        win.update_idletasks()
        user = ctypes.windll.user32
        hwnd = user.GetParent(win.winfo_id())
        # WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_NOACTIVATE
        flags = user.GetWindowLongW(hwnd, -20)
        user.SetWindowLongW(hwnd, -20, flags | 0x08080020)
        self.hwnd = hwnd
        self.lefty = False
        self.was_drawing = False
        self.strokes = []
        self.serial = 0
        self.setup_art()
        self.badge = None

    def visible(self, on):
        self.brush.break_line()
        self.c.delete("hud")
        self.badge = None
        if on:
            self.win.deiconify()
            self.win.attributes("-topmost", True)
        else:
            self.win.withdraw()

    def undo(self):
        self.finish()
        self.brush.break_line()
        if self.strokes:
            self.c.delete(self.strokes.pop())

    def clear(self):
        self.brush.break_line()
        self.brush.wait_for_lift = self.was_drawing
        self.path.clear()
        self.c.delete("ink")
        self.strokes.clear()

    def paint(self, hands, now, paused=False):
        b, c = self.brush, self.c
        if paused:
            b.break_line()
            segment = None
        else:
            segment = b.step(hands, now)
        self.was_drawing = bool(segment or b.wait_for_lift)
        self.c.delete("eraser")
        points = getattr(hands,"points",{})
        if not paused and self.tool=="Ластик":
            self.finish()
            b.last = None
            if hands.get(0,("",))[0]=="Ладонь":
                self.erase_palm(points.get(0))
        else:
            if self.autowidth and 1 in points and hands[1][0] not in ("Указатель","Победа"):
                p = points[1]
                b.width = pen_width(hypot(*(p[4]-p[8]))/max(.01,hypot(*(p[0]-p[9]))))
            self.stroke(segment,COLORS[b.color],b.width)
        state = (b.color, b.candidate, round(b.progress*12), paused, b.width, b.locked, b.wait_for_lift)
        if state == self.badge:
            c.tag_raise("hud")
            return
        self.badge = state
        c.delete("hud")
        x = self.w-44
        y = self.h//2-132
        if paused:
            c.create_rectangle(x-77,y+104,x+33,y+152,fill="#222527",outline="",tags="hud")
            c.create_text(x-22,y+128,text="ПАУЗА",fill="#ffcf63",font=("Segoe UI", -15,"bold"),tags="hud")
            return
        c.create_rectangle(x-29,y-29,x+29,y+293,fill="#202325",outline="#454c4e",tags="hud")
        hint = "Раскрой правую ладонь" if b.wait_for_lift else ("Раскрой левую ладонь" if b.locked else "1  →    2  ←    C  стереть")
        if self.lefty:
            hint=hint.replace("правую","~").replace("левую","правую").replace("~","левую")
        c.create_rectangle(x-164,y+300,x+29,y+333,fill="#202325",outline="",tags="hud")
        c.create_text(x-67,y+316,text=hint,fill="white",font=("Segoe UI",-14,"bold"),tags="hud")
        for i, color in enumerate(COLORS):
            cy = y+i*44
            c.create_oval(x-13,cy-13,x+13,cy+13,fill=color,outline="",tags="hud")
            if i == b.color:
                c.create_oval(x-18,cy-18,x+18,cy+18,outline="white",width=2,tags="hud")
            if i == b.candidate:
                c.create_arc(x-22,cy-22,x+22,cy+22,start=90,extent=-359*b.progress,
                             style="arc",outline=color,width=3,tags="hud")
                c.create_rectangle(x-142,cy-15,x-34,cy+15,fill="#202325",outline="",tags="hud")
                c.create_text(x-88,cy,text=NAMES[i],fill=color,font=("Segoe UI",-14,"bold"),tags="hud")
