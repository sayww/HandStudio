"""Run with python test_window.py --gui for the local window checks."""
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless("--gui" in sys.argv, "desktop required")
class Window(unittest.TestCase):
    def test_modes(self):
        from app import Studio
        from studio import MODES, Hands
        from threading import Thread
        import numpy as np
        import tempfile
        from pathlib import Path
        from time import monotonic
        from art import export
        a=Studio()
        a.thread=Thread(target=a.stop_event.wait,daemon=True)
        a.thread.start()
        errors=[]
        a.report_callback_exception=lambda *args: errors.append(args)
        frame=np.zeros((480,640,3),np.uint8)
        try:
            for title,mode in MODES.items():
                a.route(title)
                self.assertEqual(a.config_data[4],mode)
                a.show(frame,Hands(),28,mode,monotonic())
                a.update()
                if mode=="ink":
                    for tool in ["Кисть","Неон","Фигуры","Ластик","Лазер"]:
                        a.tool.set(tool)
                        a.set_tool()
                        for i in range(6):
                            h=Hands()
                            h[0]=("Указатель",(.6+i*.02,.5))
                            a.show(frame,h,28,mode,monotonic())
                        a.show(frame,Hands(),28,mode,monotonic())
                    with tempfile.TemporaryDirectory() as d:
                        path=Path(d)/"test.png"
                        export(a.overlay.c,path,(a.overlay.w,a.overlay.h),None)
                        self.assertGreater(path.stat().st_size,500)
            a.route("Тренировка")
            for level in range(len(a.trainer.levels)):
                a.mission_jump(level)
                a.show(frame,Hands(),28,"practice",monotonic())
                a.update_idletasks()
            from types import SimpleNamespace
            a.mission_jump(a.trainer.ids.index("clear"))
            a.game_key(SimpleNamespace(keycode=67,state=4))
            self.assertFalse(a.trainer.reward)
            a.game_key(SimpleNamespace(keycode=67,state=0))
            self.assertTrue(a.trainer.reward)
            a.mission_jump(len(a.trainer.ids)-1)
            a.trainer.skip()
            a.show(frame,Hands(),28,"practice",monotonic())
            a.route("Художник")
            a.board.set("Белая")
            a.set_tool()
            self.assertEqual(a.overlay.c.cget("bg"),"#010203")
            a.route("Обучение")
            a.name_entry.insert(0,"Тестовая поза")
            a.action_entry.insert(0,"CTRL+S")
            a.record()
            h=Hands()
            h[0]=("Ладонь",(.4,.6))
            h.points[0]=np.arange(42).reshape(21,2)*.01
            with patch.object(a,"persist"):
                start=monotonic()+3
                for i in range(16):
                    a.learn(h,start+i*.16)
            self.assertIn("Тестовая поза",a.library)
            self.assertFalse(a.enable.get())
            a.set_theme("Светлая")
            a.help_window()
            a.update()
            from guide import LESSONS
            for chapter,steps in LESSONS.items():
                for index in range(len(steps)):
                    a.lesson(chapter,index)
                    a.update()
            self.assertFalse(errors,errors)
        finally:
            a.stop_event.set()
            a.destroy()


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
