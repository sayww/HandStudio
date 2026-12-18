from pathlib import Path
from studio import Hands, extra
from collections import deque
from time import monotonic
from urllib.parse import urlsplit
from itertools import permutations
import os

os.environ.setdefault("OPENCV_LOG_LEVEL", "SILENT")
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision

MODEL = Path(__file__).with_name("hand_landmarker.task")
EDGES = [(0, 1), (0, 5), (5, 9), (9, 13), (13, 17), (17, 0)] + [
    (i, i+1) for start in (1, 5, 9, 13, 17) for i in range(start, start+3)]
COLORS = [(105, 180, 255), (231, 204, 126)]


def source(kind, value):
    value = value.strip()
    if kind == "Камера":
        if not value.isdecimal() or int(value) > 99:
            raise ValueError("Введите номер камеры от 0 до 99")
        return int(value)
    if kind == "Поток":
        url = urlsplit(value)
        if url.scheme not in ("http", "https", "rtsp") or not url.hostname:
            raise ValueError("Нужна прямая ссылка HTTP(S) или RTSP")
        return value
    path = Path(value)
    if not path.is_file() or path.suffix.lower() not in (".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"):
        raise ValueError("Выберите видеофайл")
    return str(path.resolve())


def gesture(p, button=False):
    def dist(a, b):
        return np.linalg.norm(p[a] - p[b])
    scale = max(dist(0, 9), dist(5, 17), 1)
    extended = tuple(int(dist(i, 0) > 1.17 * dist(i-2, 0) and
                         dist(i, i-3) > 1.55 * dist(i-2, i-3))
                     for i in (8, 12, 16, 20))
    if button:
        return {0: "Кулак", 4: "Ладонь"}.get(sum(extended), "Переход")
    if dist(4, 8) < .32 * scale and dist(8, 0) > .84 * scale:
        return "Щипок"
    if extended == (0, 0, 0, 1):
        return "Телефон" if dist(4, 5) > .76 * scale else "Мизинец"
    return {(1, 1, 1, 1): "Ладонь", (0, 0, 0, 0): "Кулак",
            (1, 0, 0, 0): "Указатель", (1, 1, 0, 0): "Победа",
            (1, 1, 1, 0): "Три", (1, 0, 0, 1): "Рок"}.get(extended, "Другой")


def zones(points, width):
    slots = [0 if p[0, 0] > width*.47 else 1 if p[0, 0] < width*.41 else None
             for p in points]
    return slots if len(set(slots)) == len(slots) else [None]*len(slots)


class Quality:
    """Adjust inference size after sustained low throughput, leaving preview untouched."""
    def __init__(self):
        self.low = self.high = 0
        self.limit = 480

    def choose(self, profile, fps):
        if profile != "Авто":
            return 320 if profile == "Эконом" else 640
        self.low = self.low + 1 if 0 < fps < 23 else 0
        self.high = self.high + 1 if fps > 28 else 0
        if self.low >= 35:
            self.limit = 320
            self.low = 0
        elif self.high >= 150:
            self.limit = 480
            self.high = 0
        return self.limit


