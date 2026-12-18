"""Hand Studio desktop palette, navigation and viewfinder."""
import customtkinter as ui

BASE = ("#eef0f1","#191b1d")
SURFACE = ("#ffffff","#222527")
INK = ("#202427","#f3f4f4")
SUBTLE = ("#525b60","#b2b9bc")
RULE = ("#c5cccf","#44494b")
HOVER = ("#e0e5e7","#34393b")
SELECT = ("#ffffff","#4b5255")
ACCENT = ("#a85208","#ffb469")
AMBER = "#ffb469"
SKY = "#7ecce7"
DARK = "#141617"


def apply_theme():
    theme = ui.ThemeManager.theme
    theme["CTk"].update(fg_color=BASE)
    theme["CTkToplevel"].update(fg_color=BASE)
    theme["CTkFrame"].update(fg_color=SURFACE,top_fg_color=SURFACE,corner_radius=5)
    theme["CTkButton"].update(corner_radius=5,fg_color="transparent",border_color=RULE,
                              hover_color=HOVER,text_color=INK,text_color_disabled=("#83898b","#81878a"))
    theme["CTkLabel"].update(text_color=INK)
    theme["CTkEntry"].update(border_width=1,fg_color=BASE,border_color=RULE,text_color=INK,
                             placeholder_text_color=SUBTLE)
    theme["CTkSegmentedButton"].update(fg_color=("#e1e5e6","#191b1c"),
        unselected_color=("#e1e5e6","#191b1c"),selected_color=SELECT,corner_radius=5,
        selected_hover_color=("#f9fafa","#555b5e"),unselected_hover_color=("#d3dadd","#303537"),
        text_color=INK,border_width=3)
    theme["CTkOptionMenu"].update(fg_color=HOVER,button_color=HOVER,button_hover_color=RULE,
                                  text_color=INK,corner_radius=5)
    theme["CTkSwitch"].update(fg_color=RULE,progress_color=("#ac5511","#d78c43"),
                               text_color=INK,button_color=("#41484a","#ffffff"),button_hover_color=("#292d2f","#fbebdc"))
    theme["CTkSlider"].update(fg_color=RULE,progress_color=ACCENT,button_color=ACCENT,
                               button_hover_color=("#8a460c","#ffc68e"))
    theme["CTkFont"]["family"]="Segoe UI"


class Tabs(ui.CTkFrame):
    def __init__(self,parent,values,command):
        super().__init__(parent,fg_color="transparent",corner_radius=0)
        self.items={}
        self.value=None
        for i,name in enumerate(values):
            self.columnconfigure(i,weight=1,uniform="tab")
            b=ui.CTkButton(self,text=name,width=1,height=34,corner_radius=4,
                           font=("Segoe UI",14),command=lambda n=name: command(n))
            b.grid(row=0,column=i,sticky="ew",padx=2,pady=(0,3))
            rule=ui.CTkFrame(self,height=2,width=1,fg_color=RULE,corner_radius=0)
            rule.grid(row=1,column=i,sticky="ew")
            self.items[name]=b,rule

    def set(self,value):
        self.value=value
        for name,(b,rule) in self.items.items():
            b.configure(text_color=ACCENT if name==value else SUBTLE)
            rule.configure(fg_color=ACCENT if name==value else RULE)

    def get(self):
        return self.value

    def configure(self,**kwargs):
        if "state" in kwargs:
            state=kwargs.pop("state")
            for b,_ in self.items.values():
                b.configure(state=state)
        if kwargs:
            super().configure(**kwargs)


def viewfinder(c,x,y,status,mode,lefty):
    """The same five landmark chains that appear in the live camera preview."""
    for sx in (-1,1):
        for sy in (-1,1):
            a=x+sx*(x-20)
            b=y+sy*(y-20)
            c.create_line(a-sx*17,b,a,b,a,b-sy*17,width=2,fill="#414749")
    scale=min(1.15,max(.45,(y-63)/107))
    center=y-34
    def xy(p):
        return x+p[0]*scale*(-1 if lefty else 1),center+p[1]*scale
    wrist=(1,69)
    fingers=[
        [(-27,43),(-44,22),(-56,4),(-70,-5)],
        [(-25,1),(-32,-32),(-36,-51),(-38,-68)],
        [(-3,-8),(-4,-43),(-4,-68),(-4,-85)],
        [(19,-2),(24,-34),(27,-54),(30,-71)],
        [(39,9),(48,-14),(53,-29),(57,-40)]]
    for chain in [[wrist]+fingers[0],[wrist]+[f[0] for f in fingers[1:]]+[wrist]]+fingers[1:]:
        c.create_line(*[v for p in chain for v in xy(p)],fill="#abb6b8",width=2)
    for p in [wrist]+[p for f in fingers for p in f]:
        a,b=xy(p)
        r=4 if p==wrist or any(p==f[-1] for f in fingers) else 3
        c.create_oval(a-r,b-r,a+r,b+r,fill=AMBER if r==4 else "#d2dadb",outline=DARK)
    txt=status
    if status.startswith("Выберите режим"):
        txt={"ink":"Рисование поверх экрана","slides":"Управление слайдами","media":"Управление воспроизведением","learn":"Запись своего жеста","solo":"Управление одной рукой","dual":"Управление двумя руками"}.get(mode,"Просмотр с камеры")
    c.create_text(x,center+scale*77+28,text=txt,fill="#f3f4f4",font=("Segoe UI",-18,"bold"),
                  width=max(90,2*x-64),justify="center")
    if status.startswith("Выберите режим"):
        c.create_text(x,center+scale*77+58,text="Нажмите «Запустить», чтобы увидеть изображение",
                      fill="#abb4b6",font=("Segoe UI",-14))
