#!/bin/bash
set -euo pipefail
# Self-contained platform-only instrumentation; never builds/modifies the app.
ROOT="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
TOOLS="$SDK/build-tools/37.0.0"
ANDROID_JAR="$SDK/platforms/android-37.0/android.jar"
test -f "$ANDROID_JAR" || { printf 'Missing SDK platform: %s\n' "$ANDROID_JAR" >&2; exit 1; }
OUT="${ZHUANGZI_AUDIT_OUTPUT:-/tmp/zhuangzi-release-ui-audit}"
mkdir -p "$OUT/classes" "$OUT/dex"
javac --release 17 -cp "$ANDROID_JAR" -d "$OUT/classes" "$ROOT/ReleaseUiAudit.java"
jar cf "$OUT/audit-classes.jar" -C "$OUT/classes" .
"$TOOLS/d8" --lib "$ANDROID_JAR" --min-api 26 --output "$OUT/dex" "$OUT/audit-classes.jar"
"$TOOLS/aapt2" link --manifest "$ROOT/AndroidManifest.xml" -I "$ANDROID_JAR" -o "$OUT/unsigned.apk"
jar uf "$OUT/unsigned.apk" -C "$OUT/dex" classes.dex
"$TOOLS/zipalign" -f -P 16 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
# Only the standard local verification key; never the product upload key.
"$TOOLS/apksigner" sign --ks "$HOME/.android/debug.keystore" --ks-key-alias androiddebugkey \
    --ks-pass pass:android --key-pass pass:android --out "$OUT/audit.apk" "$OUT/aligned.apk"
"$TOOLS/apksigner" verify --print-certs "$OUT/audit.apk"
printf 'Local emulator audit APK: %s\n' "$OUT/audit.apk"