class Tracker:
    def __init__(self, single=False):
        self.single = single
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=MODEL.read_bytes()),
            running_mode=vision.RunningMode.VIDEO, num_hands=1 if single else 2)
        self.model = vision.HandLandmarker.create_from_options(options)
        self.timestamp = -1
        self.reset()

    def reset(self):
        self.prev = {}
        self.shape = None

    def process(self, frame, skeleton=True, dual=False, drawing=False, limit=None, lefty=False):
        h, w = frame.shape[:2]
        if self.shape != frame.shape:
            self.reset()
            self.shape = frame.shape
        limit = limit or (480 if dual else 768)
        small = cv2.resize(frame, (limit, round(h*limit/w))) if w > limit else frame
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        self.timestamp = max(self.timestamp + 1, int(monotonic()*1000))
        result = self.model.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), self.timestamp)
        points = [np.array([(lm.x*w, lm.y*h) for lm in hand])
                  for hand in result.hand_landmarks]

        # Match wrists independently of the order returned by MediaPipe.
        def cost(ids):
            return sum(np.linalg.norm(self.prev[k][0]-p[0]) if k in self.prev
                       else w*.35 for k, p in zip(ids, points))

        ids = zones(points,w) if dual else min(permutations(range(2), len(points)), key=cost)
        if dual and lefty:
            ids = [1-k if k is not None else None for k in zones([np.array([[w-p[0,0],0]]) for p in points],w)]
        current, hands = {}, Hands()
        for index, (k, p) in enumerate(zip(ids, points)):
            if k is None:
                continue
            old = self.prev.get(k)
            linked = old is not None and np.linalg.norm(old[0]-p[0]) < w*.21
            if linked:
                p = .65*p + .35*old
            current[k] = p
            label = gesture(p, dual and not drawing and k == int(not lefty))
            hands.points[k] = p / [w,h]
            hands.scores[k] = round(100*result.handedness[index][0].score)
            xy = np.rint(p).astype(np.int32)
            tip = tuple(xy[8])
            hands[k] = (label, (tip[0]/w, tip[1]/h))
            color = COLORS[k]
            if skeleton:
                for a, b in EDGES:
                    cv2.line(frame, tuple(xy[a]), tuple(xy[b]), color, 2, cv2.LINE_AA)
                for pos in xy:
                    cv2.circle(frame, tuple(pos), 4, color, -1, cv2.LINE_AA)
                    cv2.circle(frame, tuple(pos), 2, (25, 25, 25), -1)
        self.prev = current
        return hands

    def close(self):
        self.model.close()


def capture(kind, value, stop, send, settings):
    cap = tracker = None
    try:
        if kind == "Поток":
            cap = cv2.VideoCapture(value, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 6000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000])
        else:
            cap = cv2.VideoCapture(value, cv2.CAP_DSHOW if kind == "Камера" else cv2.CAP_ANY)
            if kind == "Камера" and not cap.isOpened():
                cap.release()
                cap = cv2.VideoCapture(value)
        if not cap.isOpened():
            send("Не удалось открыть источник. Проверьте адрес, доступ или номер камеры.")
            return
        if kind == "Камера":
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
        period = 1 / min(120, max(1, cap.get(cv2.CAP_PROP_FPS) or 30)) if kind == "Файл" else 0
        times = deque(maxlen=31)
        quality = Quality()
        fps = 0
        previous = None
        while not stop.is_set():
            start = monotonic()
            ok, frame = cap.read()
            if not ok:
                send("Видео завершено" if kind == "Файл" and previous else "Нет кадров. Проверьте источник.")
                break
            mirror, draw, skeleton, profile, *flags = settings()
            mode = flags[0] if kind == "Камера" and flags else False
            single = mode == "solo"
            if tracker is None or single != tracker.single:
                if tracker:
                    tracker.close()
                    tracker = None
                tracker = Tracker(single)
            if previous and (mirror != previous[0] or mode != previous[2]):
                tracker.reset()
            if mirror:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            ratio = min(1280/w, 960/h, 1)
            if ratio < 1:
                frame = cv2.resize(frame, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
            limit = quality.choose(profile, fps) if kind == "Камера" else None
            hands = tracker.process(frame, skeleton, mode in ("dual", "ink"),
                                    mode == "ink", limit, bool(len(flags)>1 and flags[1]))
            if mode == "media":
                for slot,(pose,tip) in list(hands.items()):
                    hands[slot] = (extra(hands.points[slot]*[w,h],pose), tip)
            previous = mirror, profile, mode
            now = monotonic()
            times.append(now)
            fps = (len(times)-1) / max(.001, now-times[0])
            send((frame, hands, fps, mode, now))
            stop.wait(max(0, period - (monotonic()-start)))
    except Exception as exc:
        send("Ошибка обработки (" + type(exc).__name__ + "). Проверьте модель и источник.")
    finally:
        if cap is not None:
            cap.release()
        if tracker is not None:
            tracker.close()
