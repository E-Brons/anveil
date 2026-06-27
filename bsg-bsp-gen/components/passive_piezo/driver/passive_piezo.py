import pwmio


class Note:
    C4 = 262; D4 = 294; E4 = 330; F4 = 349; G4 = 392; A4 = 440; B4 = 494
    C5 = 523; D5 = 587; E5 = 659; F5 = 698; G5 = 784; A5 = 880; B5 = 988
    C6 = 1047; A6 = 1760; C7 = 2093; A7 = 3520


class PassivePiezo:
    def __init__(self, pin, name, **kwargs):
        self.name = name
        self._pwm = pwmio.PWMOut(pin, duty_cycle=0, frequency=440, variable_frequency=True)

    def Start(self, freq_hz, duty_on=50):
        self._pwm.frequency = int(freq_hz)
        self._pwm.duty_cycle = int(65535 * duty_on / 100)

    def Stop(self):
        self._pwm.duty_cycle = 0
