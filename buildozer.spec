[app]
title = Happy Jumper
package.name = happyjumper
package.domain = org.happyjumper
source.dir = .
source.include_exts = py,png,ttf
version = 1.0
requirements = python3==3.10.12,hostpython3==3.10.12,kivy==2.3.0,pyjnius==1.5.0,pygame==2.1.0,arabic-reshaper==3.0.0,python-bidi==0.4.2,six
icon.filename = %(source.dir)s/icon.png
orientation = landscape
fullscreen = 1
android.permissions = INTERNET
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
android.build_tools_version = 37.0.0
android.api = 33
android.minapi = 21
