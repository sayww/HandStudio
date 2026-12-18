from collections import deque
from threading import Event, Thread
from tkinter import filedialog
import ctypes
from time import monotonic
from controls import Controller, TwoHands
from guide import guide
from arena import render
from panels import Panels, MODES, Actions
from ink import Brush, Overlay, COLORS
import tkinter as tk

import customtkinter as ui
from PIL import Image, ImageTk
from vision import capture, source, cv2

from appearance import BASE, SURFACE, INK, SUBTLE, RULE, HOVER, ACCENT, AMBER, SKY, DARK, Tabs, apply_theme, viewfinder

apply_theme()
ui.set_appearance_mode("dark")
BG, PANEL, TEXT, MUTED = DARK, SURFACE, "#f5f6f6", "#b2b9bc"


class Studio(Panels,ui.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hand Studio   /   Компьютерное зрение")
        self.geometry("1180x740")
        self.minsize(910, 630)
        self.configure(fg_color=BASE)
        self.stop_event = Event()
        self.thread = None
        self.queue = deque(maxlen=1)
        self.control = TwoHands()
        self.trainer = self.overlay = None
        self.brush = Brush()
        self.c_held = False
        self.paused = False
        self.config_data = (True, False, True, "Авто", False)
        self.stats_time = 0
        self.inputs = {"Камера": "0", "Поток": "", "Файл": ""}
        self.kind = "Камера"
        self.bind("<KeyPress>",self.game_key,add="+")
        self.bind("<Escape>", lambda e: self.stop())
        self.protocol("WM_DELETE_WINDOW", self.exit_app)

        self.static_labels = []
        def label(parent, title, size=14, color=TEXT, bold=False):
            widget = ui.CTkLabel(parent, text=title, text_color=color,
                               font=("Segoe UI", size, "bold" if bold else "normal"))

            if color == MUTED and parent != top:
                self.static_labels.append(widget)
            return widget

        def button(parent, title, command, width=108):
            return ui.CTkButton(parent, text=title, command=command, width=width, height=35,
                                corner_radius=5, fg_color="transparent", border_color=RULE, border_width=1, hover_color=HOVER,
                                font=("Segoe UI", 13))

        top = ui.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=21, pady=(14,7))

        self.brand = label(top, "Hand Studio", 22, TEXT, True)
        self.brand.pack(side="left", padx=(0,22))
        self.mode = label(top, "Камера выключена", 13, MUTED, True)
        self.mode.pack(side="left")
        self.start = button(top, "Запустить", self.toggle, 136)
        self.start.configure(fg_color=AMBER, hover_color="#ffc68e",text_color=BG,border_width=0,font=("Segoe UI",14,"bold"))
        self.start.pack(side="right")
        self.pause_btn = button(top, "Пауза", self.pause, 130)
        self.pause_btn.pack(side="right", padx=10)
        self.pause_btn.configure(state="disabled")
        button(top, "Жесты", self.help_window, 84).pack(side="right")

        button(top,"Настройки",self.settings,106).pack(side="right",padx=7)
        self.nav = Tabs(self,list(MODES),self.route)
        self.nav.pack(fill="x",padx=20,pady=(0,12))
        self.nav.set("Обзор")
        self.side = side = ui.CTkScrollableFrame(self, width=282, fg_color=PANEL, corner_radius=6,
                                     scrollbar_button_color=RULE)
        side.pack(side="left", fill="y", padx=(20,16), pady=(0,18))
        def section(title):
            label(side, title, 14, MUTED, True).pack(anchor="w", padx=13, pady=(10,4))

        section("Источник")
        self.select = ui.CTkSegmentedButton(side, values=list(self.inputs), command=self.change,
             height=33)
        self.select.pack(fill="x", padx=12)
        self.select.set(self.kind)
        row = ui.CTkFrame(side, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(9,0))
        self.entry = ui.CTkEntry(row, height=32)
        self.entry.pack(side="left", expand=True, fill="x")
        self.entry.insert(0, "0")
        self.browse = button(row, "…", self.pick, 42)
        self.hint = label(side, "Номер камеры, обычно 0", 12, MUTED)
        self.hint.pack(anchor="w", padx=14)
        section("Режим")
        self.anchor = ui.CTkFrame(side,fg_color="transparent")
        self.anchor.pack(fill="x")
        self.switches = []
        for i, title in enumerate(["Зеркало", "Точки и связи", "Рисовать", "Управлять Windows"]):
            sw = ui.CTkSwitch(side, text=title, command=lambda i=i:self.update_options(i),
                              font=("Segoe UI", 14),
                              button_color=("#41484a",TEXT))
            self.switches.append(sw)

        self.layout = ui.CTkSegmentedButton(side, values=["Две руки", "Одна рука"],
             command=lambda _: self.update_options())

        self.layout.set("Две руки")

        paint = ui.CTkFrame(side, fg_color="transparent", corner_radius=0)

        palette = ui.CTkFrame(paint, fg_color="transparent")
        palette.pack(fill="x", padx=8, pady=(12,5))
        self.swatches = []
        for i, color in enumerate(COLORS):
            chip = ui.CTkButton(palette, text="", width=26, height=26, corner_radius=13,
                fg_color=color, hover_color=color, border_color="#93999b" if i==6 else INK, border_width=1 if i==6 else 0,
                command=lambda i=i:self.choose(i))
            chip.pack(side="left", expand=True)
            self.swatches.append(chip)
        self.chosen = 3
        row = ui.CTkFrame(paint, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=4)
        self.size_label = label(row, "6 px", 12, MUTED, True)
        self.size_label.pack(side="right")
        size = ui.CTkSlider(row, from_=2, to=24, number_of_steps=22, command=self.resize_brush,
                            width=160)
        size.set(6)
        size.pack(side="left", fill="x", expand=True, padx=(0,12))
        row = ui.CTkFrame(paint, fg_color="transparent")
        row.pack(fill="x", padx=9, pady=(0,10))
        button(row, "Отменить", lambda: self.overlay and self.overlay.undo(), 103).pack(side="left")
        button(row, "Очистить  C", lambda: self.overlay and self.overlay.clear(), 100).pack(side="right")
        section("Качество распознавания")
        self.profile = ui.CTkSegmentedButton(side, values=["Авто", "Эконом", "Качество"],
             command=lambda _: self.update_options())
        self.profile.pack(fill="x", padx=12, pady=4)
        self.profile.set("Авто")
        section("Изображение")
        for sw in self.switches[:2]:
            sw.select()
            sw.pack(anchor="w", padx=14, pady=3)

        self.main = main = ui.CTkFrame(self, fg_color=PANEL, corner_radius=6)
        main.pack(fill="both", expand=True, padx=(0,20), pady=(0,18))
        head = ui.CTkFrame(main, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12,9))
        self.context = label(head, "Предпросмотр", 16, TEXT, True)
        self.context.pack(side="left")
        self.rate = label(head, "", 13, AMBER, True)
        self.rate.pack(side="right")
        footer = ui.CTkFrame(main, fg_color="transparent")
        footer.pack(side="bottom", fill="x", pady=10, padx=14)
        self.labels = []
        for i, color in enumerate([AMBER, SKY]):
            line = label(footer, f"Рука {i+1}     —", 14, color, True)
            line.pack(side="left", expand=True)
            self.labels.append(line)
        self.canvas = tk.Canvas(main, bg="#111315", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=12)
        self.status = "Выберите режим и нажмите «Запустить»"
        self.canvas.bind("<Configure>", lambda e: self.placeholder() if self.status else None)
        self.setup(side,paint,self.layout,size)
        self.after(20, self.poll)

    def choose(self, i, manual=True):
        if manual:
            self.brush.color = i
            self.brush.break_line()
        self.swatches[self.chosen].configure(border_width=1 if self.chosen==6 else 0,border_color="#93999b")
        self.swatches[i].configure(border_width=3, border_color="#465157" if i==6 else INK)
        self.chosen = i

    def resize_brush(self, value):
        self.brush.width = round(value)
        self.size_label.configure(text=f"{self.brush.width} px")

    def pause(self):
        if not self.thread:
            return
        self.paused = not self.paused
        if self.trainer and not self.trainer.reward:
            self.trainer.reset()
        self.actions = Actions()
        self.queue.clear()
        self.control.reset()
        self.brush.break_line()
        self.refresh()

    def refresh(self):
        mode = self.config_data[4]
        self.pause_btn.configure(state="normal" if self.thread else "disabled",
            text="Продолжить" if self.paused else "Пауза",
            fg_color=HOVER if self.paused else "transparent")
        title = {"practice":"Тренировка", "dual":"Управление двумя руками", "solo":"Управление одной рукой",
                 "ink":"Рисование правой рукой"}.get(mode, "Предпросмотр")
        if mode in ("learn","media","slides") or self.lefty and mode=="ink":
            title=self.nav.get()
        self.context.configure(text=title)
        if self.trainer:
            self.drawn_step=None
            self.sync_game()
        if not self.thread and self.hud:
            self.hud.withdraw()
        self.mode.configure(text="На паузе" if self.paused else ("Работает" if self.thread else "Остановлено"),
                            text_color="#ffbf70" if self.paused else (AMBER if self.thread else MUTED))
        if mode in ("ink","slides") and self.thread and self.overlay is None:
            self.overlay = Overlay(self, self.brush)
        if self.overlay:
            self.overlay.c.delete("eraser")
            self.overlay.finish()
            self.overlay.visible(bool(mode in ("ink","slides") and self.thread))
            self.set_tool()
            if self.paused and mode == "ink":
                self.overlay.paint({}, monotonic(), True)
        if self.theme=="Светлая":
            self.mode.configure(text_color="#97480b" if self.paused else "#525b60")
        if self.status:
            self.placeholder()

    def help_window(self):
        if self.thread and not self.paused:
            self.pause()
        guide(self)

    def game_key(self,event):
        if (self.trainer and self.thread and not self.paused and not self.trainer.finished
                and self.trainer.key=="clear" and event.keycode==67 and not event.state & 0x2000D):
            self.trainer.now=monotonic()
            self.trainer.win()
            self.sync_game()

    def practice(self):
        if self.kind != "Камера":
            if self.thread:
                self.status = "Сначала остановите видео"
                self.mode.configure(text=self.status)
                return
            self.select.set("Камера")
            self.change("Камера")
        self.paused=False
        self.route("Тренировка")
        if not self.thread:
            self.toggle()

    def placeholder(self):
        c = self.canvas
        c.delete("all")
        x, y = c.winfo_width()/2, c.winfo_height()/2
        if self.trainer:
            from arena import star,text,TINT
            for i,color in enumerate(TINT):
                star(c,x+(i-2.5)*min(56,x*.29),y-79,13,color)
            text(c,x,y-18,"Орбита",31)
            text(c,x,y+25,f"6 глав, {len(self.trainer.ids)} заданий",17,AMBER)
            text(c,x,y+76,self.status if self.thread or "камер" in self.status.lower() else "Нажми «Запустить» для старта",14,width=max(50,x*2-30))
            return
        viewfinder(c,x,y,self.status,self.config_data[4],self.lefty)

    def change(self, kind):
        self.inputs[self.kind] = self.entry.get()
        self.kind = kind
        self.entry.delete(0, "end")
        self.entry.insert(0, self.inputs[kind])
        self.browse.pack_forget()
        if kind == "Файл":
            self.browse.pack(side="right", padx=(5, 0))
            self.pick()
        self.hint.configure(text={"Камера": "Номер камеры, обычно 0",
            "Поток": "Прямой URL MJPEG или RTSP", "Файл": "Видео с компьютера"}[kind])
        self.switches[3].deselect()
        self.switches[3].configure(state="normal" if kind == "Камера" else "disabled")
        self.switches[0].select() if kind == "Камера" else self.switches[0].deselect()
        self.nav.configure(state="normal" if kind=="Камера" else "disabled")
        self.route("Обзор")

    def pick(self):
        path = filedialog.askopenfilename(filetypes=[("Видео", "*.avi *.mp4 *.mov *.mkv *.webm *.m4v")])
        if path:
            self.entry.delete(0, "end")
            self.entry.insert(0, path)

    def update_options(self, changed=None):
        camera = self.kind == "Камера"
        mirror,skeleton = [bool(s.get()) for s in self.switches[:2]]
        mode = MODES[self.nav.get()] if camera else False
        if mode=="dual" and self.layout.get()=="Одна рука":
            mode="solo"
        draw=mode=="ink"
        if mode:
            self.switches[0].select()
            mirror=True
        self.switches[0].configure(state="disabled" if mode else "normal")
        if (mirror, mode) != (self.config_data[0], self.config_data[4]):
            self.control.reset()
            self.queue.clear()
            if self.trainer:
                self.control = TwoHands(lambda *_: None)
            else:
                self.control = Controller() if mode == "solo" else TwoHands()
        self.control.gain=self.speed
        self.config_data = (mirror, draw, skeleton, self.profile.get(), mode, self.lefty)
        self.refresh()

    def toggle(self):
        if self.thread:
            self.stop()
            return
        try:
            value = source(self.kind, self.entry.get())
        except ValueError as exc:
            self.status = str(exc)
            self.placeholder()
            return
        self.status = "Подключение…"
        self.placeholder()
        self.stop_event.clear()
        self.queue.clear()
        for widget in (self.entry, self.select, self.browse):
            widget.configure(state="disabled")
        self.start.configure(text="Остановить", fg_color="#ff998c", hover_color="#ffb5a8")
        self.thread = Thread(target=capture, daemon=True, args=(self.kind, value, self.stop_event,
                             self.queue.append, lambda: self.config_data))
        self.thread.start()
        self.refresh()

    def stop(self):
        self.trainer = None
        self.paused = False
        self.switches[2].deselect()
        self.switches[3].deselect()
        self.control.reset()
        self.route("Обзор")
        if self.thread:
            self.stop_event.set()
            self.status = "Остановлено"
            self.placeholder()
            self.start.configure(state="disabled", text="Остановка…")

    def exit_app(self):
        self.control.reset()
        self.persist()
        self.stop_event.set()
        if self.thread:
            self.thread.join(.35)
        self.destroy()

    def poll(self):
        if self.config_data[4]:
            if self.config_data[4] in ("ink","slides") and self.overlay and self.thread:
                key = ctypes.windll.user32.GetAsyncKeyState
                pressed = bool(key(0x43) & 0x8000)
                if pressed and not self.c_held and not any(key(k) & 0x8000 for k in (16,17,18,91,92)):
                    self.overlay.clear()
                self.c_held = pressed
            self.control.watchdog(monotonic())
            if ctypes.windll.user32.GetAsyncKeyState(0x77) & 0x8000:
                self.trainer = None
                self.paused = False
                self.switches[2].deselect()
                self.switches[3].deselect()
                self.route("Обзор")
                if self.state()=="iconic":
                    self.deiconify()
        if self.thread:
            done = not self.thread.is_alive()
            if self.queue and not self.stop_event.is_set():
                data = self.queue.popleft()
                if isinstance(data, str):
                    self.status = data
                    self.placeholder()
                else:
                    self.show(*data)
            if done:
                self.thread = None
                self.trainer = None
                self.paused = False
                self.switches[2].deselect()
                self.switches[3].deselect()
                self.control.reset()
                self.route("Обзор")
                self.rate.configure(text="")
                for i, line in enumerate(self.labels):
                    line.configure(text=f"Рука {i+1}     —")
                for widget in (self.entry, self.select, self.browse):
                    widget.configure(state="normal")
                self.start.configure(state="normal", text="Запустить", fg_color=AMBER, hover_color="#ffc68e")
        self.after(5 if self.thread else 30, self.poll)

    def show(self, frame, hands, fps, mode, timestamp):
        self.status = ""
        now = monotonic()
        if mode=="ink" and self.overlay and mode==self.config_data[4]:
            self.overlay.board_view(self.state()=="iconic" and not self.paused)
        self.stats(hands,fps,now)
        if mode and mode == self.config_data[4] and now-timestamp < .20 and not self.paused:
            self.dispatch(mode,self.orient(hands),now)
        if self.state() == "iconic":
            return
        h, w = frame.shape[:2]
        c = self.canvas
        width, height = c.winfo_width(), c.winfo_height()
        scale = min(width/w, height/h)
        img = cv2.resize(frame, (max(1, round(w*scale)), max(1, round(h*scale))))
        if self.trainer and mode=="practice":
            img=cv2.convertScaleAbs(img,alpha=.52,beta=5)
        self.photo = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
        c.delete("all")
        c.create_image(width//2, height//2, image=self.photo)
        dual = mode in ("dual", "ink")
        if mode=="practice" and self.trainer:
            render(c,self.trainer,width,height,self.lefty)
        if dual:
            ih, iw = img.shape[:2]
            x0, y0 = (width-iw)//2, (height-ih)//2
            mid = x0+iw*(.56 if self.lefty else .44)
            c.create_line(mid, y0, mid, y0+ih, fill="#ffffff", dash=(4, 6))
            for pos, title, color in [(x0+iw*.22, "ЛЕВАЯ  /  ЦВЕТ" if mode == "ink" else "ЛЕВАЯ  /  КЛИК", SKY),
                                      (x0+iw*.72, "ПРАВАЯ  /  КИСТЬ" if mode == "ink" else "ПРАВАЯ  /  КУРСОР", AMBER)]:
                if self.lefty:
                    pos=x0+iw-(pos-x0)
                    title=title.replace("ЛЕВАЯ","ПРАВАЯ") if "ЛЕВАЯ" in title else title.replace("ПРАВАЯ","ЛЕВАЯ")
                c.create_rectangle(pos-78, y0+4, pos+78, y0+30, fill=BG, outline="")
                c.create_text(pos, y0+17, text=title, fill=color, font=("Segoe UI", -13, "bold"))
        if self.paused:
            c.create_rectangle(width//2-114, height//2-26, width//2+114, height//2+26, fill=BG, outline="#ffbf70")
            c.create_text(width//2,height//2,text="Ⅱ   НА ПАУЗЕ",fill="#ffbf70",font=("Segoe UI",14,"bold"))
        if now-self.stats_time > .35:
            self.rate.configure(text=f"{w} × {h}      {fps:.0f} кадр/с")
            self.stats_time = now
        for i, line in enumerate(self.labels):
            text = f"Рука {i+1}     {hands[i][0] if i in hands else '—'}"
            if dual:
                slot = 1-i
                name = hands[slot][0] if slot in hands else "—"
                if slot == int(not self.lefty) and self.control.down:
                    name = "Нажато"
                if mode == "ink" and slot == int(not self.lefty):
                    name = {"Указатель":"Вперёд →", "Победа":"← Назад"}.get(name, name)
                text = ("Левая   " if i == 0 else "Правая   ") + name
            if mode=="practice" and self.trainer:
                game=self.trainer
                if i==0:
                    text="Игра  •  без системных команд"
                else:
                    text="Глава "+str(game.chapter+1)+"  /  6"
            if mode == "solo" and i == 1:
                text = "Пауза" if self.paused else "Windows"
            if text != line.cget("text"):
                line.configure(text=text, text_color=("#146585" if i==0 else "#964701") if self.theme=="Светлая" else (SKY if i == 0 else AMBER) if dual else (AMBER if i == 0 else SKY))


if __name__ == "__main__":
    import sys
    app = Studio()
    if "--self-test" in sys.argv:
        from vision import Tracker
        import numpy as np
        model = Tracker()
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        model.process(frame, dual=True, drawing=True)
        model.close()
        app.update()
        app.show(frame, {}, 30, False, monotonic())
        app.destroy()
    else:
        app.mainloop()
