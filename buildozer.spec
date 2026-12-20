[app]
title = Aditya Task Manager
package.name = adityataskmanager
package.domain = org.aditya
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = bin, venv, .venv, mockup_desain, laporan, dokumentasi, screenshots, backup, __pycache__, .github, .git, .buildozer
source.exclude_patterns = test_skenario.py, todo.db, README.md
version = 2.0.0
requirements = python3,kivy==2.3.0,sqlite3
icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/presplash.png
orientation = portrait
fullscreen = 0
android.presplash_color = #0B1F3A
android.permissions =
android.api = 33
android.minapi = 24
android.build_tools_version = 35.0.0
android.skip_update = False
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
