import unittest
import numpy as np
from studio import Actions, feature, identify, chord, calibrate, load_settings, save_settings
from pathlib import Path
import tempfile


class NewModes(unittest.TestCase):
    def test_examples(self):
        points = np.arange(42).reshape(21,2)
        v = feature(points)
        self.assertTrue(np.allclose(v,feature(points*3+10)))
        lib = {"Пример": {"samples":[v]*4, "key":"CTRL+S"}}
        self.assertEqual(identify(v,lib)[0],"Пример")
        self.assertIsNone(identify([-2]*len(v),lib)[0])

    def test_chord(self):
        self.assertEqual(chord("Ctrl+Shift+S"), [17,16,83])
        self.assertRaises(ValueError,chord,"Ctrl+unknown")

    def test_swipe(self):
        events = []
        a = Actions(events.append)
        for i in range(10):
            a.slide("Ладонь", .2+i*.05, i*.04)
        self.assertEqual(events, ["RIGHT"])

    def test_zoom(self):
        events = []
        a = Actions(events.append)
        a.zoom(.25,0)
        a.zoom(.40,.3)
        self.assertEqual(events, ["CTRL+PLUS"])

    def test_once(self):
        events = []
        a = Actions(events.append)
        for i in range(30):
            a.hold("PLAY",i*.05)
        self.assertEqual(events,["PLAY"])

    def test_prefs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"settings.json"
            save_settings({"theme":"light"},p)
            self.assertEqual(load_settings(p)["theme"],"light")

    def test_calibrate(self):
        self.assertGreater(calibrate(.1),calibrate(.24))
