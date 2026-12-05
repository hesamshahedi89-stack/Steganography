[app]
title = Steganography
package.name = steganography
package.domain = com.delayshah
source.dir = .
source.include_exts = py,png
source.include_patterns = assets/logo.png
source.exclude_dirs = .github,packaging,dist,venv,bin,.buildozer,__pycache__
source.exclude_patterns = gui.py,test_stego.py
version = 1.1.0
requirements = python3,kivy==2.3.0,pillow,plyer,pyjnius,android
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/assets/logo.png

android.archs = arm64-v8a, armeabi-v7a
android.api = 34
android.minapi = 24
android.accept_sdk_license = True
android.permissions = READ_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,WRITE_EXTERNAL_STORAGE
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
