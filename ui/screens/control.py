from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText

from .. import theme
from ..widgets import make_label


class ControlTab(MDScreen):
    text = "Контроль"
    icon = "tune-variant"

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "control")
        super().__init__(**kwargs)
        self._updating = False
        self._raw_log = []
        scroll = MDScrollView()
        content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10),
                              size_hint_y=None, adaptive_height=True)

        mos_card = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                          padding=dp(16), orientation="vertical", size_hint_y=None,
                          height=dp(170), spacing=dp(8))
        mos_card.add_widget(make_label("Ключи MOSFET", theme.TEXT, "Title", "small", bold=True,
                                       size_hint_y=None, height=dp(28)))
        self.charge_switch = self._switch_row(mos_card, "charge", "Заряд")
        self.discharge_switch = self._switch_row(mos_card, "discharge", "Разряд")
        content.add_widget(mos_card)

        info_card = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                           padding=dp(16), orientation="vertical", size_hint_y=None,
                           height=dp(170), spacing=dp(6))
        info_card.add_widget(make_label("Устройство", theme.TEXT, "Title", "small", bold=True,
                                        size_hint_y=None, height=dp(28)))
        self.info_label = make_label("Нет данных", theme.MUTED, "Body", "medium")
        info_card.add_widget(self.info_label)
        content.add_widget(info_card)

        advanced_card = MDCard(theme_bg_color="Custom", radius=[dp(16)], md_bg_color=theme.SURFACE,
                               padding=dp(16), orientation="vertical", size_hint_y=None,
                               height=dp(300), spacing=dp(8))
        advanced_card.add_widget(make_label("Расширенный режим (hex-кадры)", theme.TEXT,
                                            "Title", "small", bold=True,
                                            size_hint_y=None, height=dp(28)))
        self.raw_field = MDTextField(MDTextFieldHintText(text="DD A5 03 00 FF FD 77"),
                                     mode="outlined", size_hint_y=None, height=dp(56))
        advanced_card.add_widget(self.raw_field)
        send = MDButton(MDButtonText(text="Отправить кадр"), style="filled",
                        size_hint_y=None, height=dp(44))
        send.bind(on_release=self._send_raw)
        advanced_card.add_widget(send)
        self.raw_output = make_label("Тут появятся входящие кадры", theme.MUTED, "Label", "medium")
        advanced_card.add_widget(self.raw_output)
        content.add_widget(advanced_card)

        scroll.add_widget(content)
        self.add_widget(scroll)

    def _switch_row(self, parent, key, title):
        row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(10))
        row.add_widget(make_label(title, theme.TEXT, "Body", "large", valign="middle"))
        switch = MDSwitch(size_hint_x=None, pos_hint={"center_y": 0.5})
        switch.bind(active=lambda inst, val, k=key: self._toggle(k, val))
        row.add_widget(switch)
        parent.add_widget(row)
        return switch

    def _toggle(self, key, value):
        if self._updating:
            return
        charge = value if key == "charge" else self.charge_switch.active
        discharge = value if key == "discharge" else self.discharge_switch.active
        app = MDApp.get_running_app()
        app.confirm("Изменить ключи?", "Заряд: %s, разряд: %s" %
                    ("вкл" if charge else "выкл", "вкл" if discharge else "выкл"),
                    on_confirm=lambda: app.bms.set_mos(charge, discharge),
                    on_cancel=self._sync_switches)

    def _sync_switches(self):
        self._updating = True
        data = MDApp.get_running_app().bms.data
        self.charge_switch.active = data.charge_mos
        self.discharge_switch.active = data.discharge_mos
        self._updating = False

    def _send_raw(self, *args):
        app = MDApp.get_running_app()
        text = self.raw_field.text.strip().replace(",", " ")
        try:
            data = bytes.fromhex(text.replace(" ", ""))
        except ValueError:
            app.notify("Некорректный hex")
            return
        app.bms.send_raw(data)
        app.notify("Кадр отправлен (%d байт)" % len(data))

    def add_raw(self, frame):
        self._raw_log.append(frame.hex(" ").upper())
        self.raw_output.text = "\n".join(self._raw_log[-4:])

    def update(self, data):
        self._updating = True
        self.charge_switch.active = data.charge_mos
        self.discharge_switch.active = data.discharge_mos
        self._updating = False
        self.info_label.text = (
            "Модель: %s\nВерсия ПО: %.1f\nЯчеек: %d · Датчиков NTC: %d\n"
            "Ёмкость: %.1f А·ч · Циклов: %d" % (
                data.hardware_version or "JBD",
                data.software_version,
                data.cell_count,
                data.ntc_count,
                data.nominal_capacity,
                data.cycles,
            )
        )
