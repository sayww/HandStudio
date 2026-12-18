import unittest
from math import cos,sin,pi
from art import recognize, pen_width
class Art(unittest.TestCase):
    def test_shapes(self):
        circle=[(100+50*cos(i*pi/20),100+50*sin(i*pi/20)) for i in range(41)]
        self.assertEqual(recognize(circle)[0],"oval")
        self.assertEqual(recognize([(0,0),(100,0),(100,100),(0,100),(1,1)])[0],"rectangle")
        self.assertEqual(recognize([(0,0),(50,1),(102,2)])[0],"arrow")
        self.assertIsNone(recognize([(0,0),(2,1)]))

    def test_width(self):
        self.assertLess(pen_width(.1),pen_width(1))
        self.assertLessEqual(pen_width(5),24)
