import _send as _send_module


class ADCIn:
    def __init__(self, name, v_min=3.0, v_max=4.2, **kwargs):
        self.name = name
        self.v_min = v_min
        self.v_max = v_max
        self.voltage = (v_min + v_max) / 2

    def Measure(self):
        _send_module.send({"type": "output", "component": self.name, "event": "read_response", "voltage": self.voltage})
        return self.voltage

    @property
    def percent(self):
        return max(0.0, min(1.0, (self.voltage - self.v_min) / (self.v_max - self.v_min)))

    def handle_event(self, event, payload=None):
        if event == "set_voltage" and payload is not None:
            self.voltage = float(payload)
