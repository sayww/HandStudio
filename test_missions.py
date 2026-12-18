import unittest
from unittest.mock import patch
import numpy as np
from studio import Hands,feature
from missions import Game


class Campaign(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.game=Game()
        self.block=patch("ctypes.windll.user32.keybd_event",side_effect=AssertionError("real keyboard"))
        self.block.start()
        self.addCleanup(self.block.stop)

    def start(self,key):
        self.game.jump(self.game.ids.index(key))

    def pose(self,right="",left="",x=.695,y=.47,n=5,lx=.25,points=None):
        for _ in range(n):
            self.now+=.04
            h=Hands()
            if right:
                h[0]=(right,(x,y))
                if points is not None:
                    h.points[0]=points
            if left:
                h[1]=(left,(lx,.45))
            self.game.feed(h,self.now)
            if self.game.reward:
                break

    def click(self):
        for left in ["Ладонь","Кулак","Ладонь"]:
            self.pose("Указатель",left,n=4)

    def test_click(self):
        self.start("click")
        self.pose("Указатель","Ладонь")
        self.pose("Указатель","Кулак")
        self.pose()
        self.assertFalse(self.game.reward)
        self.click()
        self.assertTrue(self.game.reward)

    def test_double(self):
        self.start("double")
        self.click()
        self.assertFalse(self.game.reward)
        self.click()
        self.assertTrue(self.game.reward)

    def test_all_shortcuts(self):
        for key,pose in [("right","Рок"),("keyboard","Три"),("tasks","Телефон"),("start","Мизинец"),
                         ("VOLUP","Громче"),("VOLDOWN","Тише"),("PLAY","ОК"),("switch","Телефон")]:
            self.start(key)
            self.pose(pose,n=26)
            self.assertTrue(self.game.reward,key)

    def test_moves(self):
        for key,pose,x,y in [("RIGHT","Ладонь",.04,0),("LEFT","Ладонь",-.04,0),
                            ("up","Победа",0,-.013),("down","Победа",0,.013)]:
            self.start(key)
            for i in range(14):
                self.pose(pose,x=.50+i*x,y=.5+i*y,n=1)
                if self.game.reward: break
            self.assertTrue(self.game.reward,key)

    def test_zoom(self):
        for key,d in [("zoom_in",.15),("zoom_out",-.15)]:
            self.start(key)
            self.pose("Ладонь","Ладонь")
            self.pose("Ладонь","Ладонь",x=.695+d)
            self.assertTrue(self.game.reward)

    def test_palette(self):
        for key,pose in [("next","Указатель"),("prev","Победа")]:
            self.start(key)
            self.pose("",pose,n=12)
            self.assertTrue(self.game.reward)

    def test_user_gesture(self):
        p=np.arange(42).reshape(21,2)*.01
        self.game=Game({"Салют":{"samples":[feature(p*1000)]*4,"key":"CTRL+S"}})
        self.start("custom:Салют")
        self.pose("Ладонь",points=p,n=24)
        self.assertTrue(self.game.reward)

    def test_skip_not_win_or_duplicate(self):
        self.game.skip()
        self.assertEqual(self.game.score,0)
        self.start("PLAY")
        self.pose("ОК",n=23)
        score=self.game.score
        self.start("PLAY")
        self.pose("ОК",n=23)
        self.assertEqual(self.game.score,score)
        self.assertNotEqual(score,0)

    def test_drag(self):
        self.start("drag")
        self.pose("Указатель","Ладонь")
        self.pose("Указатель","Кулак",n=14)
        self.pose("Указатель","Кулак",x=.80,n=9)
        self.pose("Указатель","Ладонь",x=.80)
        self.assertTrue(self.game.reward)

    def test_solo(self):
        for key in ["pinch","carry"]:
            self.start(key)
            self.pose("Указатель",x=.5)
            self.pose("Щипок",x=.5,n=12)
            if key=="carry":
                self.pose("Щипок",x=.67,n=8)
            self.pose("Указатель",x=.5)
            self.assertTrue(self.game.reward,key)

    def test_drawing_and_laser(self):
        for key in ["draw","neon","arrow","mark"]:
            self.start(key)
            for x in np.linspace(.55,.85,20):
                self.pose("Победа" if key=="mark" else "Указатель",x=x,n=1)
            self.pose("Ладонь")
            self.assertTrue(self.game.reward,key)
        self.start("laser")
        self.pose("Указатель",x=.5,n=18)
        self.assertTrue(self.game.reward)

    def test_shapes(self):
        for key in ["circle","square"]:
            self.start(key)
            for t in np.linspace(0,2*np.pi,75):
                x,y=np.cos(t),np.sin(t)
                if key=="square":
                    x,y=np.clip([x*1.6,y*1.6],-1,1)
                self.pose("Указатель",x=.70+.09*x,y=.42+.17*y,n=1)
            self.pose("Ладонь")
            self.assertTrue(self.game.reward,key)

    def test_echo(self):
        self.start("echo")
        p=np.arange(42).reshape(21,2)*.01
        self.pose("Ладонь",points=p,n=34)
        self.assertFalse(self.game.reward)
        self.pose(n=4)
        self.pose("Ладонь",points=p,n=23)
        self.assertTrue(self.game.reward)

    def test_finish_and_resume(self):
        self.start("echo")
        self.game.skip()
        self.assertTrue(self.game.finished)
        self.game.next_missing()
        self.assertEqual(self.game.key,"aim")
        self.pose("Указатель",n=16)
        self.assertTrue(self.game.reward)
        self.now+=2
        self.game.feed({},self.now)
        new=Game(progress=self.game.progress)
        self.assertEqual(new.key,"click")
        self.assertEqual(new.score,100)

    def test_width_and_erase(self):
        self.start("width")
        for d in (.02,.18):
            h=Hands()
            h[1]=("Ладонь",(.2,.3))
            p=np.zeros((21,2))
            p[9]=(.1,0)
            p[8]=(0,d)
            h.points[1]=p
            self.game.feed(h,1+d)
        self.assertTrue(self.game.reward)
        self.start("erase")
        p[9]=(.705,.445)
        self.pose("Ладонь",n=9,points=p)
        self.assertTrue(self.game.reward)

    def test_leading_hand_zones(self):
        h=Hands()
        h[1]=("Указатель",(.195,.47))
        h.points[1]=np.full((21,2),.23)
        out=self.game.prepare(h,True)
        self.assertAlmostEqual(out[0][1][0],.695)
        self.assertNotIn(1,out)

    def test_single_false_click_does_not_count(self):
        self.start("click")
        self.pose("Указатель","Ладонь")
        self.pose("Указатель","Кулак")
        self.pose("Кулак","Ладонь")
        self.assertFalse(self.game.reward)

    def test_controlled_loss(self):
        self.start("double")
        self.click()
        self.now+=2
        self.click()
        self.assertFalse(self.game.reward)
