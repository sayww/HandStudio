"""Illustrated reference and live practice overlay."""
import tkinter as tk
import customtkinter as ui

AMBER, SKY, TEXT, PANEL = "#ffb469", "#7ecce7", "#f0f4f7", "#242729"


def hand(canvas, x, fingers, color, side=1):
    """Draw a palm with four individually extended or curled fingers."""
    def stroke(a, b, c, d, width, shade):
        canvas.create_line(x+side*a, b, x+side*c, d, width=width,
                           fill=shade, capstyle="round", tags="hand")
    stroke(0, 62, 0, 78, 28, color)
    stroke(-7, 51, 7, 51, 38, color)
    for i, tip in enumerate((16, 9, 14, 23)):
        dx = -18+12*i
        if str(i+1) in fingers:
            stroke(dx, 46, dx*1.22, tip, 10, color)
        else:
            stroke(dx, 35, dx, 48, 12, PANEL)
            stroke(dx, 35, dx, 48, 9, color)
    if "t" in fingers:
        stroke(-17, 58, -37, 39, 12, color)
    else:
        stroke(-22, 57, 0, 51, 14, PANEL)
        stroke(-22, 57, 0, 51, 10, color)


LESSONS = {
    "Две руки": [
        ("1   Покажи ладони", "t1234", "t1234", "Подержи обе ладони секунду.\nДержи запястья по разные стороны линии."),
        ("2   Наведи курсор", "t1234", "1", "Веди правым указательным пальцем.\nЛевую ладонь оставь открытой."),
        ("3   Нажми", "", "1", "Сожми левую руку в кулак.\nКурсор на мгновение замрёт."),
        ("4   Отпусти", "t1234", "1", "Раскрой левую ладонь. Клик готов!\nДля двойного клика повтори 3 и 4."),
        ("Перетащи", "", "1", "Держи левый кулак полсекунды.\nДвигай правой. Раскрой левую."),
        ("Пауза", None, None, "Нажми «Пауза» вверху окна.\n«Продолжить» вернёт управление.")],
    "Рисование": [
        ("1   Рисуй правой", None, "1", "Выбери «Художник» и запусти камеру.\nВеди правым указательным пальцем."),
        ("2   Оторви кисть", None, "t1234", "Раскрой правую ладонь.\nНовая линия начнётся отдельно."),
        ("→   Следующий цвет", "1", None, "Слева покажи указательный палец.\nДержи чуть меньше полусекунды."),
        ("←   Предыдущий цвет", "12", None, "Слева покажи два пальца буквой V.\nДержи чуть меньше полусекунды."),
        ("Ещё один шаг", "t1234", None, "Раскрой левую ладонь на миг.\nЗатем снова покажи один или два пальца."),
        ("Очистить экран", None, None, "Нажми C или русскую С без Ctrl.\nУбери кисть и начни новый штрих.")],
    "Ещё команды": [
        ("Прокрутка", None, "12", "Два пальца буквой V.\nВеди их вверх или вниз."),
        ("Правый клик", None, "14", "Указательный и мизинец.\nДержи полсекунды."),
        ("Клавиатура", None, "123", "Три средних пальца на секунду.\nПовтори, чтобы закрыть."),
        ("Пуск", None, "4", "Подними только мизинец.\nДержи секунду."),
        ("Все окна", None, "t4", "Большой и мизинец в стороны.\nДержи секунду."),
        ("Новая команда", None, "1", "Между командами показывай\nуказательный палец.")],
    "Одна рука": [
        ("1   Начни", None, "t1234", "Выбери «Одна рука» в приложении.\nПокажи ладонь на секунду."),
        ("2   Наведи", None, "1", "Вытяни указательный палец.\nПодведи курсор к цели."),
        ("3   Щипок", None, "pinch", "Коснись кончиком большого пальца\nкончика указательного."),
        ("4   Отпусти", None, "1", "Разведи пальцы и снова укажи\nна цель. Клик готов.")],
}


LESSONS["Рисование"].extend([
    ("Фигуры",None,"1","Выбери «Фигуры» и обведи круг или квадрат.\nРаскрой ладонь. Прямая превратится в стрелку."),
    ("Ластик",None,"t1234","Включи «Ластик». Проведи ладонью по линии.\nСотрётся весь штрих, которого коснулся круг."),
    ("Ширина","pinch","1","Включи «Толщина пальцами». Меняй расстояние между большим и указательным пальцами второй руки.")])
