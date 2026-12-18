import unittest
from threading import Event
import tempfile
from pathlib import Path
import numpy as np
from vision import source, gesture, capture, cv2


class Tests(unittest.TestCase):
    def test_source(self):
        self.assertEqual(source("Камера", " 1 "), 1)
        for url in ["rtsp://192.168.1.2/live", "http://localhost:9000/video"]:
            self.assertEqual(source("Поток", url), url)
        for invalid in ["file:///etc", "http://", "ftp://example.com"]:
            with self.assertRaises(ValueError):
                source("Поток", invalid)
        with self.assertRaises(ValueError):
            source("Камера", "-1")

    def test_gestures(self):
        for count, label in [(0, "Кулак"), (1, "Указатель"), (2, "Победа"), (4, "Ладонь")]:
            p = np.zeros((21, 2))
            p[4] = [-55, 60]
            for i, tip in enumerate([8, 12, 16, 20]):
                p[tip-3:tip+1, 0] = i*20 - 20
                p[tip-3:tip+1, 1] = [100, 130, 155, 180 if i < count else 85]
            self.assertEqual(gesture(p), label)
            self.assertEqual(gesture(-2*p), label)
        p[4] = p[8]
        self.assertEqual(gesture(p), "Щипок")

    def test_video(self):
        with tempfile.TemporaryDirectory() as folder:
            name = str(Path(folder) / "sample.avi")
            writer = cv2.VideoWriter(name, cv2.VideoWriter_fourcc(*"MJPG"), 25, (320, 240))
            for _ in range(3):
                writer.write(np.zeros((240, 320, 3), np.uint8))
            writer.release()
            frames = []
            capture("Файл", name, Event(), frames.append, lambda: (False, False, True, 0))
            self.assertEqual(len(frames), 4)
            self.assertEqual(frames[0][1], {})
            self.assertEqual(frames[-1], "Видео завершено")


if __name__ == "__main__":
    unittest.main()
