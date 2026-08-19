#!/usr/bin/env bash
# Fetches the official sherpa-onnx Android AAR used by the local MeloTTS
# adapter. The binary is verified and staged in a git-ignored local Maven
# repository so Android library modules can declare it as a transitive AAR.
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="1.13.4"
NAME="sherpa-onnx-$VERSION.aar"
SHA256="03f9c4df965f21c71269365a7951a7f23b5696fddd093fa318c80d65550ab780"
URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/v$VERSION/$NAME"
CACHE="${SHERPA_ANDROID_CACHE:-$HOME/Library/Caches/ios-infra/android-deps}"
DEST="android/local-maven/com/k2fsa/sherpa-onnx/$VERSION/$NAME"

mkdir -p "$CACHE" "$(dirname "$DEST")"
ARCHIVE="$CACHE/$NAME"

if ! echo "$SHA256  $ARCHIVE" | shasum -a 256 -c - >/dev/null 2>&1; then
  echo "==> Downloading $NAME"
  curl -fL --retry 8 --retry-all-errors --retry-delay 2 \
    --continue-at - -o "$ARCHIVE" "$URL"
fi

echo "$SHA256  $ARCHIVE" | shasum -a 256 -c -
cp "$ARCHIVE" "$DEST"
echo "==> Staged $DEST"
