import pwmio


class DimmableLED:
    def __init__(self, pin, active="high", name="", **kwargs):
        self.name = name
        self._active_high = (active == "high")
        self._pwm = pwmio.PWMOut(pin, frequency=1000, duty_cycle=0)
        self._brightness = 0.0

    def _write(self, level):
        if not self._active_high:
            level = 1.0 - level
        self._pwm.duty_cycle = int(65535 * max(0.0, min(1.0, level)))

    @property
    def brightness(self):
        return self._brightness

    @brightness.setter
    def brightness(self, v):
        self._brightness = max(0.0, min(1.0, v))
        self._write(self._brightness)
