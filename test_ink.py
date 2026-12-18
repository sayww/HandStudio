import unittest

from ink import Brush
from controls import TwoHands


class DrawingTests(unittest.TestCase):
    def setUp(self):
        self.b = Brush()
        self.right = {0: ("Указатель", (.72, .4))}

    def test_separate_strokes(self):
        self.assertIsNone(self.b.step(self.right, 0)[0])
        self.assertIsNotNone(self.b.step(self.right, .04)[0])
        self.assertIsNone(self.b.step({1: ("Ладонь", (.2, .4))}, .08))
        self.assertIsNone(self.b.step(self.right, .12)[0])
        self.assertIsNone(self.b.step(self.right, .60)[0])

    def test_next_previous_and_lock(self):
        both = {**self.right, 1: ("Указатель", (.2, .4))}
        for i in range(20):
            self.assertIsNone(self.b.step(both, i*.05))
        self.assertEqual(self.b.color, 4)
        for i in range(6):
            self.b.step({1: ("Ладонь", (.2, .4))}, 1+i*.05)
        for i in range(12):
            self.b.step({1: ("Победа", (.2, .4))}, 1.3+i*.05)
        self.assertEqual(self.b.color, 3)
        self.assertIsNone(self.b.step(self.right, 1.91)[0])

    def test_wrap_and_short_gesture(self):
        self.b.color = 0
        for i in range(3):
            self.b.step({1: ("Победа", (.2, .4))}, i*.1)
        self.assertEqual(self.b.color, 0)
        for i in range(3,6):
            self.b.step({1: ("Победа", (.2, .4))}, i*.1)
        self.assertEqual(self.b.color, 6)

    def test_quality(self):
        from vision import Quality
        q = Quality()
        self.assertEqual(q.choose("Авто", 20), 480)
        for _ in range(35):
            q.choose("Авто", 21)
        self.assertEqual(q.limit, 320)
        for _ in range(150):
            q.choose("Авто", 29)
        self.assertEqual(q.limit, 480)
        self.assertEqual(q.choose("Эконом", 25), 320)
        self.assertEqual(q.choose("Качество", 25), 640)

    def test_v_no_longer_draws(self):
        self.assertIsNone(self.b.step({1: ("Победа", (.2, .4))}, .1))

    def test_fist_never_suspends_pointer(self):
        events = []
        c = TwoHands(lambda *e: events.append(e))
        for i in range(40):
            c.feed({0: ("Кулак", (.7, .4))}, i*.04)
        c.feed({0: ("Указатель", (.7, .4))}, 1.6)
        self.assertEqual(events[-1][0], "move")
