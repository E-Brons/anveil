import digitalio


class SimpleLED:
    def __init__(self, pin, active, name, **kwargs):
        self.name = name
        self._io = digitalio.DigitalInOut(pin)
        self._io.direction = digitalio.Direction.OUTPUT
        self._active_high = (active == "high")
        self._on = False
        self.Off()

    def _write(self, logical_on):
        self._io.value = logical_on if self._active_high else not logical_on

    def On(self):
        self._on = True
        self._write(True)

    def Off(self):
        self._on = False
        self._write(False)

    @property
    def value(self):
        return self._on

    @value.setter
    def value(self, v):
        if v:
            self.On()
        else:
            self.Off()
