from kivy.clock import Clock
from kivy.utils import platform

from .models import BmsData
from .protocol import (
    FrameParser,
    build_read,
    build_mos_control,
    parse_basic,
    parse_cells,
    parse_hwver,
    REG_BASIC,
    REG_CELLS,
    REG_HWVER,
)


class BMSManager:
    def __init__(self, store):
        self.store = store
        self.data = BmsData()
        self.parser = FrameParser()
        self.on_update = None
        self.on_state = None
        self.on_device = None
        self.on_raw = None
        self.on_alarm = None
        self.state = "idle"
        self._poll_event = None
        self._active_alarms = set()
        self._sample_counter = 0

        if platform == "android":
            from .ble_android import AndroidBleTransport
            self.transport = AndroidBleTransport()
        else:
            from .transport import SimulatorTransport
            self.transport = SimulatorTransport(
                cell_count=int(store.get("expected_cells", 16)),
                chemistry=store.get("chemistry", "lifepo4"),
            )
        self.transport.on_receive = self._handle_receive
        self.transport.on_state = self._handle_state
        self.transport.on_device = self._handle_device

    def scan(self):
        self.transport.scan()

    def stop_scan(self):
        self.transport.stop_scan()

    def connect(self, address):
        self._cancel_polling()
        self.state = "connecting"
        self._notify_state()
        self.transport.connect(address)

    def disconnect(self):
        self._cancel_polling()
        self.transport.disconnect()
        self.state = "disconnected"
        self._notify_state()

    def is_connected(self):
        return self.transport.is_connected()

    def send_read(self, register):
        self.transport.write(build_read(register))

    def send_raw(self, data):
        self.transport.write(bytes(data))

    def set_mos(self, charge_on, discharge_on):
        self.transport.write(build_mos_control(charge_on, discharge_on))

    def request_hardware_version(self):
        self.send_read(REG_HWVER)

    def _handle_device(self, device):
        if self.on_device:
            Clock.schedule_once(lambda _dt, d=device: self.on_device(d))

    def _handle_state(self, state):
        self.state = state
        if state in ("ready", "connected"):
            self.request_hardware_version()
            Clock.schedule_once(lambda _dt: self._start_polling())
        if state in ("disconnected",):
            self._cancel_polling()
        self._notify_state()

    def _notify_state(self):
        if self.on_state:
            Clock.schedule_once(lambda _dt, s=self.state: self.on_state(s))

    def _handle_receive(self, chunk):
        frames = self.parser.feed(chunk)
        if not frames:
            return
        changed = False
        for frame in frames:
            register = frame[1]
            if register == REG_BASIC:
                self.data.apply_basic(parse_basic(frame))
                changed = True
            elif register == REG_CELLS:
                self.data.apply_cells(parse_cells(frame))
                changed = True
            elif register == REG_HWVER:
                self.data.apply_hwver(parse_hwver(frame))
                changed = True
            if self.on_raw:
                Clock.schedule_once(lambda _dt, f=frame: self.on_raw(f))
        if changed:
            self._evaluate_alarms()
            self._maybe_log()
            if self.on_update:
                Clock.schedule_once(lambda _dt: self.on_update(self.data))

    def _maybe_log(self):
        if not self.store.get("logging_enabled"):
            return
        self._sample_counter += 1
        if self._sample_counter % 2 != 0:
            return
        self.store.add_history({
            "voltage": round(self.data.total_voltage, 2),
            "current": round(self.data.current, 2),
            "soc": self.data.soc,
            "temp": round(self.data.max_temperature, 1),
        })

    def _evaluate_alarms(self):
        if not self.store.get("alarms_enabled") or not self.on_alarm:
            return
        checks = [
            ("cell_over", self.data.cell_max > self.store.get("cell_overvoltage") and self.data.cell_max > 0,
             "Перенапряжение ячейки: %.3f В" % self.data.cell_max),
            ("cell_under", 0 < self.data.cell_min < self.store.get("cell_undervoltage"),
             "Просадка ячейки: %.3f В" % self.data.cell_min),
            ("pack_over", self.data.total_voltage > self.store.get("pack_overvoltage"),
             "Перенапряжение сборки: %.1f В" % self.data.total_voltage),
            ("temp_high", self.data.max_temperature > self.store.get("temp_high"),
             "Перегрев: %.1f °C" % self.data.max_temperature),
            ("temp_low", self.data.temperatures and self.data.min_temperature < self.store.get("temp_low"),
             "Низкая температура: %.1f °C" % self.data.min_temperature),
            ("over_current", abs(self.data.current) > self.store.get("over_current"),
             "Высокий ток: %.1f А" % self.data.current),
            ("soc_low", self.data.soc < self.store.get("soc_low"),
             "Низкий заряд: %d%%" % self.data.soc),
        ]
        for key, condition, message in checks:
            if condition and key not in self._active_alarms:
                self._active_alarms.add(key)
                Clock.schedule_once(lambda _dt, m=message: self.on_alarm(m))
            elif not condition:
                self._active_alarms.discard(key)

    def _start_polling(self):
        self._cancel_polling()
        interval = float(self.store.get("poll_interval", 2.0))
        self._poll_event = Clock.schedule_interval(self._poll, max(0.5, interval))
        self._poll(0)

    def _cancel_polling(self):
        if self._poll_event is not None:
            self._poll_event.cancel()
            self._poll_event = None

    def _poll(self, dt):
        self.send_read(REG_BASIC)
        Clock.schedule_once(lambda _dt: self.send_read(REG_CELLS), 0.12)
