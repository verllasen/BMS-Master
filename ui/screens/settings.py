from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.card import MDCard
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.slider import MDSlider, MDSliderHandle, MDSliderValueLabel
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText

from bms.storage import CHEMISTRY_PRESETS, DEFAULT_SETTINGS
from .. import theme
from ..widgets import make_label

NUMERIC_FIELDS = [
    ("cell_overvoltage", "Перенапряжение ячейки, В"),
    ("cell_undervoltage", "Просадка ячейки, В"),
    ("pack_overvoltage", "Перенапряжение сборки, В"),
    ("pack_undervoltage", "Просадка сборки, В"),
    ("temp_high", "Макс. температура, °C"),
    ("temp_low", "Мин. температура, °C"),
    ("over_current", "Макс. ток, А"),
    ("soc_low", "Мин. заряд, %"),
]

CHEMISTRY_NAMES = {"lifepo4": "LiFePO4", "li-ion": "Li-Ion", "li-poly": "Li-Poly", "lto": "LTO"}


def section_card(title, height):
    card = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                  padding=dp(16), orientation="vertical", size_hint_y=None,
                  height=height, spacing=dp(8))
    card.add_widget(make_label(title, theme.TEXT, "Title", "small", bold=True,
                               size_hint_y=None, height=dp(28)))
    return card


