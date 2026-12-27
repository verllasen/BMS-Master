"""JBD / Xiaoxiang BMS serial protocol (works over BLE UART transparent link)."""

START = 0xDD
END = 0x77
READ = 0xA5
WRITE = 0x5A

REG_BASIC = 0x03
REG_CELLS = 0x04
REG_HWVER = 0x05
REG_MOS = 0xE1

FRAME_READ = bytes([0xDD, 0xA5, 0x03, 0x00, 0xFF, 0xFD, 0x77])
FRAME_CELLS = bytes([0xDD, 0xA5, 0x04, 0x00, 0xFF, 0xFC, 0x77])
FRAME_HWVER = bytes([0xDD, 0xA5, 0x05, 0x00, 0xFF, 0xFB, 0x77])


def checksum(frame):
    total = sum(frame[2:])
    value = (0x10000 - total) & 0xFFFF
    return value.to_bytes(2, "big")


def build_read(register, data=b""):
    body = bytes([START, READ, register, len(data)]) + bytes(data)
    return body + checksum(body) + bytes([END])


def build_write(register, data):
    body = bytes([START, WRITE, register, len(data)]) + bytes(data)
    return body + checksum(body) + bytes([END])


def build_mos_control(charge_on, discharge_on):
    control = (0 if charge_on else 1) | (0 if discharge_on else 2)
    return build_write(REG_MOS, bytes([0x00, control]))


def build_response(register, data, status=0x00):
    body = bytes([START, register, status, len(data)]) + bytes(data)
    return body + checksum(body) + bytes([END])


def frame_is_valid(frame):
    if len(frame) < 7 or frame[0] != START or frame[-1] != END:
        return False
    return frame[-3:-1] == checksum(frame[:-3])


class FrameParser:
    """Accumulates raw BLE bytes and yields complete validated JBD frames."""

    def __init__(self):
        self.buffer = bytearray()

    def feed(self, chunk):
        self.buffer.extend(chunk)
        frames = []
        while True:
            start = self.buffer.find(bytes([START]))
            if start < 0:
                self.buffer.clear()
                break
            if start > 0:
                del self.buffer[:start]
            if len(self.buffer) < 4:
                break
            length = self.buffer[3]
            total = length + 7
            if len(self.buffer) < total:
                break
            frame = bytes(self.buffer[:total])
            del self.buffer[:total]
            if frame_is_valid(frame):
                frames.append(frame)
        return frames


def parse_basic(frame):
    length = frame[3]
    data = frame[4:4 + length]
    if len(data) < 21:
        return None
    result = {}
    result["total_voltage"] = int.from_bytes(data[0:2], "big") * 0.01
    result["current"] = int.from_bytes(data[2:4], "big", signed=True) * 0.01
    result["remaining_capacity"] = int.from_bytes(data[4:6], "big") * 0.01
    result["nominal_capacity"] = int.from_bytes(data[6:8], "big") * 0.01
    result["cycles"] = int.from_bytes(data[8:10], "big")
    result["production_date"] = int.from_bytes(data[10:12], "big")
    result["balance_low"] = int.from_bytes(data[12:14], "big")
    result["balance_high"] = int.from_bytes(data[14:16], "big")
    result["software_version"] = data[16] / 10.0
    result["soc"] = data[17]
    result["mos_state"] = data[18]
    result["cell_count"] = data[19]
    result["ntc_count"] = data[20]
    temps = []
    for i in range(result["ntc_count"]):
        offset = 21 + i * 2
        if offset + 2 <= len(data):
            raw = int.from_bytes(data[offset:offset + 2], "big")
            temps.append(raw / 10.0 - 273.15)
    result["temperatures"] = temps
    return result


def parse_cells(frame):
    length = frame[3]
    data = frame[4:4 + length]
    cells = []
    for i in range(0, len(data) - 1, 2):
        cells.append(int.from_bytes(data[i:i + 2], "big") * 0.001)
    return cells


def parse_hwver(frame):
    length = frame[3]
    data = frame[4:4 + length]
    try:
        return data.decode("ascii", errors="replace").strip()
    except Exception:
        return data.hex()
