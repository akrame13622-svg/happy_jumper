[app]

# (str) Title of your application
title = Happy Jumper

# (str) Package name
package.name = happyjumper

# (str) Package domain (needed for android/ios packaging)
package.domain = org.happyjumper

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,ttf,spec,txt,json

# (str) Application versioning (method 1)
version = 1.0

# (list) Application requirements
# نکته: python3 و hostpython3 هر دو باید به 3.10.12 قفل شوند تا pygame کامپایل شود
requirements = python3==3.10.12,hostpython3==3.10.12,kivy==2.3.0,pyjnius==1.5.0,pygame==2.1.0,arabic-reshaper==3.0.0,python-bidi==0.4.2,six

# (str) Presplash of the Application
# presplash.filename = %(source.dir)s/data/presplash.png

# (str) Icon of the Application
icon.filename = %(source.dir)s/icon.png

# (str) Supported orientation (one of landscape, sensorLandscape, portrait or all)
orientation = landscape

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 1

# (bool) If True, then skip trying to update the Android SDK
# android.skip_update = False

# (str) Android SDK version to use (default = 33)
android.api = 33

# (int) Android minimum API level
android.minapi = 24

# (str) Android NDK version to use
# NDK 25b سازگاری بهتری با Python 3.10 دارد
android.ndk = 25b

# (list) Android application permissions
android.permissions = INTERNET

# (bool) Indicate whether the Android SDK licenses should be accepted automatically
android.accept_sdk_license = True

# (list) Android architectures to build for
android.archs = arm64-v8a, armeabi-v7a

# (list) Android build tools version
# قفل کردن نسخه پایدار برای جلوگیری از باگ 38.0.0rc2
android.build_tools_version = 37.0.0

# (str) Android SDK path (اختیاری - به صورت پیش‌فرض Buildozer خودش مسیر را مدیریت می‌کند)
# android.sdk_path = 

# (str) Android NDK path (اختیاری)
# android.ndk_path =

# (bool) Indicate if the application should be fullscreen or not
# android.fullscreen = 1

# (bool) If True, then automatically accept SDK license
# android.accept_sdk_license = True

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root
warn_on_root = 1

# (str) Path to build artifact storage, absolute or relative to spec file
# build_dir = ./.buildozer

# (str) Path to build output (i.e. .apk, .ipa) storage
# bin_dir = ./bin
