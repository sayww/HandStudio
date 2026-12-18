import unittest
from controls import TwoHands
from missions import Game
from vision import zones


class DualTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.control = TwoHands(lambda *e: self.events.append(e))
        self.now = 0
        self.pose("Ладонь", n=20)
        self.pose()

    def pose(self, right="Указатель", left="Ладонь", n=4, x=.695):
        for _ in range(n):
            self.now += .04
            hands = {0: (right, (x, .484))}
            if left:
                hands[1] = (left, (.2, .5))
            self.control.feed(hands, self.now)

    def test_click(self):
        for _ in range(2):
            self.pose(left="Кулак", x=.75)
            self.pose()
        self.assertEqual([e[0] for e in self.events], ["move","down","up","down","up"])

    def test_drag(self):
        self.pose(left="Кулак", n=14)
        self.pose(left="Кулак", x=.82)
        self.assertEqual(self.events[-1][0], "move")
        self.pose(left=None)
        self.assertIn(("up",), self.events)
        self.pose(left="Кулак")
        self.assertFalse(self.control.down)

    def test_right_pinch_ignored(self):
        self.pose("Щипок")
        self.assertNotIn(("down",), self.events)

    def test_training(self):
        game = Game()
        game.jump(game.ids.index("click"))
        self.control = game
        self.pose()
        self.pose(left="Кулак")
        self.pose()
        self.assertEqual(game.score,100)

    def test_zones(self):
        import numpy as np
        a, b = np.array([[30, 50]]), np.array([[90, 50]])
        self.assertEqual(zones([b, a], 100), [0, 1])
        self.assertEqual(zones([a, b], 100), [1, 0])
        self.assertEqual(zones([a, a], 100), [None, None])
