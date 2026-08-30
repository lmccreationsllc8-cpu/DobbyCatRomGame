[app]

# (str) Title of your application
title = Booth Blaster

# (str) Package name
package.name = boothblaster

# (str) Package domain (needed for android/ios packaging)
package.domain = org.dobbycat

# (str) Source code where the main.py live
source.dir = .

# (list) Runtime source files to include. Keep WAV for Android audio playback.
source.include_exts = py,png,jpg,jpeg,wav,ogg,ttf,otf,json,txt

# (list) Runtime asset trees (do not broadly include assets/reference)
source.include_patterns = assets/audio/*,assets/fonts/*,assets/sprites/*,assets/icon.png

# (list) Development/build directories that must not ship in the APK
# p4a-recipes is intentionally retained: Android builds use the local pygame-ce recipe.
source.exclude_dirs = tests,bin,venv,.venv,.buildozer,.git,.github,.cursor,tools,docs,__pycache__,data,reference

# (list) Investigation helpers, build recipes, and generated/reference artifacts to exclude
# Local recipes remain available to p4a from the source tree but must not enter private.tar.
source.exclude_patterns = assets/reference/*,assets/reference/**/*,p4a-recipes/*,p4a-recipes/**/*,_*,debug-*.log,debug-*.png,debug-*.jpg,_apk_*,_apk_*/*

# (str) Application versioning (method 1)
# Bump every Play AAB. 0.1.20 is the API-36 / Android 16 target upload.
version = 0.1.20

# (list) Application requirements — no numpy/Pillow in the APK
requirements = hostpython3==3.11.11,python3==3.11.11,pygame-ce

# (str) Custom source folders for requirements
# requirements.source.kivy = ../../kivy

# (str) Presplash of the application (logo splash with BOOTH BLASTER title)
presplash.filename = %(source.dir)s/assets/sprites/splash_booth.png

# (str) Icon of the application (Dobby sprite on brand plate)
icon.filename = %(source.dir)s/assets/icon.png

# Phone portrait. Android 16 ignores orientation lock on large screens (>=600dp);
# do not add tablet orientation workarounds (Play rejects fighting that).
# Edge-to-edge is mandatory at targetSdk 36; fullscreen already draws to the edges.
orientation = portrait

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 1

# (list) The Android archs to build for
android.archs = arm64-v8a

# (int) Target / compile Android API (Play requires 36 as of 2026-08-31)
android.api = 36

# (int) Minimum API your APK / AAB will support.
android.minapi = 24

# (str) Android NDK version to use
# r28+ emits 16 KB-aligned ELF by default (required on this Samsung / Android 15+)
android.ndk = 28b

# (bool) enable AndroidX support
android.enable_androidx = True

# (str) python-for-android branch to use
# develop tracks NDK r28 / 16 KB page-size work
p4a.branch = develop

# (str) The directory in which python-for-android should look for your own
# build recipes (if any)
p4a.local_recipes = ./p4a-recipes

# (str) Bootstrap to use for android builds
p4a.bootstrap = sdl2

android.accept_sdk_license = True
android.build_tools_version = 36.0.0

# Offline arcade. Do not add INTERNET — Data safety must match the binary.
# Leave empty so p4a does not inject a network permission by default.
android.permissions =

# Play Store uploads are App Bundles. Sideload keeps a debug APK.
android.release_artifact = aab
android.debug_artifact = apk

# Release signing uses python-for-android env vars (never commit passwords):
#   P4A_RELEASE_KEYSTORE=/absolute/path/to/boothblaster-upload.keystore
#   P4A_RELEASE_KEYSTORE_PASSWD=...
#   P4A_RELEASE_KEYALIAS=boothblaster
#   P4A_RELEASE_KEYALIAS_PASSWD=...
# Then: buildozer android release  (or ./tools/docker_build_release.sh)

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1

# (str) Path to build artifact storage, absolute or relative to spec file
# build_dir = ./.buildozer

# (str) Path to build output (i.e. .apk, .aab), absolute or relative to spec file
bin_dir = ./bin
