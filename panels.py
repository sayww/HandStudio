from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ui
import numpy as np
from time import monotonic
from collections import deque
from math import hypot
from studio import Actions,MODES,DEFAULT_KEYS,load_settings,save_settings,calibrate,feature,identify,chord,send,Hands
from appearance import BASE, SURFACE, INK, SUBTLE, RULE, HOVER, ACCENT
from arena import Flight
from missions import Game
from art import export


class Panels(Flight):
    def setup(self,side,paint,layout,size):
        self.prefs = load_settings()
        self.hotkeys = {**DEFAULT_KEYS,**self.prefs.get("keys",{})}
        self.library = self.prefs.get("library",{})
        self.samples = []
        self.history=deque(maxlen=10)
        self.recording = False
        self.actions = Actions()
        self.last_frame = self.next_stat = 0
        self.span = 0
        self.speed = self.prefs.get("speed",1.)
        self.lefty = self.prefs.get("lefty",False)
        self.hud = None
        self.hud_enabled = self.prefs.get("hud",False)
        self.custom = False
        self.match = ""
        self.size_slider = size
        self.paint = paint
        self.layout_box = layout
        self.mode_box = ui.CTkFrame(side,fg_color="transparent")
        self.mode_box.pack(in_=self.anchor,fill="x",padx=10,pady=5)
        self.note = ui.CTkLabel(self.mode_box,text="",justify="left",wraplength=232,font=("Segoe UI",13))
        self.note.pack(anchor="w",pady=4)
        self.learning = ui.CTkFrame(self.mode_box,fg_color="transparent")
        def field(hint):
            entry = ui.CTkEntry(self.learning,placeholder_text=hint)
            entry.pack(fill="x",pady=3)
            return entry
        self.name_entry = field("Название жеста")
        self.action_entry = field("Клавиши, например CTRL+S")
        self.record_btn = ui.CTkButton(self.learning,text="Записать 15 примеров",border_width=1,command=self.record)
        self.record_btn.pack(fill="x",pady=4)
        self.result = ui.CTkLabel(self.learning,text="",wraplength=235)
        self.result.pack()
        self.names = ui.CTkOptionMenu(self.learning,values=list(self.library) or ["Нет жестов"])
        self.names.pack(fill="x")
        ui.CTkButton(self.learning,text="Удалить выбранный",command=self.remove_gesture,border_width=1,text_color=("#96352a","#efa193")).pack(fill="x",pady=4)
        self.enable = ui.CTkSwitch(self.learning,text="Выполнять команды")
        self.enable.pack(anchor="w",pady=6)
        self.tool = ui.CTkOptionMenu(paint,values=["Кисть","Фигуры","Неон","Ластик","Лазер"],command=self.set_tool)
        self.tool.pack(fill="x",padx=10,pady=4)
        self.tool.set(self.prefs.get("tool","Кисть"))
        self.board = ui.CTkSegmentedButton(paint,values=["Экран","Белая","Чёрная"],command=self.set_tool)
        self.board.set("Экран")
        self.board.pack(fill="x",padx=10,pady=4)
        ui.CTkButton(paint,text="Во весь экран",command=self.full_board,border_width=1).pack(fill="x",padx=10,pady=4)
        self.auto = ui.CTkSwitch(paint,text="Толщина пальцами",text_color=INK,command=self.set_tool)
        self.auto.pack(anchor="w",padx=12,pady=6)
        ui.CTkButton(paint,text="Сохранить PNG",command=self.png,border_width=1).pack(fill="x",padx=10,pady=8)
        self.profile.set(self.prefs.get("profile","Авто"))
        self.layout.set(self.prefs.get("layout","Две руки"))
        if not self.prefs.get("skeleton",True):
            self.switches[1].deselect()
        self.choose(self.prefs.get("color",3))
        self.resize_brush(self.prefs.get("width",6))
        size.set(self.brush.width)
        self.setup_flight()
        self.set_theme(self.prefs.get("theme","Тёмная"))
        self.route("Обзор")

    def set_theme(self,name):
        self.theme = name
        light = name=="Светлая"
        ui.set_appearance_mode("light" if light else "dark")
        self.configure(fg_color=BASE)
        for panel in (self.side,self.main):
            panel.configure(fg_color=SURFACE)
        for text in self.static_labels:
            text.configure(text_color=SUBTLE)
        self.brand.configure(text_color=INK)
        self.context.configure(text_color=INK)
        self.mode.configure(text_color=SUBTLE)
        self.rate.configure(text_color=SUBTLE)
        self.entry.configure(text_color=INK)
        for sw in self.switches:
            sw.configure(text_color=INK)
        for i,line in enumerate(self.labels):
            line.configure(text_color=SUBTLE)
        self.note.configure(text_color=SUBTLE)

    def persist(self):
        data = dict(campaign=self.game_progress,theme=self.theme,speed=self.speed,lefty=self.lefty,hud=self.hud_enabled,
                    keys=self.hotkeys,library=self.library,profile=self.profile.get(),
                    width=self.brush.width,color=self.brush.color,layout=self.layout.get(),
                    tool=self.tool.get(),skeleton=bool(self.switches[1].get()))
        try:
            save_settings(data)
        except OSError:
            self.mode.configure(text="Не удалось сохранить")

    def settings(self):
        if self.thread and not self.paused:
            self.pause()
        w = ui.CTkToplevel(self)
        w.title("Параметры Hand Studio")
        w.geometry("505x610")
        w.transient(self)
        b = ui.CTkScrollableFrame(w)
        b.pack(fill="both",expand=True,padx=15,pady=12)
        def title(t):
            ui.CTkLabel(b,text=t,font=("Segoe UI",15,"bold")).pack(pady=(9,4))
        title("Оформление")
        theme = ui.CTkSegmentedButton(b,values=["Светлая","Тёмная"],command=self.set_theme)
        theme.set(self.theme)
        theme.pack()
        title("Ведущая рука для курсора и кисти")
        dominant = ui.CTkSegmentedButton(b,values=["Левая","Правая"])
        dominant.set("Левая" if self.lefty else "Правая")
        dominant.pack()
        title("Чувствительность курсора")
        slider = ui.CTkSlider(b,from_=.65,to=2,width=290)
        slider.set(self.speed)
        slider.pack(pady=5)
        info = ui.CTkLabel(b,text="Покажи раскрытую ладонь перед камерой")
        info.pack()
        def adjust():
            if self.span and monotonic()-self.span_time<.5:
                slider.set(calibrate(self.span))
                info.configure(text="Готово. Нажми «Сохранить».")
            else:
                info.configure(text="Включи камеру и покажи одну открытую ладонь")
        ui.CTkButton(b,text="Калибровать расстояние",border_width=1,command=adjust).pack()
        hud = ui.CTkSwitch(b,text="Плавающая панель")
        if self.hud_enabled:
            hud.select()
        hud.pack(pady=10)
        title("Клавиши для жестов")
        fields = {}
        for name,value in self.hotkeys.items():
            row = ui.CTkFrame(b,fg_color="transparent")
            row.pack(fill="x",padx=24,pady=3)
            ui.CTkLabel(row,text=name).pack(side="left")
            fields[name] = ui.CTkEntry(row)
            fields[name].pack(side="right")
            fields[name].insert(0,value)
        def apply():
            keys = {k:e.get().strip().upper() for k,e in fields.items()}
            try:
                for key in keys.values():
                    chord(key)
            except ValueError as exc:
                messagebox.showwarning("Клавиши",str(exc),parent=w)
                return
            self.speed = slider.get()
            self.control.gain = self.speed
            self.hotkeys = keys
            self.lefty = dominant.get()=="Левая"
            self.hud_enabled = bool(hud.get())
            self.persist()
            self.update_options()
            w.destroy()
        ui.CTkButton(w,text="Сохранить",border_width=1,command=apply).pack(pady=(0,12))
        w.after(150,w.lift)

    def full_board(self):
        if not self.thread:
            self.toggle()
        if self.thread:
            if self.paused:
                self.pause()
            self.iconify()

    def set_tool(self,*_):
        if self.overlay:
            o = self.overlay
            o.lefty=self.lefty
            o.finish()
            self.brush.break_line()
            o.tool = self.tool.get()
            o.autowidth = bool(self.auto.get())
            o.board("Экран" if self.config_data[4]=="slides" else self.board.get())

    def png(self):
        if not self.overlay:
            messagebox.showinfo("PNG","Сначала запусти рисование.")
            return
        if self.thread and not self.paused:
            self.pause()
        path = filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG","*.png")])
        if path:
            o = self.overlay
            try:
                export(o.c,path,(o.w,o.h),o.background)
            except OSError as exc:
                messagebox.showerror("PNG",str(exc))

    def route(self,title):
        if self.kind!="Камера":
            title="Обзор"
        self.history.clear()
        self.nav.set(title)
        mode = MODES[title]
        self.actions = Actions()
        self.recording = False
        self.record_btn.configure(text="Записать 15 примеров")
        self.enable.deselect()
        self.match = ""
        self.trainer = Game(self.library,self.game_progress) if mode=="practice" else None
        self.flight.pack_forget()
        self.drawn_step=None
        if self.trainer:
            self.flight.pack(fill="x",pady=4)
        self.control.reset()
        self.layout.pack_forget()
        self.paint.pack_forget()
        self.learning.pack_forget()
        if mode=="dual":
            self.layout.pack(in_=self.mode_box,fill="x",pady=5)
            self.layout.lift()
        if mode=="ink":
            self.paint.pack(in_=self.mode_box,fill="x",pady=4)
            self.paint.lift()
        if mode=="learn":
            self.learning.pack(fill="x")
        self.note.configure(text={
            False:"Показывает жесты, не управляя компьютером.",
            "dual":"Указательный палец ведёт курсор. Сожми вторую руку для клика.",
            "ink":"Один палец выбирает следующий цвет, два возвращают предыдущий.",
            "slides":"Взмах ладонью листает слайды. Один палец — лазер, два — линия. C очищает.",
            "media":"Большой палец вверх или вниз — громкость. ОК — пауза. Две ладони — масштаб.",
            "learn":"Введи название и клавиши. После отсчёта покажи одну позу под разными углами.",
            "practice":"Тренировка без управления Windows"
        }[mode])
        self.update_options()
        if self.trainer:
            self.sync_game()

    def record(self):
        if not self.thread or self.paused:
            self.result.configure(text="Запусти камеру и сними паузу")
            return
        name = self.name_entry.get().strip()
        key = self.action_entry.get().strip().upper()
        try:
            chord(key)
        except ValueError:
            self.result.configure(text="Пример клавиш — CTRL+S или PLAY")
            return
        if not name or name in self.library:
            self.result.configure(text="Нужно новое название")
            return
        self.enable.deselect()
        self.samples = []
        self.recording = name,key
        self.next_sample = monotonic()+2
        self.result.configure(text="Подготовь жест • старт через 2 с")

    def remove_gesture(self):
        name = self.names.get()
        if name in self.library and messagebox.askyesno("Удалить жест",name+"?"):
            del self.library[name]
            self.names.configure(values=list(self.library) or ["Нет жестов"])
            self.names.set(next(iter(self.library),"Нет жестов"))
            self.result.configure(text="Жест удалён")
            self.persist()

    def learn(self,hands,now):
        vector = feature(np.array(next(iter(hands.points.values())))*1000) if len(hands)==1 else None
        if self.recording:
            if now>=self.next_sample:
                if vector is None:
                    self.result.configure(text="Покажи одну руку")
                    return
                self.samples.append(vector)
                self.next_sample = now+.13
                self.result.configure(text=f"Запись  •  {len(self.samples)} / 15")
                if len(self.samples)==15:
                    name,key = self.recording
                    self.library[name] = {"samples":self.samples,"key":key}
                    self.names.configure(values=list(self.library))
                    self.names.set(name)
                    self.recording=False
                    self.persist()
                    self.result.configure(text="Сохранено • проверь жест")
            return
        if not self.library:
            return
        name,score=identify(vector,self.library) if vector else (None,0)
        self.match = f"{name}  ·  {score}%" if name else "Нет совпадения"
        if self.result.cget("text")!=self.match:
            self.result.configure(text=self.match)
        self.actions.hold(self.library[name]["key"] if name and self.enable.get() else None,now)

    def stats(self,hands,fps,now):
        if len(hands)==1 and getattr(hands,"points",None):
            slot = next(iter(hands))
            if hands[slot][0]=="Ладонь":
                p=hands.points[slot]
                self.span=hypot(*(p[9]-p[0]))
                self.span_time=now
        if not self.hud_enabled or not self.thread:
            if self.hud:
                self.hud.withdraw()
            return
        self.history.append(tuple(sorted((k,v[0]) for k,v in hands.items())))
        if now<self.next_stat:
            return
        self.next_stat=now+.16
        if self.hud is None:
            self.hud=tk.Toplevel(self)
            self.hud.overrideredirect(True)
            self.hud.attributes("-topmost",True,"-toolwindow",True)
            self.hud.geometry("+16+16")
            self.readout=tk.Label(self.hud,bg="#191b1d",fg="#f1f3f4",padx=15,pady=9,
                                  font=("Segoe UI",11,"bold"))
            self.readout.pack()
            self.readout.bind("<Button-1>",lambda e:self.pause())
            self.readout.bind("<B1-Motion>",lambda e:self.hud.geometry(f"+{max(0,e.x_root-90)}+{max(0,e.y_root-20)}"))
        if not self.hud.winfo_viewable():
            self.hud.deiconify()
        pose = " · ".join(v[0] for v in hands.values()) or "Нет рук"
        if self.config_data[4]=="learn":
            pose=self.match
        elif getattr(hands,"scores",None):
            pose+=f"  •  Стабильность {round(100*self.history.count(self.history[-1])/len(self.history))}%"
        self.readout.configure(text=f"{self.nav.get()}    {fps:.0f} FPS    {'Пауза' if self.paused else pose}")

    def dispatch(self,mode,hands,now):
        if mode=="practice":
            if self.trainer:
                self.play_frame(hands,now)
            return
        if now-self.last_frame>.32:
            self.actions=Actions()
        self.last_frame=now
        if mode=="learn":
            self.learn(hands,now)
            return
        pose,tip=next(iter(hands.values())) if len(hands)==1 else ("",(.5,.5))
        if mode=="media":
            palms=[p for name,p in hands.values() if name=="Ладонь"]
            self.actions.zoom(hypot(*(np.subtract(*palms))) if len(palms)==2 else None,now)
            action={"Громче":"Громче","Тише":"Тише","ОК":"Воспроизведение","Телефон":"Окна"}.get(pose)
            self.actions.hold(self.hotkeys.get(action),now)
        elif mode=="slides":
            self.actions.slide(pose,tip[0],now,self.hotkeys)
            o=self.overlay
            p=tuple(max(0,min(1,(v-.12)/.76)) for v in tip)
            if pose=="Указатель":
                o.laser(p)
            if pose=="Победа":
                o.tool="Кисть"
                from ink import COLORS
                o.stroke((self.brush.last,p),COLORS[self.brush.color],self.brush.width)
                self.brush.last=p
            else:
                self.brush.last=None
        elif mode=="ink":
            self.overlay.paint(hands,now)
            if self.chosen!=self.brush.color:
                self.choose(self.brush.color,manual=False)
            if self.overlay.autowidth:
                self.size_slider.set(self.brush.width)
                self.resize_brush(self.brush.width)
        else:
            self.control.feed(hands,now)

    def orient(self,hands):
        if not self.lefty or self.config_data[4] not in ("dual","ink"):
            return hands
        out=Hands()
        for k,(label,(x,y)) in hands.items():
            out[1-k]=(label,(x+.50 if k==1 else x-.50,y))
            if k in getattr(hands,"points",{}):
                out.points[1-k]=hands.points[k].copy()
                out.points[1-k][:,0]+=.50 if k==1 else -.50
        return out
