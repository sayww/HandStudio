"""Orbital training campaign. All input sinks are local to the game."""
from math import hypot
from controls import Controller, TwoHands
from studio import Actions, Hands, extra, feature, identify
from ink import Brush, clamp
from art import recognize, pen_width
from vision import gesture

CHAPTERS = ("Пульт корабля", "Одна рука", "Световая кисть", "Навигация", "Радиостанция", "Секретный код")
# key, goal, support hand, dominant hand, cue
LEVELS = [
    [
        ("aim","Захвати звезду",None,"1","Веди белую точку указательным пальцем. Замри внутри кольца."),
        ("click","Запусти двигатель","t1234","1","Наведи точку на звезду. Второй рукой покажи ладонь, сожми кулак и раскрой."),
        ("double","Двойной импульс","", "1","Удерживай курсор на звезде. Дважды сожми и раскрой вторую ладонь."),
        ("drag","Доставь кристалл","", "1","У звезды сожми вторую ладонь. Через полсекунды перетащи звезду в порт и раскрой ладонь."),
        ("up","Набери высоту",None,"12","Покажи V, задержи на миг и подними руку для прокрутки вверх."),
        ("down","Мягкая посадка",None,"12","Покажи V, задержи на миг и опусти руку для прокрутки вниз."),
        ("right","Открой меню",None,"14","Правый клик. Выпрями указательный палец и мизинец на полсекунды."),
        ("keyboard","Вызови клавиатуру",None,"123","Удерживай указательный, средний и безымянный пальцы секунду."),
        ("start","Открой «Пуск»",None,"4","Подними только мизинец и держи секунду."),
        ("tasks","Покажи все окна",None,"t4","Разведи большой палец и мизинец, как телефон. Держи секунду.")
    ],[
        ("pinch","Поймай спутник",None,"pinch","Оставь одну руку. Наведи указательный на звезду. Соедини его с большим и снова выпрями."),
        ("carry","Перенеси спутник",None,"pinch","Наведи на звезду. Держи щипок полсекунды, перемести в порт и разожми.")
    ],[
        ("draw","Проложи маршрут",None,"1","Проведи указательным пальцем длинную линию. Раскрой ладонь, чтобы закончить."),
        ("next","Следующий цвет","1",None,"Покажи один палец второй руки на полсекунды. Кисть отдыхает."),
        ("prev","Предыдущий цвет","12",None,"Покажи V второй рукой на полсекунды."),
        ("width","Настрой толщину","pinch",None,"На второй руке сблизь большой и указательный пальцы, затем разведи. Остальные выпрями."),
        ("neon","Включи неон",None,"1","Неоновая кисть уже выбрана. Проведи линию и раскрой ладонь."),
        ("arrow","Укажи путь",None,"1","Нарисуй прямую линию в любом направлении и раскрой ладонь."),
        ("circle","Обведи планету",None,"1","Нарисуй большой замкнутый круг. Закончи раскрытой ладонью."),
        ("square","Построй шлюз",None,"1","Обведи прямоугольник по углам, вернись в начало и раскрой ладонь."),
        ("erase","Удали помеху",None,"t1234","Ластик уже выбран. Подведи центр открытой ладони к звезде."),
        ("clear","Очисти иллюминатор",None,None,"Нажми C (русскую С) в окне игры. Удалится только учебная линия.")
    ],[
        ("RIGHT","Следующий слайд",None,"t1234","Одна рука. Быстро проведи ладонью вправо на треть кадра."),
        ("LEFT","Предыдущий слайд",None,"t1234","Быстро проведи ладонью влево на треть кадра."),
        ("laser","Наведи лазер",None,"1","Одной рукой наведи красную точку на звезду и задержи."),
        ("mark","Отметь маршрут",None,"12","Покажи V и проведи линию на слайде на треть кадра.")
    ],[
        ("VOLUP","Прибавь громкость",None,"up","Большой палец вверх. Остальные согни. Держи чуть больше полсекунды."),
        ("VOLDOWN","Убавь громкость",None,"down","Направь большой палец вниз и держи чуть больше полсекунды."),
        ("PLAY","Запусти музыку",None,"ok","Соедини большой и указательный в кольцо. Выпрями три остальных и удерживай."),
        ("switch","Переключи окно",None,"t4","Покажи телефон большим пальцем и мизинцем на полсекунды."),
        ("zoom_in","Приблизь карту","t1234","t1234","Покажи две открытые ладони рядом, затем разведи в стороны."),
        ("zoom_out","Отдали карту","t1234","t1234","Покажи две открытые ладони и сблизь их, не перекрывая.")
    ],[
        ("echo","Повтори свой код",None,"123","Покажи одну позу на секунду. Убери руку из кадра и повтори позу.")
    ]
]


