[app]
title = Bursa Ezan Vakti
package.name = bursaezan
package.domain = org.nihat

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,mp3,wav,ogg

version = 1.0
requirements = python3,kivy,requests,certifi,urllib3,charset-normalizer,idna

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_EXTERNAL_STORAGE,READ_MEDIA_AUDIO
android.api = 33
android.minapi = 21
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1