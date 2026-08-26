#!/bin/bash
# Host wrapper: build a signed Play Store AAB via Colima/Docker.
#
# Prerequisites:
#   1. Create an upload keystore (once) — see docs/play-store-release.md
#   2. Export signing env vars (do not commit passwords):
#        export P4A_RELEASE_KEYSTORE="$HOME/keystores/boothblaster-upload.keystore"
#        export P4A_RELEASE_KEYSTORE_PASSWD='...'
#        export P4A_RELEASE_KEYALIAS=boothblaster
#        export P4A_RELEASE_KEYALIAS_PASSWD='...'
#
# Usage:
#   ./tools/docker_build_release.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/opt/homebrew/bin:$PATH"

for var in P4A_RELEASE_KEYSTORE P4A_RELEASE_KEYSTORE_PASSWD P4A_RELEASE_KEYALIAS P4A_RELEASE_KEYALIAS_PASSWD; do
  if [ -z "${!var:-}" ]; then
    echo "Missing $var — see docs/play-store-release.md" >&2
    exit 2
  fi
done
if [ ! -f "$P4A_RELEASE_KEYSTORE" ]; then
  echo "Keystore not found: $P4A_RELEASE_KEYSTORE" >&2
  exit 2
fi

if command -v docker >/dev/null 2>&1 && docker context ls --format '{{.Name}}' 2>/dev/null | grep -qx colima; then
  docker context use colima >/dev/null
fi

KS_HOST="$(cd "$(dirname "$P4A_RELEASE_KEYSTORE")" && pwd)/$(basename "$P4A_RELEASE_KEYSTORE")"
KS_CONT="/keystore/upload.keystore"

docker run --rm --privileged \
  --name booth-aab-release \
  -e DOBBY_ANDROID_BUILD=release \
  -e P4A_RELEASE_KEYSTORE="$KS_CONT" \
  -e P4A_RELEASE_KEYSTORE_PASSWD \
  -e P4A_RELEASE_KEYALIAS \
  -e P4A_RELEASE_KEYALIAS_PASSWD \
  -v "$ROOT:/src" \
  -v booth-buildozer-home:/home/builder \
  -v "$KS_HOST:$KS_CONT:ro" \
  booth-buildozer:local \
  bash /src/tools/docker_build_apk.sh

echo "Release artifacts:"
ls -lah "$ROOT"/bin/*.aab 2>/dev/null || echo "(no .aab found — check build log)"
