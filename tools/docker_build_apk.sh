#!/bin/bash
# Build Booth Blaster Android artifact inside Ubuntu (Colima/Docker on Mac).
#
# Default: debug APK (sideload).
# Release AAB: DOBBY_ANDROID_BUILD=release plus P4A_RELEASE_* signing env vars.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export PATH="/home/builder/.local/bin:/usr/local/bin:/usr/bin:/bin"
export HOME=/home/builder
export USER=builder
export PIP_BREAK_SYSTEM_PACKAGES=1
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-arm64
if [ ! -d "$JAVA_HOME" ]; then
  JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
fi
if [ ! -d "$JAVA_HOME" ]; then
  JAVA_HOME=$(dirname "$(dirname "$(readlink -f "$(which java)")")")
fi
export JAVA_HOME
export PATH="/home/builder/.local/bin:${JAVA_HOME}/bin:/usr/local/bin:/usr/bin:/bin"

# Never enable session debug ingest inside packaged builds.
unset DOBBY_AGENT_LOG || true

BUILD_MODE="${DOBBY_ANDROID_BUILD:-debug}"
case "$BUILD_MODE" in
  debug) BUILDOZER_CMD=(buildozer android debug) ;;
  release) BUILDOZER_CMD=(buildozer android release) ;;
  *)
    echo "Unknown DOBBY_ANDROID_BUILD=$BUILD_MODE (use debug|release)" >&2
    exit 2
    ;;
esac

LOG=/home/builder/buildozer-build.log
SRC=/src
DST=/home/builder/DobbyCatRomGame

echo "=== docker buildozer start $(date) mode=$BUILD_MODE ===" | tee "$LOG"
echo "JAVA_HOME=$JAVA_HOME" | tee -a "$LOG"
java -version 2>&1 | tee -a "$LOG"

if [ "$BUILD_MODE" = "release" ]; then
  for var in P4A_RELEASE_KEYSTORE P4A_RELEASE_KEYSTORE_PASSWD P4A_RELEASE_KEYALIAS P4A_RELEASE_KEYALIAS_PASSWD; do
    if [ -z "${!var:-}" ]; then
      echo "ERROR: $var is required for release builds" | tee -a "$LOG"
      exit 2
    fi
  done
  if [ ! -f "$P4A_RELEASE_KEYSTORE" ]; then
    echo "ERROR: keystore not found: $P4A_RELEASE_KEYSTORE" | tee -a "$LOG"
    exit 2
  fi
  echo "Release keystore: $P4A_RELEASE_KEYSTORE alias=$P4A_RELEASE_KEYALIAS" | tee -a "$LOG"
fi

mkdir -p "$DST" /home/builder/.local/bin /home/builder/.buildozer-cache
rsync -a --delete \
  --exclude '.buildozer' --exclude 'bin' --exclude 'data' \
  --exclude '__pycache__' --exclude '.git' --exclude 'debug-*.log' \
  --exclude 'debug-*.png' --exclude 'debug-*.jpg' \
  --exclude '.venv' --exclude 'web_src' --exclude 'assets/reference' \
  --exclude '.buildozer-docker' --exclude 'keystores' --exclude 'assets/store' \
  "$SRC/" "$DST/"

cd "$DST"
mkdir -p bin
if [ ! -e .buildozer ]; then
  ln -s /home/builder/.buildozer-cache .buildozer
fi

grep -E '^(version|package.name|requirements|android.ndk|p4a.branch|android.api|android.release_artifact|android.debug_artifact) ' buildozer.spec | tee -a "$LOG"

if ! command -v buildozer >/dev/null 2>&1; then
  python3 -m pip install --user --upgrade pip wheel setuptools
  python3 -m pip install --user --upgrade "buildozer" "Cython<3" virtualenv \
    appdirs "colorama>=0.3.3" jinja2 "sh>=2,<3.0" meson ninja build toml packaging
fi

