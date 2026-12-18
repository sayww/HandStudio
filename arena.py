"""Training screen. Draws only on the app's camera canvas."""
import tkinter as tk
import customtkinter as ui
from math import cos,sin,pi
from time import monotonic
from guide import hand
from missions import Game,CHAPTERS
from ink import COLORS

MINT="#7ddac1"
GOLD="#ffda74"
ICE="#86caff"
COPPER="#ffb469"
WHITE="#f0f3ff"
DARK="#17191b"
EDGE="#444b4e"
TINT=[MINT,ICE,"#f77362",GOLD,COPPER,"#ff9974"]


def star(c,x,y,r,color=GOLD):
    coords=[]
    for i in range(10):
        a=i*pi/5-pi/2
        d=r if i%2==0 else .49*r
        coords.extend((x+d*cos(a),y+d*sin(a)))
    c.create_polygon(*coords,fill=color,outline="#fff4c9",width=1)


def text(c,x,y,value,size=14,color=WHITE,anchor="center",**kw):
    c.create_text(x,y,text=value,fill=color,font=("Segoe UI",-size,"bold"),anchor=anchor,**kw)


def render(c,g,w,h,lefty=False):
    if min(w,h)<50:
        return
    now=monotonic()
    hue=TINT[g.chapter]
    k=g.key
    def pos(p):
        return w*(.06+.88*p[0]), 64+(h-128)*(.04+.92*p[1])
    cx,cy=pos((.5,.5))
    r=max(23,min(w*.071,(h-128)*.10))
    for j in range(38):
        x,y=13+(j*191)%max(2,w-26),65+(j*127)%max(2,h-125)
        c.create_oval(x-1,y-1,x+1,y+1,fill="#bcc9cc" if j%5==1 else "#93a2a3",outline="")
    c.create_rectangle(0,0,w,55,fill=DARK,outline="")
    c.create_rectangle(0,h-51,w,h,fill=DARK,outline="")
    if g.finished:
        count=len(g.done)
        full=count==len(g.ids)
        c.create_rectangle(0,0,w,h,fill=DARK,outline="")
        for i,col in enumerate(TINT):
            a=2*pi*i/6+now*.27
            star(c,cx+min(w*.39,205)*cos(a),cy+min(h*.38,150)*sin(a),10,col)
        text(c,cx,cy-65,"ОРБИТА   /   ИТОГИ",14,MINT)
        text(c,cx,cy-17,"Все команды освоены!" if full else "Маршрут завершён",24)
        text(c,cx,cy+23,f"{count} из {len(g.ids)}   •   {g.score} очков",20,GOLD)
        text(c,cx,cy+67,"Можно начать заново" if full else "Нажми «Допройти» в панели слева",14,ICE)
        return
    text(c,16,24,f"{g.index+1:02d} / {len(g.ids):02d}",14,hue,"w")
    text(c,w*.5,24,g.title[:28],17 if w>550 else 14)
    star(c,w-79,24,10)
    text(c,w-14,24,str(g.score),15,GOLD,"e")
    dx=w/len(g.ids)
    for i,key in enumerate(g.ids):
        col=MINT if key in g.done else GOLD if i==g.index else EDGE
        c.create_rectangle(i*dx+1,48,(i+1)*dx-1,52,fill=col,outline="")
    if g.chapter in (0,2):
        iw=min(w,h*4/3)
        sx=w*.5+iw*(.06 if lefty else -.06)
        c.create_line(sx,56,sx,h-52,dash=(3,8),fill="#91a2bc")
        roles=("ЦВЕТ","КИСТЬ") if g.chapter==2 else ("КНОПКА","КУРСОР")
        if lefty:
            roles=roles[::-1]
        for x,t in ((sx/2,roles[0]),((w+sx)/2,roles[1])):
            text(c,x,77,t,12,WHITE)
    if k in ("aim","click","double","drag","pinch","carry","erase","laser"):
        dragging=k in ("drag","carry")
        if dragging:
            px,py=pos(g.port)
            c.create_line(cx,cy,px,py,arrow="last",width=3,fill=COPPER,dash=(5,4))
            c.create_rectangle(px-r,py-r,px+r,py+r,outline=COPPER,fill="#33291e",width=3)
            text(c,px,py,"ПОРТ",12,COPPER)
        on=g.near(g.target)
        for radius,col in ((r+7+3*sin(now*5),ICE),(r,MINT if on else GOLD)):
            c.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,outline=col,width=2)
        c.create_oval(cx-r+3,cy-r+3,cx+r-3,cy+r-3,fill=DARK,outline="")
        star(c,*(pos(g.point) if dragging and g.holding and g.point else (cx,cy)),r*.65)
        if g.point:
            x,y=pos(g.point)
            color="#ff6166" if k=="laser" else WHITE
            d=19 if k=="erase" else 8
            c.create_oval(x-d,y-d,x+d,y+d,fill=color if k!="erase" else "",outline=DARK if k!="erase" else color,width=3)
            c.create_oval(x-d-3,y-d-3,x+d+3,y+d+3,outline=color)
    elif k in ("draw","neon","circle","square","arrow","mark","clear"):
        a=min(w*.21,(h-128)*.29)
        if k in ("square","circle"):
            fn=c.create_rectangle if k=="square" else c.create_oval
            fn(cx-a,cy-a,cx+a,cy+a,outline=WHITE,width=2,dash=(5,6))
        else:
            c.create_line(cx-1.6*a,cy,cx+1.6*a,cy,fill=WHITE,dash=(6,6),width=2,arrow="last")
        if k=="clear" and not g.reward:
            c.create_line(cx-a,cy+a*.3,cx,cy-a*.4,cx+a,cy+a*.4,smooth=True,width=8,fill=GOLD)
        if len(g.path)>1:
            coords=[v for p in g.path for v in pos(p)]
            if k=="neon":
                c.create_line(*coords,width=13,fill="#0e666e")
            c.create_line(*coords,width=5,fill=WHITE if k=="neon" else MINT,capstyle="round")
    elif k in ("next","prev","width"):
        if k=="width":
            c.create_line(cx-86,cy,cx+86,cy,width=max(2,g.meter*24),fill=GOLD,capstyle="round")
        else:
            for i,col in enumerate(COLORS):
                x=cx+(i-3)*min(48,w*.109)
                c.create_oval(x-14,cy-14,x+14,cy+14,fill=col,outline=DARK)
                if i==g.brush.color:
                    c.create_oval(x-20,cy-20,x+20,cy+20,outline=WHITE,width=3)
            text(c,cx,cy+43,"ВПЕРЁД  →" if k=="next" else "←  НАЗАД",15)
    else:
        icons={"up":"↑","down":"↓","right":"ПКМ","keyboard":"A Б В","start":"Пуск","tasks":"▣  ▣",
               "LEFT":"←  01","RIGHT":"03  →","VOLUP":"＋","VOLDOWN":"−","PLAY":"▶  Ⅱ","switch":"Alt ⇄ Tab",
               "zoom_in":"←   →","zoom_out":"→   ←","echo":"?"}
        radius=min(73,h*.16)
        c.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,fill=DARK,outline=EDGE,width=4)
        c.create_arc(cx-radius,cy-radius,cx+radius,cy+radius,start=90,extent=-359*max(.02,g.meter),width=5,outline=hue,style="arc")
        text(c,cx,cy,icons.get(k,"✦"),22 if k=="switch" else 29,hue)
    if g.reward:
        a=1-clamped((g.reward-now)/1.35)
        for j in range(12):
            angle=j*pi/6
            radius=55+a*90
            star(c,cx+radius*cos(angle),cy+radius*sin(angle),6,TINT[j%6])
        results={"VOLUP":"Громкость  +","VOLDOWN":"Громкость  −","PLAY":"Музыка играет",
                 "RIGHT":"Слайд  03","LEFT":"Слайд  01","keyboard":"Клавиатура открыта",
                 "start":"Меню открыто","tasks":"Все окна","switch":"Окно переключено",
                 "zoom_out":"Карта отдалена","zoom_in":"Карта приближена",
                 "double":"Шлюз открыт","drag":"Груз доставлен","carry":"Спутник на месте",
                 "right":"Меню открыто","up":"Высота набрана","down":"Посадка успешна",
                 "arrow":"Курс задан","echo":"Код принят","next":"Небо","prev":"Лимон"}
        result=results.get(k,"Отлично!")
        if g.index==len(g.ids)-1 or g.levels[g.index+1][0]!=g.chapter:
            result="Глава пройдена" if all(row[1] in g.done for row in g.levels if row[0]==g.chapter) else "Конец главы"
        c.create_rectangle(cx-145,cy-26,cx+145,cy+26,fill=DARK,outline=MINT,width=2)
        text(c,cx,cy,result,18,MINT)
    msg=g.feedback or ("Покажи руки в кадре" if not g.hands else "  •  ".join(v[0] for v in g.hands.values()))
    c.create_rectangle(16,h-49,w-16,h-45,fill=EDGE,outline="")
    c.create_rectangle(16,h-49,16+(w-32)*(1 if g.reward else g.meter),h-45,fill=hue,outline="")
    text(c,cx,h-24,msg,14,WHITE,width=w-30,justify="center")