LESSONS["Слайды"]=[
    ("Вперёд",None,"t1234","Перейди в окно слайдов. Быстро проведи раскрытой ладонью вправо на треть кадра."),
    ("Назад",None,"t1234","Проведи ладонью влево. Перед следующим взмахом подожди секунду."),
    ("Лазер",None,"1","Веди указательным пальцем. Красный след исчезает сам."),
    ("Пометка",None,"12","Покажи V и веди кистью. Опусти руку, чтобы закончить линию. C сотрёт пометки.")]
LESSONS["Медиа"]=[
    ("Громче",None,"up","Большой палец вверх. Удерживай чуть дольше полусекунды и опусти руку."),
    ("Тише",None,"down","Большой палец вниз. Удерживай чуть дольше полусекунды и опусти руку."),
    ("Пуск и пауза",None,"pinch","Соедини большой и указательный пальцы в кольцо. Остальные три выпрями."),
    ("Увеличить","t1234","t1234","Разведи две открытые ладони в стороны. Работает в окнах с масштабом по Ctrl и плюсу."),
    ("Уменьшить","t1234","t1234","Сблизь открытые ладони. Не перекрывай одну другой."),
    ("Сменить окно",None,"t4","Покажи телефон большим пальцем и мизинцем. По умолчанию сработает Alt+Tab.")]
LESSONS["Свои жесты"]=[
    ("Создай",None,"123","Открой «Обучение», запусти камеру и введи название позы и клавиши. Например, CTRL+S."),
    ("Запиши",None,"123","Нажми «Записать». Через две секунды покажи одну руку. Слегка поворачивай её, сохраняя позу."),
    ("Проверь",None,"123","После 15 примеров проверь совпадение. Включай «Выполнять команды» только для готовых жестов.")]


