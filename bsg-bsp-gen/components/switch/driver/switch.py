import digitalio


class Switch:
    def __init__(self, pin, pull="none", active="high", name="", **kwargs):
        self.name = name
        self._io = digitalio.DigitalInOut(pin)
        self._io.direction = digitalio.Direction.INPUT
        if pull == "up":
            self._io.pull = digitalio.Pull.UP
        elif pull == "down":
            self._io.pull = digitalio.Pull.DOWN
        self._active_high = (active == "high")

    @property
    def is_on(self):
        raw = self._io.value
        return raw if self._active_high else not raw
