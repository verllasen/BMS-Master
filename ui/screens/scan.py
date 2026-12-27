from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.appbar import (
    MDActionTopAppBarButton,
    MDTopAppBar,
    MDTopAppBarLeadingButtonContainer,
    MDTopAppBarTitle,
    MDTopAppBarTrailingButtonContainer,
)
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.list import (
    MDList,
    MDListItem,
    MDListItemHeadlineText,
    MDListItemLeadingIcon,
    MDListItemSupportingText,
)
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from .. import theme
from ..widgets import make_label


class DeviceItem(MDListItem):
    def __init__(self, device, callback, **kwargs):
        self.device = device
        self.callback = callback
        super().__init__(
            MDListItemLeadingIcon(icon="bluetooth", icon_color=theme.PRIMARY),
            MDListItemHeadlineText(text=device.name),
            MDListItemSupportingText(text="%s · %d dBm" % (device.address, device.rssi)),
            theme_bg_color="Custom",
            md_bg_color=theme.SURFACE,
            **kwargs,
        )
        self.bind(on_release=self._pressed)

    def _pressed(self, *args):
        self.callback(self.device)


class ScanScreen(MDScreen):
    def __init__(self, **kwargs):
        kwargs.setdefault("name", "scan")
        super().__init__(**kwargs)
        root = MDBoxLayout(orientation="vertical")
        toolbar = MDTopAppBar(
            MDTopAppBarLeadingButtonContainer(
                MDActionTopAppBarButton(
                    icon="arrow-left",
                    on_release=lambda x: MDApp.get_running_app().close_scan(),
                )
            ),
            MDTopAppBarTitle(text="Подключение BMS"),
            MDTopAppBarTrailingButtonContainer(
                MDActionTopAppBarButton(icon="magnify", on_release=lambda x: self.start_scan())
            ),
            type="small",
            theme_bg_color="Custom",
            md_bg_color=theme.SURFACE,
        )
        root.add_widget(toolbar)
        self.status_label = make_label("Нажмите поиск", theme.MUTED, "Body", "medium",
                                       size_hint_y=None, height=dp(44),
                                       padding=[dp(16), dp(8), dp(16), dp(8)])
        root.add_widget(self.status_label)
        scroll = MDScrollView()
        self.list = MDList()
        scroll.add_widget(self.list)
        root.add_widget(scroll)
        self.add_widget(root)
        self.seen = set()

    def on_pre_enter(self, *args):
        self.start_scan()

    def start_scan(self):
        self.list.clear_widgets()
        self.seen = set()
        self.status_label.text = "Поиск устройств..."
        MDApp.get_running_app().bms.scan()

    def add_device(self, device):
        if device.address in self.seen:
            return
        self.seen.add(device.address)
        item = DeviceItem(device, self._connect)
        self.list.add_widget(item)

    def set_status(self, text):
        self.status_label.text = text

    def _connect(self, device):
        app = MDApp.get_running_app()
        app.bms.stop_scan()
        app.connect_device(device)