class SettingsTab(MDScreen):
    text = "Настройки"
    icon = "cog"

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "settings")
        super().__init__(**kwargs)
        self.fields = {}
        self.switches = {}
        scroll = MDScrollView()
        content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10),
                              size_hint_y=None, adaptive_height=True)

        conn = section_card("Соединение", dp(320))
        self.interval_label = make_label("Интервал опроса: 2.0 с", theme.MUTED, "Body", "medium",
                                         size_hint_y=None, height=dp(24))
        self.interval_slider = MDSlider(MDSliderHandle(), MDSliderValueLabel(),
                                        min=0.5, max=10, value=2.0, step=0.5,
                                        size_hint_y=None, height=dp(48))
        self.interval_slider.bind(value=self._on_interval)
        conn.add_widget(self.interval_label)
        conn.add_widget(self.interval_slider)
        conn.add_widget(self._switch_row("auto_reconnect", "Автоподключение"))
        conn.add_widget(self._switch_row("send_wake_frame", "Кадр пробуждения 0xFFAA"))
        self.last_device_label = make_label("Последнее устройство: —", theme.MUTED, "Label", "medium",
                                            size_hint_y=None, height=dp(24))
        conn.add_widget(self.last_device_label)
        content.add_widget(conn)

        battery = section_card("Батарея", dp(250))
        self.chemistry_text = MDButtonText(text="Химия: LiFePO4")
        self.chemistry_button = MDButton(self.chemistry_text, style="filled",
                                         size_hint_y=None, height=dp(44))
        self.chemistry_button.bind(on_release=self._open_chemistry)
        battery.add_widget(self.chemistry_button)
        self.fields["expected_cells"] = self._field("Ожидаемое кол-во ячеек", int,
                                                    self._setting("expected_cells"))
        battery.add_widget(self.fields["expected_cells"])
        self.temp_text = MDButtonText(text="Температура: °C")
        self.temp_button = MDButton(self.temp_text, style="filled",
                                    size_hint_y=None, height=dp(44))
        self.temp_button.bind(on_release=self._toggle_temp_unit)
        battery.add_widget(self.temp_button)
        content.add_widget(battery)

        alarms = section_card("Пороги тревог", dp(len(NUMERIC_FIELDS) * 62 + 60))
        for key, label in NUMERIC_FIELDS:
            field = self._field(label, float, self._setting(key))
            self.fields[key] = field
            alarms.add_widget(field)
        content.add_widget(alarms)

        events = section_card("События", dp(150))
        events.add_widget(self._switch_row("alarms_enabled", "Уведомления о тревогах"))
        events.add_widget(self._switch_row("logging_enabled", "Запись истории"))
        content.add_widget(events)

        save = MDButton(MDButtonText(text="Сохранить настройки"), style="filled",
                        size_hint_y=None, height=dp(48))
        save.bind(on_release=self._save)
        content.add_widget(save)
        reset = MDButton(MDButtonText(text="Сбросить к значениям по умолчанию",
                                      text_color=theme.DANGER),
                         style="text", size_hint_y=None, height=dp(44))
        reset.bind(on_release=self._reset)
        content.add_widget(reset)

        scroll.add_widget(content)
        self.add_widget(scroll)
        self._menu = None
        self._sync_from_store()

    def _setting(self, key):
        return MDApp.get_running_app().store.get(key)

    def _field(self, label, kind, value):
        text = str(int(value)) if kind is int else ("%g" % value)
        return MDTextField(MDTextFieldHintText(text=label), text=text, mode="outlined",
                           input_filter="float", size_hint_y=None, height=dp(56))

    def _switch_row(self, key, title):
        row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42))
        row.add_widget(make_label(title, theme.TEXT, "Body", "large", valign="middle"))
        switch = MDSwitch(size_hint_x=None, pos_hint={"center_y": 0.5})
        switch.bind(active=lambda inst, val, k=key: self._set_switch(k, val))
        row.add_widget(switch)
        self.switches[key] = switch
        return row

    def _set_switch(self, key, value):
        MDApp.get_running_app().store.set(key, bool(value))

    def _on_interval(self, slider, value):
        self.interval_label.text = "Интервал опроса: %.1f с" % value
        MDApp.get_running_app().store.set("poll_interval", round(value, 2))

    def _open_chemistry(self, caller):
        items = []
        for key, title in CHEMISTRY_NAMES.items():
            items.append({
                "text": title,
                "on_release": lambda *a, k=key, t=title: self._set_chemistry(k, t),
            })
        self._menu = MDDropdownMenu(caller=caller, items=items, width_mult=3)
        self._menu.open()

    def _set_chemistry(self, key, title):
        store = MDApp.get_running_app().store
        store.set("chemistry", key)
        preset = CHEMISTRY_PRESETS[key]
        store.set("cell_overvoltage", preset["full"])
        store.set("cell_undervoltage", preset["empty"])
        store.set("pack_overvoltage", round(preset["pack_full"], 1))
        self.chemistry_text.text = "Химия: " + title
        self._sync_from_store()
        if self._menu:
            self._menu.dismiss()

    def _toggle_temp_unit(self, *args):
        store = MDApp.get_running_app().store
        unit = "F" if store.get("temperature_unit") == "C" else "C"
        store.set("temperature_unit", unit)
        self.temp_text.text = "Температура: °%s" % unit

    def _save(self, *args):
        app = MDApp.get_running_app()
        store = app.store
        for key, field in self.fields.items():
            text = field.text.strip().replace(",", ".")
            if not text:
                continue
            try:
                if key == "expected_cells":
                    store.set(key, int(float(text)))
                else:
                    store.set(key, float(text))
            except ValueError:
                continue
        app.notify("Настройки сохранены")
        self._sync_from_store()

    def _reset(self, *args):
        app = MDApp.get_running_app()
        for key, value in DEFAULT_SETTINGS.items():
            app.store.set(key, value)
        self._sync_from_store()
        app.notify("Настройки сброшены")

    def _sync_from_store(self):
        store = MDApp.get_running_app().store
        self.interval_slider.value = float(store.get("poll_interval"))
        for key, switch in self.switches.items():
            switch.active = bool(store.get(key))
        self.chemistry_text.text = "Химия: " + CHEMISTRY_NAMES.get(store.get("chemistry"), "LiFePO4")
        self.temp_text.text = "Температура: °" + store.get("temperature_unit")
        for key, field in self.fields.items():
            value = store.get(key)
            field.text = str(int(value)) if key == "expected_cells" else ("%g" % value)
        device = store.get("last_device")
        self.last_device_label.text = "Последнее устройство: " + (device or "—")

    def update(self, data):
        pass
