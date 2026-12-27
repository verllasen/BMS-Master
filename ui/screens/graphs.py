from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from .. import theme
from ..widgets import Sparkline, make_label


class ChartCard(MDCard):
    def __init__(self, title, color, unit, **kwargs):
        kwargs.setdefault("theme_bg_color", "Custom")
        kwargs.setdefault("radius", [dp(16)])
        kwargs.setdefault("md_bg_color", theme.SURFACE)
        kwargs.setdefault("padding", dp(14))
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(150))
        kwargs.setdefault("spacing", dp(6))
        super().__init__(**kwargs)
        header = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24))
        header.add_widget(make_label(title, theme.MUTED, "Body", "medium", halign="left"))
        self.value = make_label("-- " + unit, color, "Body", "medium", bold=True, halign="right")
        header.add_widget(self.value)
        self.chart = Sparkline(line_color=color, fill_color=[color[0], color[1], color[2], 0.15])
        self.add_widget(header)
        self.add_widget(self.chart)

    def set_series(self, values, caption):
        self.chart.points = values
        self.value.text = caption


class GraphsTab(MDScreen):
    text = "Графики"
    icon = "chart-line"

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "graphs")
        super().__init__(**kwargs)
        scroll = MDScrollView()
        content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10),
                              size_hint_y=None, adaptive_height=True)
        self.chart_voltage = ChartCard("Напряжение", theme.PRIMARY, "В")
        self.chart_current = ChartCard("Ток", theme.CHARGING, "А")
        self.chart_soc = ChartCard("Заряд", theme.OK, "%")
        self.chart_temp = ChartCard("Температура", theme.WARN, "°C")
        content.add_widget(self.chart_voltage)
        content.add_widget(self.chart_current)
        content.add_widget(self.chart_soc)
        content.add_widget(self.chart_temp)

        clear_button = MDButton(MDButtonText(text="Очистить историю", text_color=theme.DANGER),
                                style="text", size_hint_y=None, height=dp(44))
        clear_button.bind(on_release=self._clear)
        content.add_widget(clear_button)
        scroll.add_widget(content)
        self.add_widget(scroll)

    def _clear(self, *args):
        app = MDApp.get_running_app()
        app.store.clear_history()
        self.refresh()

    def _series(self, key):
        history = MDApp.get_running_app().store.history[-120:]
        return [sample.get(key, 0) for sample in history]

    def refresh(self):
        voltage = self._series("voltage")
        current = self._series("current")
        soc = self._series("soc")
        temp = self._series("temp")
        self.chart_voltage.set_series(voltage, ("%.2f В" % voltage[-1]) if voltage else "-- В")
        self.chart_current.set_series(current, ("%+.2f А" % current[-1]) if current else "-- А")
        self.chart_soc.set_series(soc, ("%d%%" % soc[-1]) if soc else "-- %")
        self.chart_temp.set_series(temp, ("%.1f °C" % temp[-1]) if temp else "-- °C")

    def update(self, data):
        self.refresh()
