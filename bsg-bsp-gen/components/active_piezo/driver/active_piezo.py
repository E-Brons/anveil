import digitalio


class ActivePiezo:
    def __init__(self, pin, active="high", name="", **kwargs):
        self.name = name
        self._io = digitalio.DigitalInOut(pin)
        self._io.direction = digitalio.Direction.OUTPUT
        self._active_high = (active == "high")
        self.Off()

    def _write(self, logical_on):
        self._io.value = logical_on if self._active_high else not logical_on

    def On(self):
        self._write(True)

    def Off(self):
        self._write(False)
