[app]
title = GuardMeteo Tactical
package.name = guardmeteo
package.domain = org.guardmeteo
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 10.0
requirements = python3,kivy,plyer
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,CAMERA
android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
