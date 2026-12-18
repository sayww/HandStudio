"""Translate gestures into Windows commands or practice events."""
import ctypes
from time import monotonic
from math import hypot


def windows(action, *args):
    user = ctypes.windll.user32
    if action == "move":
        x, y = args
        user.SetCursorPos(user.GetSystemMetrics(76) + round(x*(user.GetSystemMetrics(78)-1)),
                          user.GetSystemMetrics(77) + round(y*(user.GetSystemMetrics(79)-1)))
    elif action == "wheel":
        user.mouse_event(0x800, 0, 0, args[0]*120, 0)
    elif action in ("down", "up", "right"):
        for flag in {"down": [2], "up": [4], "right": [8, 16]}[action]:
            user.mouse_event(flag, 0, 0, 0, 0)
    else:
        keys = {"keyboard": [0x5B, 0x11, 0x4F], "start": [0x5B],
                "tasks": [0x5B, 0x09]}[action]
        for key in keys:
            user.keybd_event(key, 0, 1 if key == 0x5B else 0, 0)
        for key in reversed(keys):
            user.keybd_event(key, 0, 3 if key == 0x5B else 2, 0)


class Controller:
    commands = {"Рок": "right", "Три": "keyboard", "Мизинец": "start", "Телефон": "tasks"}

    def __init__(self, emit=windows):
        self.gain = 1
        self.emit = emit
        self.down = False
        self.reset()

    def release(self):
        if self.down:
            self.emit("up")
            self.down = False

    def reset(self):
        self.release()
        self.pose = None
        self.last = None
        self.pointer = None
        self.move_time = None
        self.armed = False
        self.latched = False
        self.last_point = -100

    def watchdog(self, now):
        if self.last is not None and now-self.last > .32:
            self.reset()

    def feed(self, hands, now=None):
        now = monotonic() if now is None else now
        self.watchdog(now)
        if len(hands) != 1:
            self.release()
            self.pose = None
            self.armed = False
            self.last_point = -100
            return
        self.last = now
        pose, (x, y) = next(iter(hands.values()))
        if pose != self.pose:
            self.pose, self.since = pose, now
            self.origin = x, y
            self.anchor = self.pointer
            self.scroll_y = y
        held = now-self.since
        if pose != "Щипок":
            self.release()
        if pose == "Указатель":
            self.last_point = now
            if held >= .065:
                self.armed = True
                self.latched = False
            target = ((x-.15)/.70, (y-.12)/.70)
            self.move(*target)
        elif pose == "Щипок":
            if self.armed and now-self.last_point < .48 and held >= .045:
                self.armed = False
                self.emit("down")
                self.down = True
            if self.down and held > .32:
                self.move(self.anchor[0]+(x-self.origin[0])/.70,
                          self.anchor[1]+(y-self.origin[1])/.70)
        elif pose == "Победа" and held > .15:
            steps = int((self.scroll_y-y)/.047)
            if steps:
                self.emit("wheel", max(-3, min(3, steps)))
                self.scroll_y = y
        elif pose in self.commands and not self.latched and held >= (.45 if pose == "Рок" else .85):
            self.emit(self.commands[pose])
            self.latched = True
            self.armed = False
        if now-self.last_point > .48:
            self.armed = False

    def move(self, x, y):
        x,y = .5+(x-.5)*self.gain,.5+(y-.5)*self.gain
        x, y = max(0, min(1, x)), max(0, min(1, y))
        now = monotonic()
        dt = min(.09, max(.012, now-self.move_time)) if self.move_time is not None else 1/30
        self.move_time = now
        if self.pointer:
            a, b = self.pointer
            distance = hypot(x-a, y-b)
            if distance < .0016:
                return
            gain = 1 - (1-min(.9, .25 + 9*distance))**(dt*30)
            x, y = a + gain*(x-a), b + gain*(y-b)
        self.pointer = (x, y)
        self.emit("move", x, y)


class TwoHands(Controller):
    """Slot 0 is the pointer on screen right, slot 1 is the left button."""

    def reset(self):
        super().reset()
        self.button_pose = None
        self.ready = False
        self.dragging = False

    def feed(self, hands, now=None):
        now = monotonic() if now is None else now
        self.watchdog(now)
        right, left = hands.get(0), hands.get(1)
        if not right or right[0] != "Указатель":
            self.ready = False
            self.button_pose = None
            self.armed = False
            # Never interpret a pinch of the pointing hand as a click.
            if not right or right[0] == "Щипок":
                super().feed({}, now)
            else:
                super().feed({0: right}, now)
            return
        self.last = self.last_point = now
        self.pose = "Указатель"
        self.latched = False
        x, y = right[1]
        target = ((x-.48)/.43, (y-.12)/.70)
        button = left[0] if left else None
        if button != self.button_pose:
            self.button_pose, self.button_since = button, now
        if not left:
            self.release()
            self.ready = False
        elif self.down:
            if button == "Ладонь" or (button != "Кулак" and now-self.last_fist > .20):
                self.release()
            elif button == "Кулак":
                self.last_fist = now
                if now-self.pressed > .30 and hypot(x-self.start_x, y-self.start_y) > .025:
                    self.dragging = True
                if self.dragging:
                    self.move(*target)
            return
        elif button == "Ладонь":
            if now-self.button_since >= .06:
                self.ready = True
        elif self.ready:
            if button == "Кулак" and now-self.button_since >= .055:
                self.ready = False
                self.pressed = self.last_fist = now
                self.start_x, self.start_y = x, y
                self.dragging = False
                self.emit("down")
                self.down = True
            elif button != "Кулак" and now-self.button_since > .3:
                self.ready = False
            return
        self.move(*target)
