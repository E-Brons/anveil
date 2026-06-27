import digitalio
import supervisor


class Button:
    def __init__(self, pin, pull, active, debounce_ms, name):
        self.name = name
        self._io = digitalio.DigitalInOut(pin)
        self._io.direction = digitalio.Direction.INPUT
        if pull == "up":
            self._io.pull = digitalio.Pull.UP
        elif pull == "down":
            self._io.pull = digitalio.Pull.DOWN
        self._active_high = (active == "high")
        self._debounce_ms = debounce_ms
        self._last_stable = False
        self._last_raw = False
        self._last_change_ms = 0
        self._push_cbs = []
        self._release_cbs = []

    def _raw_pressed(self):
        raw = self._io.value
        return raw if self._active_high else not raw

    def on_push(self, cb):
        self._push_cbs.append(cb)

    def on_release(self, cb):
        self._release_cbs.append(cb)

    def update(self):
        raw = self._raw_pressed()
        now = supervisor.ticks_ms()
        if raw != self._last_raw:
            self._last_raw = raw
            self._last_change_ms = now
        if (supervisor.ticks_ms() - self._last_change_ms) >= self._debounce_ms and raw != self._last_stable:
            self._last_stable = raw
            if raw:
                for cb in self._push_cbs:
                    cb()
            else:
                for cb in self._release_cbs:
                    cb()
