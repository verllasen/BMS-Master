import os

from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.utils import platform
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogButtonContainer,
    MDDialogHeadlineText,
    MDDialogSupportingText,
)
from kivymd.uix.navigationbar import MDNavigationBar
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager

from bms.manager import BMSManager
from bms.storage import Store
from ui import theme
from ui.screens.cells import CellsTab
from ui.screens.control import ControlTab
from ui.screens.dashboard import DashboardTab
from ui.screens.graphs import GraphsTab
from ui.screens.scan import ScanScreen
from ui.screens.settings import SettingsTab
from ui.widgets import NavItem

STATE_TEXT = {
    "idle": "Отключено",
    "disconnected": "Отключено",
    "scanning": "Поиск устройств...",
    "connecting": "Подключение...",
    "connected": "Подключено",
    "ready": "Готово",
    "bluetooth_off": "Bluetooth выключен",
    "no_uart_service": "UART-сервис не найден",
    "scan_failed": "Ошибка сканирования",
}


class BMSApp(MDApp):
    def build(self):
        self.title = "Smart BMS"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "LightBlue"
        Window.clearcolor = theme.BG
        if platform != "android":
            Window.size = (400, 780)

        self.store = Store(self.user_data_dir)
        self.bms = BMSManager(self.store)
        self.bms.on_update = self.on_data
        self.bms.on_state = self.on_state
        self.bms.on_device = self.on_device
        self.bms.on_raw = self.on_raw
        self.bms.on_alarm = self.on_alarm
        self._dialog = None
        self.connected_name = self.store.get("last_device")

        self.dashboard = DashboardTab()
        self.cells = CellsTab()
        self.graphs = GraphsTab()
        self.control = ControlTab()
        self.settings = SettingsTab()
        self.tabs = [self.dashboard, self.cells, self.graphs, self.control, self.settings]

        self.inner_manager = MDScreenManager()
        for tab in self.tabs:
            self.inner_manager.add_widget(tab)
        self.inner_manager.current = self.dashboard.name

        self.nav = MDNavigationBar(
            on_switch_tabs=self.switch_tabs,
            theme_bg_color="Custom",
            md_bg_color=theme.SURFACE,
            orientation="horizontal",
        )
        for index, tab in enumerate(self.tabs):
            self.nav.add_widget(NavItem(text=tab.text, icon=tab.icon, active=(index == 0)))

        main_screen = MDScreen(name="main")
        main_box = MDBoxLayout(orientation="vertical")
        main_box.add_widget(self.inner_manager)
        main_box.add_widget(self.nav)
        main_screen.add_widget(main_box)
        self.scan_screen = ScanScreen(name="scan")

        self.manager_screen = MDScreenManager()
        self.manager_screen.add_widget(main_screen)
        self.manager_screen.add_widget(self.scan_screen)
        return self.manager_screen

    def switch_tabs(self, *args):
        item_text = args[-1] if args else ""
        for tab in self.tabs:
            if tab.text == item_text:
                self.inner_manager.current = tab.name
                break

    def on_start(self):
        if platform == "android":
            try:
                self.bms.transport.request_permissions()
            except Exception:
                pass

    def on_data(self, data):
        self.dashboard.update(data)
        self.cells.update(data)
        self.graphs.update(data)
        self.control.update(data)

    def on_state(self, state):
        text = STATE_TEXT.get(state, state)
        self.dashboard.set_connection(self.connected_name, text)
        if state in ("connected", "ready"):
            self.store.set("last_device", self.connected_name or "")
        if state == "scanning":
            self.scan_screen.set_status("Поиск устройств...")
        elif state == "bluetooth_off":
            self.scan_screen.set_status("Включите Bluetooth и дайте разрешения")
            self.notify("Bluetooth выключен или нет разрешений")

    def on_device(self, device):
        self.scan_screen.add_device(device)

    def on_raw(self, frame):
        self.control.add_raw(frame)

    def on_alarm(self, message):
        self.notify(message)

    def show_scan(self):
        self.manager_screen.current = "scan"

    def close_scan(self):
        if self.manager_screen.current == "scan":
            self.bms.stop_scan()
            self.manager_screen.current = "main"

    def connect_device(self, device):
        self.connected_name = device.name
        self.store.set("last_device", device.name)
        self.dashboard.set_connection(device.name, "Подключение...")
        self.manager_screen.current = "main"
        self.bms.connect(device.address)

    def notify(self, text):
        try:
            from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText
            MDSnackbar(
                MDSnackbarText(text=str(text)),
                y=dp(96),
                pos_hint={"center_x": 0.5},
                size_hint_x=0.95,
            ).open()
        except Exception:
            pass

    def confirm(self, title, text, on_confirm, on_cancel=None):
        if self._dialog is not None:
            self._dialog.dismiss()
        self._dialog = MDDialog(
            MDDialogHeadlineText(text=title),
            MDDialogSupportingText(text=text),
            MDDialogButtonContainer(
                Widget(),
                MDButton(MDButtonText(text="Отмена"), style="text",
                         on_release=lambda x: self._dismiss(on_cancel)),
                MDButton(MDButtonText(text="Подтвердить"), style="text",
                         on_release=lambda x: self._dismiss(on_confirm)),
                spacing="8dp",
            ),
        )
        self._dialog.open()

    def _dismiss(self, callback):
        if self._dialog is not None:
            self._dialog.dismiss()
            self._dialog = None
        if callback:
            callback()

    def on_stop(self):
        try:
            self.store.save_history()
        except Exception:
            pass


if __name__ == "__main__":
    BMSApp().run()