class Game:
    def __init__(self, library=None, progress=None):
        self.library = library or {}
        self.levels = [(i,*level) for i,group in enumerate(LEVELS) for level in group]
        for name in self.library:
            self.levels.append((5,"custom:"+name,"Код · "+name,None,None,
                                "Повтори записанный жест «"+name+"». Клавиши не отправляются."))
        self.ids = [row[1] for row in self.levels]
        self.progress = progress if progress is not None else {}
        self.done = set(self.progress.get("done",[])).intersection(self.ids)
        saved = self.progress.get("current")
        self.gain = 1
        self.jump(self.ids.index(saved) if saved in self.ids else 0)
        if len(self.done)==len(self.ids):
            self.finished=True

    @property
    def score(self):
        return 100*len(self.done)

    def save(self):
        self.progress.update(done=sorted(self.done),current=self.key)

    def jump(self,index):
        self.index = index%len(self.ids)
        self.chapter,self.key,self.title,self.left,self.right,self.hint = self.levels[self.index]
        self.finished=False
        self.reward=0
        self.reset()
        self.save()

    def reset(self):
        self.control = (Controller if self.chapter==1 else TwoHands)(self.event)
        self.control.gain = self.gain
        self.actions = Actions(self.event)
        self.brush = Brush()
        self.point = self.since = self.click_time = self.width0 = None
        self.path = []
        self.feedback = ""
        self.samples = []
        self.hidden = False
        self.holding = False
        self.now = self.last = self.meter = 0
        self.hands = Hands()
        self.target=(.5,.5)
        self.port=(.74,.5)


    def skip(self):
        if self.index+1<len(self.ids):
            self.jump(self.index+1)
        else:
            self.finished=True

    def next_missing(self):
        self.jump(next((i for i,k in enumerate(self.ids) if k not in self.done),0))

    def win(self):
        if self.reward or self.finished:
            return
        self.reward = self.now+1.55
        self.feedback = "Повтор пройден" if self.key in self.done else "+100  •  Задание выполнено"
        self.done.add(self.key)
        self.save()
        if self.index+1<len(self.ids):
            self.progress["current"]=self.ids[self.index+1]

    def near(self,goal):
        return self.point is not None and hypot((self.point[0]-goal[0])*1.33,self.point[1]-goal[1])<.115

    def hold(self,ok,duration=.45):
        if not ok:
            self.since=None
            self.meter=0
            return
        if self.since is None:
            self.since=self.now
        self.meter=clamp((self.now-self.since)/duration)
        if self.meter>=1:
            self.win()

    def event(self,action,*args):
        k=self.key
        if action=="move":
            self.point=args
        elif action=="down":
            self.holding=self.near(self.target)
            if not self.holding:
                self.feedback="Сначала наведи точку на звезду"
        elif action=="up":
            held=self.holding
            self.holding=False
            if not held or self.hands.get(0,("",))[0]!="Указатель":
                return
            if self.chapter==0 and self.hands.get(1,("",))[0]!="Ладонь":
                return
            if k in ("drag","carry"):
                if self.near(self.port):
                    self.win()
                else:
                    self.feedback="Подержи дольше и доведи до порта"
            elif self.near(self.target) and k in ("click","pinch","double"):
                if k=="double" and (self.click_time is None or self.now-self.click_time>.85):
                    self.click_time=self.now
                    self.feedback="Ещё один клик!"
                else:
                    self.win()
        elif action=="wheel":
            if (k=="up" and args[0]>0) or (k=="down" and args[0]<0):
                self.win()
        elif action==k or (action,k) in (("CTRL+PLUS","zoom_in"),("CTRL+MINUS","zoom_out")):
            self.win()

    def feed(self,hands,now):
        if self.finished:
            return
        if self.reward:
            if now>=self.reward:
                self.skip()
            return
        if now-self.last>.4 and self.last:
            self.reset()
        self.last=self.now=now
        self.hands=hands
        k=self.key
        pose,tip=next(iter(hands.values())) if len(hands)==1 else ("",(.5,.5))
        if self.chapter<2:
            if self.chapter==1:
                self.hands={0:(pose,tip)} if pose else {}
            self.control.feed(self.hands,now)
            if k=="aim":
                self.hold(hands.get(0,("",))[0]=="Указатель" and self.near(self.target))
            elif k in self.control.commands.values():
                self.meter=clamp((now-self.control.since)/(.45 if k=="right" else .85)) if self.control.commands.get(self.control.pose)==k else 0
            if self.click_time and now-self.click_time>.85 and not self.reward:
                self.feedback="Попробуй два клика быстрее"
                self.click_time=None
            if k in ("click","double","drag","pinch","carry") and not self.reward:
                if self.holding:
                    self.feedback="Веди к порту, затем отпусти" if k in ("drag","carry") else "Отпусти кнопку"
                elif self.near(self.target) and self.click_time is None:
                    if self.chapter==1:
                        self.feedback="Соедини большой и указательный пальцы"
                    elif self.control.ready:
                        self.feedback="Теперь сожми вторую руку"
                    else:
                        self.feedback="Раскрой вторую ладонь"
            if 0 not in self.hands:
                self.point=None
                self.control.pointer=None
        elif self.chapter==2:
            self.artist(hands)
        elif self.chapter==3:
            if k in ("RIGHT","LEFT"):
                self.actions.slide(pose,tip[0],now)
                self.meter=clamp(abs(tip[0]-self.actions.path[0][1])/.23) if self.actions.path else 0
            else:
                self.point=tuple(clamp((v-.12)/.76) for v in tip) if pose==("Указатель" if k=="laser" else "Победа") else None
                if k=="laser":
                    self.hold(self.near(self.target))
                elif self.point:
                    self.path.append(self.point)
                    if len(self.path)>400:
                        self.path=self.path[::2]
                    self.meter=clamp(hypot(self.point[0]-self.path[0][0],self.point[1]-self.path[0][1])/.3)
                    if self.meter>=1:
                        self.win()
                else:
                    self.path.clear()
        elif self.chapter==4:
            if k.startswith("zoom"):
                palms=[p for name,p in hands.values() if name=="Ладонь"]
                d=hypot(palms[0][0]-palms[1][0],palms[0][1]-palms[1][1]) if len(palms)==2 else None
                self.actions.zoom(d,now)
                if d is not None:
                    self.meter=clamp((d-self.actions.base)*(1 if k=="zoom_in" else -1)/.09)
                    self.feedback="Разводи ладони" if k=="zoom_in" else "Сближай ладони"
                else:
                    self.feedback="Покажи две ладони"
            else:
                key={"Громче":"VOLUP","Тише":"VOLDOWN","ОК":"PLAY","Телефон":"switch"}.get(pose)
                self.actions.hold(key,now)
                self.meter=clamp((now-self.actions.since)/.55) if key==k else 0
        else:
            self.code(hands)

    def artist(self,hands):
        k=self.key
        points=getattr(hands,"points",{})
        if k=="clear":
            return
        if k=="erase":
            if 0 in points and hands[0][0]=="Ладонь":
                x,y=points[0][9]
                self.point=(clamp((x-.48)/.45),clamp((y-.10)/.69))
            else:
                self.point=None
            self.hold(self.near(self.target),.15)
            return
        if k=="width":
            if 1 in points and hands[1][0] not in ("Указатель","Победа"):
                p=points[1]
                width=pen_width(hypot(*(p[4]-p[8]))/max(.01,hypot(*(p[0]-p[9]))))
                self.meter=width/24
                if width<=9:
                    self.width0=width
                self.feedback=f"Толщина  {width} px   •   "+("Разведи пальцы" if self.width0 else "Сблизь пальцы")
                if self.width0 and width>=16:
                    self.win()
            return
        line=self.brush.step(hands,self.now)
        if k in ("next","prev"):
            self.meter=self.brush.progress
            if self.brush.locked:
                if self.brush.color==(4 if k=="next" else 2):
                    self.win()
                else:
                    self.feedback="Другой цвет. Раскрой ладонь и повтори"
                    self.brush.color=3
            return
        if line:
            old,self.point=line
            if old is None:
                self.path=[]
                self.feedback=""
            self.path.append(self.point)
            if len(self.path)>600:
                self.path=self.path[::2]
            self.meter=clamp(len(self.path)/22)
        elif self.path and hands.get(0,("",))[0]=="Ладонь":
            shape=recognize([(round(x*480),round(y*360)) for x,y in self.path])
            if k in ("draw","neon"):
                x,y=self.path[0]
                if max(hypot(a-x,b-y) for a,b in self.path)>.24:
                    self.win()
            elif shape and shape[0]=={"circle":"oval","square":"rectangle","arrow":"arrow"}[k]:
                self.win()
            if not self.reward:
                self.feedback="Попробуй ещё раз, медленнее и крупнее"
                self.path=[]
                self.point=None

    def code(self,hands):
        points=getattr(hands,"points",{})
        v=feature(next(iter(points.values()))*1000) if len(points)==1 else None
        lib=self.library
        if self.key=="echo":
            if len(self.samples)<15:
                if v and (not self.samples or self.now-self.sample_time>=.06):
                    self.samples.append(v)
                    self.sample_time=self.now
                self.meter=len(self.samples)/15
                self.feedback=f"Запись позы  •  {len(self.samples)} / 15"
                return
            if not self.hidden:
                self.feedback="Убери руку из кадра"
                if not hands:
                    self.hidden=True
                return
            lib={"echo":{"samples":self.samples}}
            self.feedback="Повтори ту же позу"
        name,score=identify(v,lib) if v else (None,0)
        if name:
            self.feedback=f"Сходство  {score}%"
        self.hold(name==("echo" if self.key=="echo" else self.key[7:]),.55)

    def prepare(self,raw,lefty):
        """Training receives both hands and retains full finger data for every lesson."""
        if self.chapter not in (0,2):
            if self.chapter!=4:
                return raw
            h=Hands()
            for k,(label,tip) in raw.items():
                p=raw.points[k]*[640,480]
                h[k]=(extra(p,label),tip)
            return h
        h=Hands()
        for k,(label,tip) in raw.items():
            p=raw.points[k]
            wrist=1-p[0,0] if lefty else p[0,0]
            role=0 if wrist>.47 else 1 if wrist<.41 else None
            if role is None:
                continue
            if role in h:
                return Hands()
            shift=(.5 if role==0 else -.5) if lefty else 0
            if self.chapter==0 and role==1:
                label=gesture(p*[640,480],True)
            h[role]=(label,(tip[0]+shift,tip[1]))
            h.points[role]=p+[shift,0]
        return h
