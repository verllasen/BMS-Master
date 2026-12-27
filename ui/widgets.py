from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import ColorProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDIcon, MDLabel
from kivymd.uix.navigationbar import (
    MDNavigationItem,
    MDNavigationItemIcon,
    MDNavigationItemLabel,
)

from . import theme


class CircleGauge(FloatLayout):
    value = NumericProperty(0.0)
    track_color = ColorProperty(theme.SURFACE_ALT)
    bar_color = ColorProperty(theme.PRIMARY)
    thickness = NumericProperty(12)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, value=self._redraw,
                  track_color=self._redraw, bar_color=self._redraw)
        Clock.schedule_once(self._redraw)

    def _redraw(self, *args):
        self.canvas.before.clear()
        side = min(self.width, self.height)
        if side <= 4:
            return
        cx = self.x + self.width / 2.0
        cy = self.y + self.height / 2.0
        radius = side / 2.0 - self.thickness / 2.0 - 2
        fraction = max(0.0, min(1.0, self.value))
        with self.canvas.before:
            Color(*self.track_color)
            Line(circle=(cx, cy, radius), width=self.thickness, cap="round")
            if fraction > 0.001:
                Color(*self.bar_color)
                end_angle = 90 - 360 * fraction
                Line(circle=(cx, cy, radius, 90, end_angle), width=self.thickness, cap="round")


class Sparkline(Widget):
    points = ListProperty([])
    line_color = ColorProperty(theme.PRIMARY)
    fill_color = ColorProperty([0.16, 0.71, 0.96, 0.15])
    grid_color = ColorProperty([1, 1, 1, 0.05])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, points=self._redraw,
                  line_color=self._redraw, fill_color=self._redraw)
        Clock.schedule_once(self._redraw)

    def _redraw(self, *args):
        self.canvas.clear()
        with self.canvas:
            Color(*self.grid_color)
            for i in range(1, 4):
                y = self.y + self.height * i / 4.0
                Line(points=[self.x, y, self.x + self.width, y], width=1)
        if len(self.points) < 2:
            return
        low = min(self.points)
        high = max(self.points)
        span = high - low if high - low > 1e-6 else 1.0
        step = self.width / (len(self.points) - 1.0)
        coords = []
        for index, value in enumerate(self.points):
            px = self.x + index * step
            py = self.y + (value - low) / span * self.height
            coords.extend([px, py])
        fill = [self.x, self.y] + coords + [self.x + self.width, self.y]
        with self.canvas:
            Color(*self.fill_color)
            Line(points=fill, width=1)
            Color(*self.line_color)
            Line(points=coords, width=2, joint="round")


class CellBar(Widget):
    ratio = NumericProperty(0.0)
    bar_color = ColorProperty(theme.OK)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, ratio=self._redraw, bar_color=self._redraw)
        Clock.schedule_once(self._redraw)

    def _redraw(self, *args):
        self.canvas.clear()
        radius = [self.height / 2.0]
        with self.canvas:
            Color(*theme.SURFACE_ALT)
            RoundedRectangle(pos=(self.x, self.y), size=(self.width, self.height), radius=radius)
            fill = max(0.0, min(1.0, self.ratio)) * self.width
            if fill > 1:
                Color(*self.bar_color)
                RoundedRectangle(pos=(self.x, self.y), size=(fill, self.height), radius=radius)


class NavItem(MDNavigationItem):
    text = StringProperty("")
    icon = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.add_widget(MDNavigationItemIcon(icon=self.icon))
        self.add_widget(MDNavigationItemLabel(text=self.text))


def make_label(text="", color=None, style="Body", role="medium", **kwargs):
    kwargs.setdefault("text", text)
    kwargs.setdefault("text_color", color if color is not None else theme.TEXT)
    kwargs.setdefault("font_style", style)
    kwargs.setdefault("role", role)
    return MDLabel(**kwargs)


def make_icon(icon, color=None, **kwargs):
    kwargs.setdefault("icon", icon)
    kwargs.setdefault("icon_color", color if color is not None else theme.TEXT)
    return MDIcon(**kwargs)


class StatCard(MDCard):
    title = StringProperty("")
    value = StringProperty("--")
    unit = StringProperty("")
    icon = StringProperty("")
    accent = ColorProperty(theme.PRIMARY)

    def __init__(self, **kwargs):
        kwargs.setdefault("radius", [dp(16)])
        kwargs.setdefault("md_bg_color", theme.SURFACE)
        kwargs.setdefault("theme_bg_color", "Custom")
        kwargs.setdefault("padding", [dp(14), dp(12), dp(14), dp(12)])
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("spacing", dp(2))
        super().__init__(**kwargs)
        self._icon_widget = make_icon(self.icon, self.accent)
        self._title_widget = make_label(self.title, theme.MUTED, "Label", "medium")
        top = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24), spacing=dp(6))
        top.add_widget(self._icon_widget)
        top.add_widget(self._title_widget)
        self._value_widget = make_label(self.value, theme.TEXT, "Headline", "small", bold=True)
        self._unit_widget = make_label(self.unit, theme.MUTED, "Label", "small")
        self.add_widget(top)
        self.add_widget(self._value_widget)
        self.add_widget(self._unit_widget)
        self.bind(icon=lambda inst, val: setattr(self._icon_widget, "icon", val))
        self.bind(title=lambda inst, val: setattr(self._title_widget, "text", val))
        self.bind(value=lambda inst, val: setattr(self._value_widget, "text", val))
        self.bind(unit=lambda inst, val: setattr(self._unit_widget, "text", val))
        self.bind(accent=lambda inst, val: setattr(self._icon_widget, "icon_color", val))
