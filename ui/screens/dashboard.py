from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from .. import theme
from ..widgets import CircleGauge, StatCard, make_icon, make_label


def card_row(cards):
    row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(104), spacing=dp(10))
    for card in cards:
        row.add_widget(card)
    return row


class DashboardTab(MDScreen):
    text = "Обзор"
    icon = "speedometer"

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "dashboard")
        super().__init__(**kwargs)
        scroll = MDScrollView()
        content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10),
                              size_hint_y=None, adaptive_height=True)

        self.connection_card = MDCard(theme_bg_color="Custom", radius=[dp(16)],
                                      md_bg_color=theme.SURFACE, padding=dp(16),
                                      orientation="horizontal", size_hint_y=None,
                                      height=dp(76), spacing=dp(10))
        status_box = MDBoxLayout(orientation="vertical", spacing=dp(2))
        self.device_label = make_label("Нет подключения", theme.TEXT, "Title", "medium", bold=True)
        self.state_label = make_label("Отключено", theme.MUTED, "Label", "medium")
        status_box.add_widget(self.device_label)
        status_box.add_widget(self.state_label)
        self.connect_icon = MDIconButton(icon="bluetooth-connect", icon_color=theme.PRIMARY)
        self.connect_icon.bind(on_release=self._on_connect_pressed)
        self.connection_card.add_widget(status_box)
        self.connection_card.add_widget(self.connect_icon)
        content.add_widget(self.connection_card)

        gauge_card = MDCard(theme_bg_color="Custom", radius=[dp(20)], md_bg_color=theme.SURFACE,
                            padding=dp(12), size_hint_y=None, height=dp(240))
        gauge = CircleGauge(thickness=dp(16), bar_color=theme.OK)
        self.gauge = gauge
        self.soc_label = make_label("0%", theme.TEXT, "Display", "medium", bold=True,
                                    halign="center", valign="bottom", pos_hint={"center_y": 0.60})
        self.gauge_voltage = make_label("0.00 В", theme.PRIMARY, "Headline", "small",
                                        halign="center", valign="center",
                                        pos_hint={"center_y": 0.40})
        self.gauge_caption = make_label("SOC", theme.MUTED, "Label", "medium",
                                        halign="center", valign="top", pos_hint={"center_y": 0.28})
        gauge.add_widget(self.soc_label)
        gauge.add_widget(self.gauge_voltage)
        gauge.add_widget(self.gauge_caption)
        gauge_card.add_widget(gauge)
        content.add_widget(gauge_card)

        self.card_voltage = StatCard(title="Напряжение", icon="flash", accent=theme.PRIMARY,
                                     value="--", unit="В")
        self.card_current = StatCard(title="Ток", icon="current-dc", accent=theme.CHARGING,
                                     value="--", unit="А")
        content.add_widget(card_row([self.card_voltage, self.card_current]))

        self.card_power = StatCard(title="Мощность", icon="lightning-bolt", accent=theme.WARN,
                                   value="--", unit="Вт")
        self.card_remaining = StatCard(title="Остаток", icon="battery-heart", accent=theme.OK,
                                       value="--", unit="А·ч")
        content.add_widget(card_row([self.card_power, self.card_remaining]))

        self.card_cycles = StatCard(title="Циклы", icon="sync", accent=theme.MUTED,
                                    value="--", unit="раз")
        self.card_temperature = StatCard(title="Температура", icon="thermometer", accent=theme.OK,
                                         value="--", unit="°C")
        content.add_widget(card_row([self.card_cycles, self.card_temperature]))

        self.card_maxcell = StatCard(title="Макс. ячейка", icon="arrow-up-bold", accent=theme.OK,
                                     value="--", unit="В")
        self.card_delta = StatCard(title="Разбаланс", icon="delta", accent=theme.WARN,
                                   value="--", unit="мВ")
        content.add_widget(card_row([self.card_maxcell, self.card_delta]))

        self.status_card = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                                  padding=dp(16), orientation="vertical", size_hint_y=None,
                                  height=dp(118), spacing=dp(6))
        self.mos_line, self.mos_icon, self.mos_text = self._status_line("toggle-switch", "MOS")
        self.balance_line, self.balance_icon, self.balance_text = \
            self._status_line("scale-balance", "Балансировка")
        self.hw_line, self.hw_icon, self.hw_text = self._status_line("chip", "BMS")
        self.status_card.add_widget(self.mos_line)
        self.status_card.add_widget(self.balance_line)
        self.status_card.add_widget(self.hw_line)
        content.add_widget(self.status_card)

        scroll.add_widget(content)
        self.add_widget(scroll)

    def _status_line(self, icon, title):
        line = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(8))
        icon_widget = make_icon(icon, theme.MUTED, size_hint_x=None, width=dp(24))
        label = make_label(title, theme.MUTED, "Body", "medium", valign="middle")
        line.add_widget(icon_widget)
        line.add_widget(label)
        return line, icon_widget, label

    def _set_status(self, icon, label, text, color):
        label.text = text
        label.text_color = color
        icon.icon_color = color

    def _on_connect_pressed(self, *args):
        app = MDApp.get_running_app()
        if app.bms.is_connected():
            app.bms.disconnect()
        else:
            app.show_scan()

    def set_connection(self, name, state):
        self.device_label.text = name or "Нет подключения"
        self.state_label.text = state
        connected = state in ("Подключено", "Готово")
        self.connect_icon.icon = "bluetooth-off" if connected else "bluetooth-connect"
        self.state_label.text_color = theme.OK if connected else theme.MUTED

    def update(self, data):
        soc = data.soc
        self.gauge.value = soc / 100.0
        self.gauge.bar_color = theme.soc_color(soc)
        self.soc_label.text = "%d%%" % soc
        self.gauge_voltage.text = "%.2f В" % data.total_voltage

        self.card_voltage.value = "%.2f" % data.total_voltage
        self.card_current.value = "%+.2f" % data.current
        self.card_current.accent = theme.current_color(data.current)
        self.card_power.value = "%.0f" % data.power
        self.card_remaining.value = "%.1f" % data.remaining_capacity
        self.card_cycles.value = str(data.cycles)
        self.card_temperature.value = "%.1f" % data.max_temperature
        self.card_temperature.accent = theme.temperature_color(data.max_temperature)
        self.card_maxcell.value = "%.3f" % data.cell_max
        self.card_delta.value = "%.0f" % (data.cell_delta * 1000)

        mos = "заряд %s, разряд %s" % ("вкл" if data.charge_mos else "выкл",
                                       "вкл" if data.discharge_mos else "выкл")
        self._set_status(self.mos_icon, self.mos_text, "MOS: " + mos,
                         theme.OK if (data.charge_mos or data.discharge_mos) else theme.DANGER)
        if data.balancing_cells:
            self._set_status(self.balance_icon, self.balance_text,
                             "Балансировка: " + ", ".join(str(c) for c in data.balancing_cells[:6]),
                             theme.WARN)
        else:
            self._set_status(self.balance_icon, self.balance_text, "Балансировка: не активна",
                             theme.MUTED)
        self._set_status(self.hw_icon, self.hw_text,
                         "BMS: %s  FW %.1f  %dS" % (data.hardware_version or "JBD",
                                                    data.software_version, data.cell_count),
                         theme.MUTED)
