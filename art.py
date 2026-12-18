"""Drawing tools, independent of the screen contents."""
from math import hypot,atan2,cos,sin
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageColor


def pen_width(d):
    return int(max(2,min(24,round(2+16*d))))


def recognize(points):
    if len(points)<2:
        return
    a = np.array(points,dtype=np.float32)
    x,y = a.min(axis=0)
    w,h = a.max(axis=0)-[x,y]
    length = cv2.arcLength(a,False)
    gap = hypot(*(a[-1]-a[0]))
    if gap>45 and gap>.93*length:
        return "arrow", (*points[0],*points[-1])
    if min(w,h)<30 or gap>.30*max(w,h) or length>5.5*max(w,h):
        return
    corners = cv2.approxPolyDP(a,.04*length,True)
    ratio = cv2.contourArea(a)/(w*h)
    if len(corners)==4 and ratio>.78:
        return "rectangle",(x,y,x+w,y+h)
    if .59<ratio<.90 and len(corners)>=5:
        return "oval",(x,y,x+w,y+h)


def glow(hexcolor,scale):
    return "#%02x%02x%02x"%tuple(round(c*scale) for c in ImageColor.getrgb(hexcolor))


def export(canvas,path,size,background):
    image = Image.new("RGBA",size,background or (0,0,0,0))
    draw = ImageDraw.Draw(image)
    for i in canvas.find_withtag("ink"):
        coords = canvas.coords(i)
        kind = canvas.type(i)
        color = canvas.itemcget(i,"fill") or canvas.itemcget(i,"outline")
        width = max(1,round(float(canvas.itemcget(i,"width"))))
        if kind=="line":
            draw.line(coords,fill=color,width=width)
            if canvas.itemcget(i,"arrow")=="last":
                x,y = coords[-2:]
                angle = atan2(coords[1]-y,coords[0]-x)
                draw.polygon([(x,y)]+[(x+25*cos(angle+t),y+25*sin(angle+t)) for t in (-.45,.45)],fill=color)
        elif kind in ("oval","rectangle"):
            method = draw.ellipse if kind=="oval" else draw.rectangle
            method(coords,fill=canvas.itemcget(i,"fill") or None,outline=color,width=width)
    image.save(path,"PNG")


class Tools:
    def setup_art(self):
        self.tool = "Кисть"
        self.background = None
        self.path = []
        self.autowidth = False
        self.old = None

    def board(self,kind):
        self.background = {"Белая":"#ffffff","Чёрная":"#11131b"}.get(kind)
        self.board_view(False)

    def board_view(self,fullscreen):
        color = self.background if fullscreen and self.background else "#010203"
        if self.c.cget("bg")!=color:
            import ctypes
            user=ctypes.windll.user32
            flags=user.GetWindowLongW(self.hwnd,-20)
            user.SetWindowLongW(self.hwnd,-20,(flags|32) if color=="#010203" else (flags & ~32))
            self.c.configure(bg=color)

    def finish(self):
        if self.path and self.strokes:
            result = recognize(self.path)
            if result:
                kind,coords = result
                tag = self.strokes[-1]
                self.c.delete(tag)
                opts = dict(width=self.old[1],tags=("ink",tag))
                if kind=="arrow":
                    self.c.create_line(*coords,fill=self.old[0],arrow="last",arrowshape=(20,26,10),**opts)
                else:
                    method = self.c.create_oval if kind=="oval" else self.c.create_rectangle
                    method(*coords,outline=self.old[0],**opts)
        self.path.clear()

    def laser(self,point):
        c = self.c
        c.delete("dot")
        if point is None:
            return
        x,y = point[0]*self.w,point[1]*self.h
        for r,color in [(12,"#e03554"),(6,"#ff8595"),(3,"white")]:
            item = c.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="",tags="trace")
            c.after(120 if r>6 else 260,lambda i=item:c.delete(i))

    def stroke(self,segment,color,width):
        c = self.c
        if not segment:
            self.finish()
            return
        old,p = segment
        x,y = round(p[0]*(self.w-1)),round(p[1]*(self.h-1))
        if self.tool=="Лазер":
            self.laser(p)
            return
        if old is None or not self.strokes:
            self.finish()
            self.strokes.append(f"s{self.serial}")
            self.serial += 1
        tags = ("ink",self.strokes[-1])
        if self.tool=="Фигуры":
            self.path.append((x,y))
            self.old = color,width
        if old is None:
            r = width/2
            c.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="",tags=tags)
            return
        a,b = round(old[0]*(self.w-1)),round(old[1]*(self.h-1))
        if (a,b)==(x,y):
            return
        layers = [(width,color)]
        if self.tool=="Неон":
            layers = [(width+10,glow(color,.38)),(width+5,glow(color,.77)),(width,color),(max(1,width//3),"white")]
        for size,tint in layers:
            c.create_line(a,b,x,y,width=size,fill=tint,capstyle="round",tags=tags)

    def erase_palm(self,points):
        if points is None:
            return
        a,b = points[9]
        x = self.w*max(0,min(1,(a-.48)/.45))
        y = self.h*max(0,min(1,(b-.10)/.69))
        self.c.delete("eraser")
        for item in self.c.find_overlapping(x-28,y-28,x+28,y+28):
            tags = self.c.gettags(item)
            if "ink" in tags and tags[1] in self.strokes:
                self.strokes.remove(tags[1])
                self.c.delete(tags[1])
        self.c.create_oval(x-28,y-28,x+28,y+28,outline="#ff8e88",width=3,tags="eraser")
