import time


class BmsData:
    def __init__(self):
        self.total_voltage = 0.0
        self.current = 0.0
        self.remaining_capacity = 0.0
        self.nominal_capacity = 0.0
        self.cycles = 0
        self.production_date = 0
        self.balance_low = 0
        self.balance_high = 0
        self.software_version = 0.0
        self.soc = 0
        self.mos_state = 0
        self.cell_count = 0
        self.ntc_count = 0
        self.temperatures = []
        self.cell_voltages = []
        self.hardware_version = ""
        self.updated_at = 0.0

    @property
    def charge_mos(self):
        return bool(self.mos_state & 0x01)

    @property
    def discharge_mos(self):
        return bool(self.mos_state & 0x02)

    @property
    def power(self):
        return self.total_voltage * self.current

    @property
    def cell_average(self):
        if not self.cell_voltages:
            return 0.0
        return sum(self.cell_voltages) / len(self.cell_voltages)

    @property
    def cell_min(self):
        return min(self.cell_voltages) if self.cell_voltages else 0.0

    @property
    def cell_max(self):
        return max(self.cell_voltages) if self.cell_voltages else 0.0

    @property
    def cell_delta(self):
        if len(self.cell_voltages) < 2:
            return 0.0
        return self.cell_max - self.cell_min

    @property
    def max_temperature(self):
        return max(self.temperatures) if self.temperatures else 0.0

    @property
    def min_temperature(self):
        return min(self.temperatures) if self.temperatures else 0.0

    @property
    def balancing_cells(self):
        cells = []
        for i in range(16):
            if self.balance_low & (1 << i):
                cells.append(i + 1)
        for i in range(16):
            if self.balance_high & (1 << i):
                cells.append(i + 17)
        return cells

    @property
    def is_charging(self):
        return self.current > 0.05

    @property
    def is_discharging(self):
        return self.current < -0.05

    def apply_basic(self, parsed):
        if not parsed:
            return
        for key, value in parsed.items():
            setattr(self, key, value)
        self.updated_at = time.time()

    def apply_cells(self, cells):
        if cells:
            self.cell_voltages = cells
            self.updated_at = time.time()

    def apply_hwver(self, text):
        if text:
            self.hardware_version = text
            self.updated_at = time.time()

    def age(self):
        if not self.updated_at:
            return 9999
        return time.time() - self.updated_at