def guide(app):
    from math import sin,pi
    win = ui.CTkToplevel(app)
    win.title("Hand Studio   /   Путеводитель")
    win.geometry("824x558")
    win.minsize(768,525)
    win.transient(app)
    win.configure(fg_color="#191b1d")
    win.bind("<Escape>",lambda e:win.destroy())
    side = ui.CTkFrame(win,fg_color="#242729",corner_radius=5,width=192)
    side.pack(side="left",padx=(14,6),pady=14,fill="y")
    side.pack_propagate(False)
    ui.CTkLabel(side,text="Жесты",text_color=TEXT,font=("Segoe UI",24,"bold")).pack(anchor="w",padx=18,pady=16)
    main = ui.CTkFrame(win,fg_color="transparent")
    main.pack(fill="both",expand=True,padx=18,pady=20)
    counter = ui.CTkLabel(main,text="",text_color=AMBER,font=("Segoe UI",13,"bold"))
    counter.pack(anchor="w")
    title = ui.CTkLabel(main,text="",text_color=TEXT,font=("Segoe UI",23,"bold"))
    title.pack(anchor="w",pady=(0,8))
    c=tk.Canvas(main,bg="#242729",height=235,highlightthickness=0)
    c.pack(fill="x")
    desc=ui.CTkLabel(main,text="",wraplength=515,justify="left",text_color=TEXT,font=("Segoe UI",15))
    desc.pack(anchor="w",pady=13)
    foot=ui.CTkFrame(main,fg_color="transparent")
    foot.pack(side="bottom",fill="x")
    state=["",0,0]
    buttons={}
    def change(n):
        page(state[0],(state[1]+n)%len(LESSONS[state[0]]))
    ui.CTkButton(foot,text_color=TEXT,hover_color="#505658",border_width=1,border_color="#52595b",text="Назад",width=100,fg_color="transparent",command=lambda:change(-1)).pack(side="left")
    ui.CTkButton(foot,text_color=TEXT,hover_color="#505658",border_width=1,border_color="#52595b",text="Далее",width=100,fg_color="#414749",command=lambda:change(1)).pack(side="right")
    ui.CTkButton(foot,text_color=TEXT,hover_color="#505658",border_width=1,border_color="#52595b",text="Закрыть",width=100,fg_color="transparent",command=win.destroy).pack()
    win.bind("<Left>",lambda e:change(-1))
    win.bind("<Right>",lambda e:change(1))
    def page(ch,i):
        state[:]=[ch,i,0]
        for name,b in buttons.items():
            b.configure(fg_color="#424749" if ch==name else "transparent")
        t,l,r,h=LESSONS[ch][i]
        counter.configure(text=f"{ch}     {i+1} из {len(LESSONS[ch])}")
        title.configure(text=t.split("   ")[-1])
        if app.lefty and ch in ("Две руки","Рисование","Ещё команды"):
            for a,b in [("прав","лев"),("Прав","Лев"),("слева","справа"),("Слева","Справа")]:
                h=h.replace(a,"~").replace(b,a).replace("~",b)
        desc.configure(text=h)
        paint()
    app.lesson=page
    def paint():
        ch,i,t=state
        heading,l,r,h=LESSONS[ch][i]
        if app.lefty and ch in ("Две руки","Рисование","Ещё команды"):
            l,r=r,l
        c.delete("all")
        w=max(c.winfo_width(),460)
        y=c.winfo_height()/2
        f=(1-sin(t*pi/30+pi/2))/2
        c.create_line(w/2,24,w/2,y*2-24,fill="#4c5153",dash=(4,6))
        for k,(x,p,col,name) in enumerate([(w*.25,l,SKY,"Левая"),(w*.75,r,AMBER,"Правая")]):
            dx=dy=0
            if ch=="Слайды" and i<2 and k:
                dx=(f-.5)*122*(1 if i==0 else -1)
            if ch=="Медиа" and i in (3,4):
                dx=(f-.5)*100*(1 if i==3 else -1)*(1 if k else -1)
            if p in ("1","12") and ("Веди" in h or "веди" in h or "Двигай" in h):
                dx=(f-.5)*85
                dy=sin(f*2*pi)*16
            if heading=="Прокрутка":
                dy=(f-.5)*58
            c.create_text(x,20,text=name,font=("Segoe UI",-13,"bold"),fill=col if p is not None else "#9ba3a5")
            if p is None:
                text="Отдыхает" if l is not None or r is not None else ("Клавиша C" if ch=="Рисование" else "Кнопка «Пауза»")
                c.create_text(x,y,text=text,fill="#c3c9cb",font=("Segoe UI",-16))
                continue
            if p in ("pinch","up","down"):
                c.create_text(x,y,text={"up":"👍","down":"👎","pinch":"👌"}[p],font=("Segoe UI Emoji",-82),fill=col)
            else:
                hand(c,0,p,col,1 if k else -1)
                c.scale("hand",0,0,1.35,1.35)
                c.move("hand",x+dx,y-64+dy)
                c.dtag("hand")
            if ch=="Слайды" and i<2:
                c.create_line(x-60,y+72,x+60,y+72,arrow="last" if i==0 else "first",fill=col,width=3)
            else:
                labels={"1":"Указательный","12":"Два пальца","t1234":"Ладонь","":"Кулак","pinch":"Соедини пальцы","123":"Три пальца","t4":"Телефон","14":"Рок","4":"Мизинец","up":"Вверх","down":"Вниз"}
                c.create_text(x,y*2-17,text=labels.get(p,""),font=("Segoe UI",-14,"bold"),fill=col)
        if ch=="Рисование" and i in (2,3):
            cx=w*(.25 if r else .75)
            for k,color in enumerate(("#ffae42","#42e6ad","#2870dc")):
                x=cx+(k-1)*39
                c.create_oval(x-12,y+23,x+12,y+47,fill=color,outline="")
                if k==(1 if f<.5 else (2 if i==2 else 0)):
                    c.create_oval(x-16,y+19,x+16,y+51,outline=TEXT,width=2)
        if ch=="Слайды" and i<2:
            c.create_text(w*.25,y+42,text=("Слайд 2" if f<.5 else ("Слайд 3" if i==0 else "Слайд 1")),fill=AMBER,font=("Segoe UI",-18,"bold"))
        if ch=="Медиа" and i<2:
            x=w*.25-60
            c.create_rectangle(x,y+30,x+120,y+40,fill="#4c5153",outline="")
            c.create_rectangle(x,y+30,x+120*(.2+.65*(f if i==0 else 1-f)),y+40,fill=AMBER,outline="")
        c.create_rectangle(0,y*2-4,w*(i+1)/len(LESSONS[ch]),y*2,outline="",fill=AMBER)
    def tick():
        state[2]+=1
        paint()
        win.after(40,tick)
    for name in LESSONS:
        buttons[name]=ui.CTkButton(side,text=name,anchor="w",text_color=TEXT,height=36,hover_color="#363b3e",command=lambda n=name:page(n,0))
        buttons[name].pack(fill="x",padx=10,pady=2)
    ui.CTkButton(side,text="Тренировка",hover_color="#ffca92",fg_color=AMBER,text_color="#141617",height=36,
                 command=lambda:(win.destroy(),app.practice())).pack(side="bottom",pady=14)
    initial={"ink":"Рисование","learn":"Свои жесты","slides":"Слайды","solo":"Одна рука","media":"Медиа"}.get(app.config_data[4],"Две руки")
    page(initial,0)
    win.after(50,tick)
    win.after(150,win.lift)
