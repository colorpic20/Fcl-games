[app]
title = Cricket Game
package.name = cricketgame
package.domain = org.manik
source.dir = .
source.include_exts = py,png,kv
version = 1.0
orientation = portrait
fullscreen = 0
requirements = python3,kivy
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
icon.filename = %(source.dir)s/icon.png

[buildozer]
log_level = 2
warn_on_root = 1