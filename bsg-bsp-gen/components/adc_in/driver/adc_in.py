import analogio


class ADC_In:
    def __init__(self, pin, v_ref, divider, v_min, v_max, name, enable=None, **kwargs):
        self.name = name
        self._adc = analogio.AnalogIn(pin)
        self._v_ref = v_ref
        self._divider = divider
        self._v_min = v_min
        self._v_max = v_max
        self._enable = enable  # GP_Output instance or None

    def Measure(self):
        if self._enable:
            self._enable.On()
        raw = self._adc.value
        if self._enable:
            self._enable.Off()
        return (raw / 65535) * self._v_ref * self._divider

    @property
    def percent(self):
        v = self.Measure()
        p = (v - self._v_min) / (self._v_max - self._v_min)
        return max(0.0, min(1.0, p))
