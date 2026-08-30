# Booth Blaster — Android builds (Buildozer)

Two tracks:

| Track | Command | Artifact | Use |
|-------|---------|----------|-----|
| **Debug sideload** | `buildozer android debug` (or Docker helper) | APK | Phone UAT |
| **Play Store** | `buildozer android release` with signing env | **AAB** | [play-store-release.md](play-store-release.md) |

Buildozer / python-for-android do not run natively on Windows. Use **WSL2 Ubuntu** or **Colima/Docker** on Mac.

Current `buildozer.spec` highlights:

- App version: see `version` in `buildozer.spec` (bump every store upload)
- Target API: Android 36 (Android 16); minimum API: Android 24
- ABI: `arm64-v8a`
- NDK: r28b, with `p4a.branch = develop`, for 16 KB page-size support
- Runtime: Python 3.11.11 and the local `pygame-ce` recipe
- `android.release_artifact = aab`, `android.debug_artifact = apk`
- No `INTERNET` permission (offline game)

## Mac (Colima / Docker)

Debug APK:

```bash
docker context use colima
docker run --rm --privileged \
  -v "$PWD:/src" -v booth-buildozer-home:/home/builder \
  booth-buildozer:local \
  bash /src/tools/docker_build_apk.sh
```

Release AAB (keystore env vars — see [play-store-release.md](play-store-release.md)):

```bash
./tools/docker_build_release.sh
```

## Prerequisites (Windows host)

1. Enable WSL2 and install Ubuntu:

```powershell
wsl --install -d Ubuntu
```

Reboot if prompted, then open Ubuntu once to finish user setup.

2. From Ubuntu, install build dependencies and Buildozer:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv \
  build-essential libffi-dev libssl-dev autoconf automake libtool \
  pkg-config zlib1g-dev libncurses-dev cmake libltdl-dev ccache rsync

# Ubuntu 24+ / PEP 668: allow pip --user (Buildozer requires it)
printf '[global]\nbreak-system-packages = true\n' | sudo tee /etc/pip.conf

pip3 install --user --upgrade "buildozer" "Cython<3" virtualenv \
  appdirs "colorama>=0.3.3" jinja2 "sh>=2,<3.0" meson ninja build toml packaging
export PATH="$HOME/.local/bin:$PATH"
```

Optional helper scripts in `tools/`:

- `wsl_build_apk.sh` — installs deps and runs `buildozer android debug`
- `wsl_accept_sdk_licenses.sh` — accepts Android SDK licenses + installs build-tools

## Build

Prefer building on the Linux filesystem (faster / fewer permission issues than `/mnt/c`):

```bash
rsync -a --exclude '.buildozer' --exclude 'bin' --exclude 'data' \
  --exclude '.git' --exclude 'assets/reference' --exclude '__pycache__' \
  --exclude '_*.sh' \
  /mnt/c/Users/Dad/Documents/DobbyCatRomGame/ ~/DobbyCatRomGame/
cd ~/DobbyCatRomGame
buildozer android debug
```

Or from the Windows mount:

```bash
cd /mnt/c/Users/Dad/Documents/DobbyCatRomGame
buildozer android debug
```

First build downloads Android API 36 and NDK r28b, then compiles pygame-ce via the local recipe in `p4a-recipes/pygame-ce` — expect a long wait. Later builds are faster. `p4a.branch = develop` supplies the NDK r28 / 16 KB page-size toolchain support used by this project.

If the first run stops on “Aidl not found” / licenses, accept licenses then rebuild:

```bash
yes | ~/.buildozer/android/platform/android-sdk/tools/bin/sdkmanager \
  --sdk_root=$HOME/.buildozer/android/platform/android-sdk --licenses
~/.buildozer/android/platform/android-sdk/tools/bin/sdkmanager \
  --sdk_root=$HOME/.buildozer/android/platform/android-sdk \
  "platform-tools" "platforms;android-36" "build-tools;36.0.0"
buildozer android debug
```

## Output

Debug APK lands at:

```text
bin/boothblaster-<version>-arm64-v8a-debug.apk
```

(Exact name follows `package.name` + `version` + arch in `buildozer.spec`.)

`buildozer.spec` pins `hostpython3==3.11.11,python3==3.11.11,pygame-ce` (Ubuntu’s system Python 3.14 is too new for a reliable p4a host build).

Copy back to Windows if built in `~/DobbyCatRomGame`:

```bash
mkdir -p /mnt/c/Users/Dad/Documents/DobbyCatRomGame/bin
cp -v ~/DobbyCatRomGame/bin/*.apk /mnt/c/Users/Dad/Documents/DobbyCatRomGame/bin/
```

## Validate 16 KB alignment

Run both checks in WSL after the APK is built. The first checks APK ZIP alignment; the NDK helper checks the packaged native ELF libraries:

```bash
cd ~/DobbyCatRomGame
APK=$(ls bin/boothblaster-*-arm64-v8a-debug.apk | head -n1)
SDK_ROOT="$HOME/.buildozer/android/platform/android-sdk"
NDK_ROOT="$HOME/.buildozer/android/platform/android-ndk-r28b"

"$SDK_ROOT/build-tools/36.0.0/zipalign" -c -P 16 -v 4 "$APK"
"$NDK_ROOT/build/tools/check_elf_alignment.sh" "$APK"
```

`zipalign` must finish with `Verification successful`. The NDK helper must report the arm64 native libraries as aligned; treat any `UNALIGNED` result as a failed release check. If Buildozer installed the NDK under a suffixed directory, set `NDK_ROOT` to the actual r28b directory shown in `.buildozer/android/platform/`.

## Sideload on a phone

1. Copy the APK to the phone (USB, Drive, Messages, etc.).
2. On the phone: allow install from that source / “unknown apps”.
3. Open the APK and install.
4. Smoke-test: title tap → drag/fire → game over → initials → restart; confirm the leaderboard survives an app restart.

Package id: `org.dobbycat.boothblaster` (portrait, arm64-v8a).

## Notes

- Debug sideload APKs are debug-flagged. Play uploads must use the **release AAB** path in [play-store-release.md](play-store-release.md). Release AABs must not be `application-debuggable`.
- Target / compile SDK is API 36 (Android 16). Edge-to-edge is required at that target; the game is already fullscreen. Portrait lock applies on phones; Android 16 ignores it on large screens (>=600dp) — do not add tablet orientation workarounds.
- APK requirements are pinned host/runtime Python 3.11.11 plus `pygame-ce` only (no numpy / Pillow).
- Android packaging keeps WAV and OGG audio but excludes `assets/reference`, development tools, tests, docs, and investigation helpers.
- Keyboard + gamepad still work on desktop; phone uses touch + Android Back (hold for quit).
- Leaderboard JSON is written under Android app-private storage, not into read-only assets.
