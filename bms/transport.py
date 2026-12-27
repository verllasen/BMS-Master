import random
import threading
import time

from . import protocol


class DeviceInfo:
    def __init__(self, name, address, rssi=0):
        self.name = name
        self.address = address
        self.rssi = rssi

    def __repr__(self):
        return "%s (%s) %d dBm" % (self.name, self.address, self.rssi)


class BaseTransport:
    def __init__(self):
        self.on_receive = None
        self.on_state = None
        self.on_device = None

    def scan(self):
        raise NotImplementedError

    def stop_scan(self):
        raise NotImplementedError

    def connect(self, address):
        raise NotImplementedError

    def disconnect(self):
        raise NotImplementedError

    def write(self, data):
        raise NotImplementedError

    def is_connected(self):
        return False

    def _emit_state(self, state):
        if self.on_state:
            self.on_state(state)

    def _emit_receive(self, data):
        if self.on_receive:
            self.on_receive(data)

    def _emit_device(self, device):
        if self.on_device:
            self.on_device(device)


class SimulatorTransport(BaseTransport):
    """Generates realistic JBD frames so the UI can run without hardware."""

    def __init__(self, cell_count=16, chemistry="lifepo4"):
        super().__init__()
        self.cell_count = cell_count
        self.chemistry = chemistry
        self.connected = False
        self.charge_on = True
        self.discharge_on = True
        self.soc = 78.0
        self._timer = None
        self._lock = threading.Lock()

    def scan(self):
        devices = [
            DeviceInfo("JBD-SP04S034", "AA:BB:CC:DD:EE:01", -54),
            DeviceInfo("SmartBMS-16S", "AA:BB:CC:DD:EE:02", -71),
            DeviceInfo("JBD-4S-LiFePO4", "AA:BB:CC:DD:EE:03", -83),
        ]
        for index, device in enumerate(devices):
            def emit(dev=device, delay=0.4 * index):
                time.sleep(delay)
                self._emit_device(dev)
            threading.Thread(target=emit, daemon=True).start()

    def stop_scan(self):
        pass

    def connect(self, address):
        self.connected = True
        self._emit_state("connected")
        self._timer = threading.Thread(target=self._loop, daemon=True)
        self._timer.start()

    def disconnect(self):
        self.connected = False
        if self._timer:
            self._timer = None
        self._emit_state("disconnected")

    def is_connected(self):
        return self.connected

    def write(self, data):
        if len(data) >= 6 and data[1] == protocol.WRITE and data[2] == protocol.REG_MOS:
            control = data[5]
            self.charge_on = not bool(control & 0x01)
            self.discharge_on = not bool(control & 0x02)
            self._emit_receive(protocol.build_response(protocol.REG_MOS, b""))
            return
        if len(data) < 3:
            return
        register = data[2]
        if register == protocol.REG_BASIC:
            self._emit_receive(protocol.build_response(protocol.REG_BASIC, self._basic_payload()))
        elif register == protocol.REG_CELLS:
            self._emit_receive(protocol.build_response(protocol.REG_CELLS, self._cells_payload()))
        elif register == protocol.REG_HWVER:
            text = b"JBD-SP04S034-L16S-100A"
            self._emit_receive(protocol.build_response(protocol.REG_HWVER, text))

    def _cells(self):
        return [3.28 + random.uniform(-0.02, 0.02) for _ in range(self.cell_count)]

    def _cells_payload(self):
        payload = bytearray()
        for voltage in self._cells():
            payload += int(round(voltage * 1000)).to_bytes(2, "big")
        return bytes(payload)

    def _basic_payload(self):
        cells = self._cells()
        total = sum(cells)
        if self.charge_on and self.soc < 99:
            current = random.uniform(2.0, 6.0)
            self.soc = min(100.0, self.soc + 0.02)
        elif self.discharge_on:
            current = random.uniform(-6.0, -2.0)
            self.soc = max(0.0, self.soc - 0.02)
        else:
            current = 0.0
        nominal = 100.0
        remaining = nominal * self.soc / 100.0
        payload = bytearray()
        payload += int(round(total * 100)).to_bytes(2, "big")
        payload += int(round(current * 100)).to_bytes(2, "big", signed=True)
        payload += int(round(remaining * 100)).to_bytes(2, "big")
        payload += int(round(nominal * 100)).to_bytes(2, "big")
        payload += (312).to_bytes(2, "big")
        payload += (23123).to_bytes(2, "big")
        payload += (0).to_bytes(2, "big")
        payload += (self.cell_count and 0).to_bytes(2, "big")
        payload += bytes([10])
        payload += bytes([int(round(self.soc))])
        mos = (0x01 if self.charge_on else 0) | (0x02 if self.discharge_on else 0)
        payload += bytes([mos])
        payload += bytes([self.cell_count])
        payload += bytes([2])
        payload += int(round((25.0 + 273.15) * 10)).to_bytes(2, "big")
        payload += int(round((26.5 + 273.15) * 10)).to_bytes(2, "big")
        return bytes(payload)

    def _loop(self):
        while self.connected:
            self.write(bytes([protocol.START, protocol.READ, protocol.REG_BASIC, 0x00]))
            time.sleep(0.05)
            self.write(bytes([protocol.START, protocol.READ, protocol.REG_CELLS, 0x00]))
            time.sleep(1.5)
