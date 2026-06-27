import _send as _send_module

try:
    import simpleaudio as sa
    import numpy as np
    import math
    _HAS_AUDIO = True
except ImportError:
    _HAS_AUDIO = False


class PassivePiezo:
    def __init__(self, name, **kwargs):
        self.name = name
        self._playing = False

    def Start(self, freq_hz, duty_on=50):
        self._playing = True
        _send_module.send({"type": "output", "component": self.name, "event": "beep", "freq": freq_hz})
        if _HAS_AUDIO:
            sr = 44100
            t = np.linspace(0, 0.3, int(sr * 0.3), endpoint=False)
            wave = (np.sin(2 * math.pi * freq_hz * t) * 32767).astype(np.int16)
            sa.play_buffer(wave, 1, 2, sr)

    def Stop(self):
        self._playing = False
        _send_module.send({"type": "output", "component": self.name, "event": "stop"})
