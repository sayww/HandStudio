import unittest
from controls import Controller


class GestureTest(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.c = Controller(lambda *args: self.events.append(args))
        self.now = 0

    def pose(self, name, frames=5, x=.5, y=.5):
        for _ in range(frames):
            self.now += .04
            self.c.feed({0: (name, (x, y))}, self.now)

    def test_fist_does_not_pause(self):
        self.pose("Кулак", 30)
        self.pose("Указатель")
        self.assertEqual(self.events[-1][0], "move")

    def test_click_and_drag(self):
        self.pose("Ладонь", 20)
        self.pose("Указатель")
        self.pose("Щипок")
        self.pose("Указатель")
        self.assertEqual(self.events, [("move", .5, (.5-.12)/.7), ("down",), ("up",)])
        self.pose("Щипок", 11)
        self.pose("Щипок", x=.6)
        self.assertEqual(self.events[-1][0], "move")
        self.c.feed({}, self.now+.04)
        self.assertEqual(self.events[-1], ("up",))
        self.c.watchdog(self.now+1)
        self.assertFalse(self.c.down)

    def test_shortcuts(self):
        self.pose("Ладонь", 20)
        for label, key in self.c.commands.items():
            self.pose("Указатель")
            self.pose(label, 45)
            self.assertEqual(self.events.count((key,)), 1)
        self.pose("Победа")
        self.pose("Победа", y=.45)
        self.assertEqual(self.events[-1], ("wheel", 1))

    def test_stalled_camera(self):
        self.pose("Ладонь", 20)
        self.pose("Указатель")
        self.pose("Щипок")
        self.c.watchdog(self.now+.4)
        self.assertFalse(self.c.down)
        self.assertEqual(self.events[-1], ("up",))
