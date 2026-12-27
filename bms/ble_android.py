from kivy.utils import platform

from .transport import BaseTransport, DeviceInfo

CCCD_UUID = "00002902-0000-1000-8000-00805f9b34fb"


def _to_bytes(java_array):
    if java_array is None:
        return b""
    return bytes([b & 0xFF for b in java_array])


if platform == "android":
    from jnius import autoclass, PythonJavaClass, java_method, cast
    from android.permissions import request_permissions, Permission

    Context = autoclass("android.content.Context")
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
    BluetoothGatt = autoclass("android.bluetooth.BluetoothGatt")
    BluetoothGattCharacteristic = autoclass("android.bluetooth.BluetoothGattCharacteristic")
    BluetoothGattDescriptor = autoclass("android.bluetooth.BluetoothGattDescriptor")
    ScanSettingsBuilder = autoclass("android.bluetooth.le.ScanSettings$Builder")
    ScanCallback = autoclass("android.bluetooth.le.ScanCallback")
    ScanResult = autoclass("android.bluetooth.le.ScanResult")
    ScanFilterBuilder = autoclass("android.bluetooth.le.ScanFilter$Builder")
    ParcelUuid = autoclass("android.os.ParcelUuid")
    UUID = autoclass("java.util.UUID")

    PROP_NOTIFY = BluetoothGattCharacteristic.PROPERTY_NOTIFY
    PROP_WRITE = BluetoothGattCharacteristic.PROPERTY_WRITE
    PROP_WRITE_NO_RESPONSE = BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE

    class _ScanCallback(PythonJavaClass):
        __javainterfaces__ = ["android/bluetooth/le/ScanCallback"]
        __javacontext__ = "app"

        def __init__(self, transport):
            super().__init__()
            self.transport = transport

        @java_method("(ILandroid/bluetooth/le/ScanResult;)V")
        def onScanResult(self, callbackType, result):
            try:
                device = result.getDevice()
                name = None
                try:
                    name = device.getName()
                except Exception:
                    name = None
                if not name:
                    record = result.getScanRecord()
                    if record is not None:
                        name = record.getDeviceName()
                if not name:
                    return
                self.transport._emit_device(DeviceInfo(name, device.getAddress(), result.getRssi()))
            except Exception:
                pass

        @java_method("(I)V")
        def onScanFailed(self, errorCode):
            self.transport._emit_state("scan_failed")

    class _GattCallback(PythonJavaClass):
        __javainterfaces__ = ["android/bluetooth/BluetoothGattCallback"]
        __javacontext__ = "app"

        def __init__(self, transport):
            super().__init__()
            self.transport = transport

        @java_method("(Landroid/bluetooth/BluetoothGatt;II)V")
        def onConnectionStateChange(self, gatt, status, newState):
            if newState == BluetoothGatt.STATE_CONNECTED:
                self.transport.gatt = gatt
                gatt.discoverServices()
                self.transport._emit_state("connected")
            elif newState == BluetoothGatt.STATE_DISCONNECTED:
                self.transport.gatt = None
                self.transport._emit_state("disconnected")

        @java_method("(Landroid/bluetooth/BluetoothGatt;I)V")
        def onServicesDiscovered(self, gatt, status):
            self.transport._setup_characteristics(gatt)

        @java_method("(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;)V", name="onCharacteristicChanged")
        def onCharacteristicChanged(self, gatt, characteristic):
            self.transport._emit_receive(_to_bytes(characteristic.getValue()))

        @java_method("(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;[B)V", name="onCharacteristicChanged")
        def onCharacteristicChanged33(self, gatt, characteristic, value):
            self.transport._emit_receive(_to_bytes(value))


class AndroidBleTransport(BaseTransport):
    def __init__(self):
        super().__init__()
        self.gatt = None
        self.notify_char = None
        self.write_char = None
        self.scan_callback = None
        self.gatt_callback = None
        self.scanner = None
        activity = PythonActivity.mActivity
        self.context = activity.getApplicationContext()
        self.manager = self.context.getSystemService(Context.BLUETOOTH_SERVICE)
        self.adapter = self.manager.getAdapter()

    def request_permissions(self):
        permissions = []
        permissions.append(Permission.BLUETOOTH_SCAN)
        permissions.append(Permission.BLUETOOTH_CONNECT)
        permissions.append(Permission.ACCESS_FINE_LOCATION)
        try:
            request_permissions(permissions)
        except Exception:
            pass

    def scan(self):
        if self.adapter is None or not self.adapter.isEnabled():
            self._emit_state("bluetooth_off")
            return
        self.request_permissions()
        self.scanner = self.adapter.getBluetoothLeScanner()
        if self.scanner is None:
            self._emit_state("bluetooth_off")
            return
        self.scan_callback = _ScanCallback(self)
        settings = ScanSettingsBuilder().setScanMode(2).build()
        self.scanner.startScan(None, settings, self.scan_callback)
        self._emit_state("scanning")

    def stop_scan(self):
        try:
            if self.scanner and self.scan_callback:
                self.scanner.stopScan(self.scan_callback)
        except Exception:
            pass
        self._emit_state("idle")

    def connect(self, address):
        self._emit_state("connecting")
        device = self.adapter.getRemoteDevice(address)
        self.gatt_callback = _GattCallback(self)
        device.connectGatt(self.context, False, self.gatt_callback, 2)

    def disconnect(self):
        try:
            if self.gatt:
                self.gatt.disconnect()
                self.gatt.close()
        except Exception:
            pass
        self.gatt = None
        self.notify_char = None
        self.write_char = None
        self._emit_state("disconnected")

    def is_connected(self):
        return self.gatt is not None and self.notify_char is not None

    def _setup_characteristics(self, gatt):
        notify_char = None
        write_char = None
        for service in gatt.getServices():
            for char in service.getCharacteristics():
                props = char.getProperties()
                if notify_char is None and (props & PROP_NOTIFY):
                    if "ff" in str(char.getUuid()).lower() or True:
                        notify_char = char
                if write_char is None and (props & (PROP_WRITE | PROP_WRITE_NO_RESPONSE)):
                    write_char = char
        self.notify_char = notify_char
        self.write_char = write_char
        if notify_char is None or write_char is None:
            self._emit_state("no_uart_service")
            return
        gatt.setCharacteristicNotification(notify_char, True)
        descriptor = notify_char.getDescriptor(UUID.fromString(CCCD_UUID))
        if descriptor is not None:
            descriptor.setValue(bytes([0x01, 0x00]))
            gatt.writeDescriptor(descriptor)
        self._emit_state("ready")

    def write(self, data):
        if self.gatt is None or self.write_char is None:
            return
        try:
            write_type = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
            self.gatt.writeCharacteristic(self.write_char, bytes(data), write_type)
        except Exception:
            try:
                self.write_char.setValue(bytes(data))
                self.write_char.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT)
                self.gatt.writeCharacteristic(self.write_char)
            except Exception:
                pass
