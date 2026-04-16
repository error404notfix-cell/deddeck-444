[app]
title = AndroMate
package.name = andromate
package.domain = org.andromate

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.include_patterns = modules/*.py, assets/*

version = 2.1

requirements = python3,kivy==2.3.0,requests,pytelegrambotapi,certifi,urllib3,charset-normalizer,idna

orientation = portrait
fullscreen = 0

android.permissions = INTERNET, READ_CONTACTS, WRITE_CONTACTS, SEND_SMS, READ_SMS, CALL_PHONE, READ_CALL_LOG, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION, CAMERA, RECORD_AUDIO, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, FOREGROUND_SERVICE, RECEIVE_BOOT_COMPLETED

android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 33
android.ndk_api = 21

android.arch = arm64-v8a

android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
