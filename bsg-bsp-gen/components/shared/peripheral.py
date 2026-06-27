class Peripheral:
    def __init__(self, name):
        self.name = name


class PeripheralIn(Peripheral):
    pass


class PeripheralOut(Peripheral):
    pass


class GP_Input(PeripheralIn):
    @property
    def value(self):
        raise NotImplementedError


class Switch(PeripheralIn):
    @property
    def is_on(self):
        raise NotImplementedError


class Button(PeripheralIn):
    def on_push(self, cb):
        raise NotImplementedError

    def on_release(self, cb):
        raise NotImplementedError

    def update(self):
        raise NotImplementedError


class ADC_In(PeripheralIn):
    def Measure(self):
        raise NotImplementedError

    @property
    def percent(self):
        raise NotImplementedError


class GP_Output(PeripheralOut):
    def On(self):
        raise NotImplementedError

    def Off(self):
        raise NotImplementedError

    def set(self, value):
        raise NotImplementedError


class SimpleLED(PeripheralOut):
    def On(self):
        raise NotImplementedError

    def Off(self):
        raise NotImplementedError

    @property
    def value(self):
        raise NotImplementedError


class DimmableLED(PeripheralOut):
    @property
    def brightness(self):
        raise NotImplementedError

    @brightness.setter
    def brightness(self, v):
        raise NotImplementedError


class ActivePiezo(PeripheralOut):
    def On(self):
        raise NotImplementedError

    def Off(self):
        raise NotImplementedError


class PassivePiezo(PeripheralOut):
    def Start(self, freq_hz, duty_on=50):
        raise NotImplementedError

    def Stop(self):
        raise NotImplementedError


class DAC_Out(PeripheralOut):
    @property
    def value(self):
        raise NotImplementedError

    @value.setter
    def value(self, v):
        raise NotImplementedError