def clamped(v):
    return min(1,max(0,v))


class Flight:
    def setup_flight(self):
        self.game_progress=self.prefs.get("campaign",{})
        box=self.flight=ui.CTkFrame(self.mode_box,fg_color=DARK,corner_radius=5)
        self.chapter=ui.CTkOptionMenu(box,values=list(CHAPTERS),command=self.to_chapter,
                                      text_color=WHITE,fg_color="#34383b",button_color="#464d50")
        self.chapter.pack(fill="x",padx=9,pady=(10,6))
        self.demo=tk.Canvas(box,width=220,height=107,bg=DARK,highlightthickness=0)
        self.demo.pack()
        self.cue=ui.CTkLabel(box,text="",justify="left",wraplength=224,font=("Segoe UI",14),text_color=WHITE)
        self.cue.pack(padx=10,pady=4)
        self.scoreboard=ui.CTkLabel(box,text="",text_color=MINT,font=("Segoe UI",13,"bold"))
        self.scoreboard.pack()
        row=ui.CTkFrame(box,fg_color="transparent")
        row.pack(fill="x",padx=8,pady=5)
        for title,fn in [("←",lambda:self.mission_jump(self.trainer.index-1)),("Заново",lambda:self.mission_jump(self.trainer.index)),("Пропуск",self.pass_level)]:
            ui.CTkButton(row,text=title,width=48 if title=="←" else 78,command=fn,fg_color="transparent",hover_color="#363a3c",border_color="#474b4d",border_width=1,text_color=WHITE).pack(side="left",expand=True)
        self.resume_btn=ui.CTkButton(box,text="Допройти",command=self.resume_game,text_color=WHITE,hover_color="#464b4f",fg_color="#34383b")
        self.resume_btn.pack(fill="x",padx=10,pady=(2,10))
        self.drawn_step=None

    def mission_jump(self,index):
        self.trainer.jump(index)
        self.sync_game()

    def to_chapter(self,name):
        i=CHAPTERS.index(name)
        self.mission_jump(next(j for j,r in enumerate(self.trainer.levels) if r[0]==i))

    def pass_level(self):
        self.trainer.skip()
        self.sync_game()

    def resume_game(self):
        g=self.trainer
        if len(g.done)==len(g.ids):
            g.done.clear()
        g.next_missing()
        self.sync_game()

    def sync_game(self):
        g=self.trainer
        state=(g.index,g.score,g.finished,self.lefty)
        if state==self.drawn_step:
            return
        self.drawn_step=state
        self.chapter.set(CHAPTERS[g.chapter])
        g.gain=self.speed
        g.control.gain=self.speed
        self.context.configure(text=f"Орбита. Глава {g.chapter+1} из 6")
        self.scoreboard.configure(text=f"{len(g.done)} из {len(g.ids)}   ·   {g.score} очков")
        self.resume_btn.configure(text="Новая игра" if len(g.done)==len(g.ids) else "Допройти")
        self.cue.configure(text=g.hint if not g.finished else "Выбери главу для повтора или продолжи маршрут.")
        c=self.demo
        c.delete("all")
        if g.finished or g.key=="clear":
            text(c,110,52,"★" if g.finished else "C",50,GOLD)
            return
        left,right=g.left,g.right
        if self.lefty and g.chapter in (0,2):
            left,right=right,left
        if g.chapter not in (0,2) and left is None:
            poses=[(110,right,MINT,1)]
        else:
            poses=[(58,left,COPPER,-1),(162,right,MINT,1)]
        for x,p,color,side in poses:
            if p is None:
                text(c,x,44,"—" if len(poses)>1 else "?",24,ICE)
            elif p in ("pinch","ok","up","down"):
                c.create_text(x,43,text={"pinch":"🤏","ok":"👌","up":"👍","down":"👎"}[p],font=("Segoe UI Emoji",-54),fill=color)
            else:
                hand(c,x,p,color,side)
            text(c,x,99,("Левая" if side<0 else "Правая") if len(poses)>1 else "Одна рука",11,color)

    def play_frame(self,hands,now):
        g=self.trainer
        g.feed(g.prepare(hands,self.lefty),now)
        self.sync_game()
