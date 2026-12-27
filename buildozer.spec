[app]
title = Smart BMS
package.name = smartbms
package.domain = org.smartbms
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf,otf
version = 1.0.0
requirements = python3,kivy==2.3.2,kivymd==2.0.0,materialyoucolor==3.0.3,materialshapes,pycairo,pillow,exceptiongroup,asyncgui,asynckivy,android
orientation = portrait
fullscreen = 0
android.permissions = BLUETOOTH, BLUETOOTH_ADMIN, BLUETOOTH_SCAN, BLUETOOTH_CONNECT, ACCESS_FINE_LOCATION
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a
android.allow_backup = True
android.enable_androidx = True
android.accept_sdk_license = True
p4a.bootstrap = sdl2
p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
