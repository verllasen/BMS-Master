from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from bms.storage import CHEMISTRY_PRESETS
from .. import theme
from ..widgets import CellBar, make_label


class CellRow(MDBoxLayout):
    def __init__(self, index, **kwargs):
        kwargs.setdefault("orientation", "horizontal")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(36))
        kwargs.setdefault("spacing", dp(10))
        super().__init__(**kwargs)
        self.number = make_label("#%02d" % index, theme.MUTED, "Body", "medium",
                                 size_hint_x=None, width=dp(52), valign="middle")
        self.bar = CellBar(size_hint_x=1)
        self.value = make_label("--", theme.TEXT, "Body", "medium", size_hint_x=None,
                                width=dp(84), halign="right", valign="middle")
        self.add_widget(self.number)
        self.add_widget(self.bar)
        self.add_widget(self.value)

    def set_value(self, index, voltage, ratio, balancing):
        self.number.text = "#%02d" % index
        self.value.text = "%.3f В" % voltage
        self.bar.ratio = ratio
        if balancing:
            self.bar.bar_color = theme.PRIMARY
            self.value.text_color = theme.PRIMARY
        else:
            self.bar.bar_color = theme.cell_color(voltage)
            self.value.text_color = theme.TEXT


class CellsTab(MDScreen):
    text = "Ячейки"
    icon = "battery-grid"

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "cells")
        super().__init__(**kwargs)
        self.rows = []
        scroll = MDScrollView()
        self.content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8),
                                   size_hint_y=None, adaptive_height=True)

        summary = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                         padding=dp(14), orientation="vertical", size_hint_y=None,
                         height=dp(150), spacing=dp(6))
        self.summary = make_label("Нет данных", theme.TEXT, "Body", "large",
                                  halign="left", size_hint_y=None, height=dp(24))
        self.delta = make_label("Разбаланс: --", theme.WARN, "Body", "medium",
                                halign="left", size_hint_y=None, height=dp(24))
        self.balance = make_label("Балансировка: --", theme.MUTED, "Body", "medium",
                                  halign="left", size_hint_y=None, height=dp(24))
        summary.add_widget(self.summary)
        summary.add_widget(self.delta)
        summary.add_widget(self.balance)
        self.content.add_widget(summary)

        self.list_box = MDBoxLayout(orientation="vertical", spacing=dp(2),
                                    size_hint_y=None, adaptive_height=True)
        self.content.add_widget(self.list_box)
        scroll.add_widget(self.content)
        self.add_widget(scroll)

    def _ensure_rows(self, count):
        while len(self.rows) < count:
            row = CellRow(len(self.rows) + 1)
            self.rows.append(row)
            self.list_box.add_widget(row)
        while len(self.rows) > count:
            row = self.rows.pop()
            self.list_box.remove_widget(row)

    def update(self, data):
        cells = data.cell_voltages
        if not cells:
            return
        self._ensure_rows(len(cells))
        preset = CHEMISTRY_PRESETS.get("lifepo4")
        low = preset["empty"]
        high = preset["full"]
        span = high - low if high > low else 1.0
        balancing = set(data.balancing_cells)
        for index, voltage in enumerate(cells):
            ratio = (voltage - low) / span
            self.rows[index].set_value(index + 1, voltage, ratio, (index + 1) in balancing)
        self.summary.text = "Среднее %.3f В · Мин %.3f В · Макс %.3f В" % (
            data.cell_average, data.cell_min, data.cell_max)
        self.delta.text = "Разбаланс: %.1f мВ" % (data.cell_delta * 1000)
        if data.balancing_cells:
            self.balance.text = "Балансировка: ячейки " + \
                ", ".join(str(c) for c in data.balancing_cells)
        else:
            self.balance.text = "Балансировка: не активна"
