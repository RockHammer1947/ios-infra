#!/usr/bin/env bash
set -euo pipefail

KEYSTORE_PATH="${ANDROID_KEYSTORE_PATH:-$HOME/.android/keystores/changdao-upload.jks}"
KEY_ALIAS="${ANDROID_KEY_ALIAS:-changdao-upload}"
KEYTOOL="${JAVA_HOME:+$JAVA_HOME/bin/}keytool"

if [[ -e "$KEYSTORE_PATH" ]]; then
  echo "Refusing to replace existing keystore: $KEYSTORE_PATH" >&2
  exit 1
fi

read -r -s -p "New keystore password: " STORE_PASSWORD
echo
read -r -s -p "Confirm keystore password: " STORE_PASSWORD_CONFIRM
echo
if [[ "$STORE_PASSWORD" != "$STORE_PASSWORD_CONFIRM" ]]; then
  echo "Passwords do not match." >&2
  exit 1
fi
if (( ${#STORE_PASSWORD} < 12 )); then
  echo "Use a password of at least 12 characters." >&2
  exit 1
fi

mkdir -p "$(dirname "$KEYSTORE_PATH")"
"$KEYTOOL" -genkeypair \
  -keystore "$KEYSTORE_PATH" \
  -storetype JKS \
  -storepass "$STORE_PASSWORD" \
  -keypass "$STORE_PASSWORD" \
  -alias "$KEY_ALIAS" \
  -keyalg RSA \
  -keysize 4096 \
  -validity 10000 \
  -dname "CN=Rockhammer Labs LLC, O=Rockhammer Labs LLC, C=US"

echo
echo "Created Play upload keystore: $KEYSTORE_PATH"
echo "Alias: $KEY_ALIAS"
echo "Back up this file and password separately before the first Play upload."
echo "Use the same password for ANDROID_KEYSTORE_PASSWORD and ANDROID_KEY_PASSWORD."