# Linux aarch64 hosts: NDK only ships linux-x86_64 tools (run via qemu/multiarch).
patch_ndk_aarch64_host() {
  local ndk_root=""
  for cand in \
    "/home/builder/.buildozer/android/platform"/android-ndk-* \
    "/home/builder/.buildozer-cache/android/platform"/android-ndk-* \
    "$DST/.buildozer/android/platform"/android-ndk-*
  do
    if [ -f "${cand}/build/tools/ndk_bin_common.sh" ]; then
      ndk_root="$cand"
      break
    fi
  done
  if [ -z "$ndk_root" ]; then
    echo "NDK not present yet; will patch after first download" | tee -a "$LOG"
    return 0
  fi
  local file="$ndk_root/build/tools/ndk_bin_common.sh"
  if grep -q 'linux-arm64' "$file" 2>/dev/null; then
    echo "NDK aarch64 host patch already applied ($ndk_root)" | tee -a "$LOG"
    return 0
  fi
  echo "Patching NDK host detection for linux aarch64 -> linux-x86_64 ($ndk_root)" | tee -a "$LOG"
  sed -i 's/  arm64) HOST_ARCH=arm64;;/  arm64|aarch64) HOST_ARCH=arm64;;/' "$file"
  if ! grep -q 'linux-arm64' "$file"; then
    sed -i '/if \[ \$HOST_TAG = darwin-arm64 \]; then/,/fi/{
      /fi/a\
\
if [ $HOST_TAG = linux-arm64 ] || [ $HOST_TAG = linux-aarch64 ]; then\
  # Linux NDK host tools are x86_64-only; run under qemu-user.\
  HOST_TAG=linux-x86_64\
fi
    }' "$file"
  fi
}

accept_sdk_licenses() {
  local SDK_ROOT="/home/builder/.buildozer/android/platform/android-sdk"
  if [ ! -d "$SDK_ROOT" ] && [ -d "$DST/.buildozer/android/platform/android-sdk" ]; then
    SDK_ROOT="$DST/.buildozer/android/platform/android-sdk"
  fi
  if [ ! -d "$SDK_ROOT" ] && [ -d "/home/builder/.buildozer-cache/android/platform/android-sdk" ]; then
    SDK_ROOT="/home/builder/.buildozer-cache/android/platform/android-sdk"
  fi
  if [ ! -d "$SDK_ROOT" ]; then
    echo "SDK root not found yet" | tee -a "$LOG"
    return 0
  fi
  echo "Accepting Android SDK licenses under $SDK_ROOT" | tee -a "$LOG"
  local SDKMANAGER=""
  if [ -x "$SDK_ROOT/cmdline-tools/latest/bin/sdkmanager" ]; then
    SDKMANAGER="$SDK_ROOT/cmdline-tools/latest/bin/sdkmanager"
  elif [ -x "$SDK_ROOT/tools/bin/sdkmanager" ]; then
    SDKMANAGER="$SDK_ROOT/tools/bin/sdkmanager"
  else
    SDKMANAGER=$(find "$SDK_ROOT" -type f -name sdkmanager 2>/dev/null | head -1 || true)
  fi
  if [ -z "$SDKMANAGER" ]; then
    echo "WARNING: sdkmanager not found under $SDK_ROOT" | tee -a "$LOG"
    return 0
  fi
  mkdir -p "$HOME/.android"
  touch "$HOME/.android/repositories.cfg"
  yes | "$SDKMANAGER" --sdk_root="$SDK_ROOT" --licenses >>"$LOG" 2>&1 || true
  yes | "$SDKMANAGER" --sdk_root="$SDK_ROOT" \
    "platform-tools" "platforms;android-35" "build-tools;35.0.0" >>"$LOG" 2>&1 || true
}

artifact_count() {
  if [ "$BUILD_MODE" = "release" ]; then
    ls -1 "$DST"/bin/*.aab 2>/dev/null | wc -l | tr -d ' '
  else
    ls -1 "$DST"/bin/*.apk 2>/dev/null | wc -l | tr -d ' '
  fi
}

patch_ndk_aarch64_host

BUILD_RC=0
set +e
"${BUILDOZER_CMD[@]}" 2>&1 | tee -a "$LOG"
BUILD_RC=${PIPESTATUS[0]}
set -e

accept_sdk_licenses
patch_ndk_aarch64_host

if [ "$(artifact_count)" = "0" ]; then
  echo "Retrying ${BUILDOZER_CMD[*]} after license/SDK/NDK setup..." | tee -a "$LOG"
  set +e
  "${BUILDOZER_CMD[@]}" 2>&1 | tee -a "$LOG"
  BUILD_RC=${PIPESTATUS[0]}
  set -e
fi

echo "BUILD_EXIT=$BUILD_RC" | tee -a "$LOG"
mkdir -p "$SRC/bin"
if [ "$BUILD_MODE" = "release" ]; then
  cp -v "$DST"/bin/*.aab "$SRC/bin/" 2>&1 | tee -a "$LOG" || true
  ls -lah "$DST"/bin/*.aab "$SRC"/bin/*.aab 2>&1 | tee -a "$LOG" || true
else
  cp -v "$DST"/bin/*.apk "$SRC/bin/" 2>&1 | tee -a "$LOG" || true
  ls -lah "$DST"/bin/*.apk "$SRC"/bin/*.apk 2>&1 | tee -a "$LOG" || true
fi
echo "=== docker buildozer done $(date) mode=$BUILD_MODE ===" | tee -a "$LOG"
exit "$BUILD_RC"
