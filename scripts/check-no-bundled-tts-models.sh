#!/usr/bin/env bash
# Fails when a release source configuration or built artifact still embeds the
# MeloTTS payload. The small signed JSON manifest and license are allowed.
set -euo pipefail

cd "$(dirname "$0")/.."

failed=0

fail() {
  echo "ERROR: $*" >&2
  failed=1
}

if grep -q 'BundledTTS' apps/*/Project.swift; then
  fail "an iOS target still references a BundledTTS resource"
fi

if [ -e android/app/src/main/assets/tts/melo-en ] || [ -L android/app/src/main/assets/tts/melo-en ]; then
  fail "Android assets still contain tts/melo-en"
fi

while IFS= read -r source_model; do
  fail "app source resources contain a model payload: $source_model"
done < <(
  find -L apps/*/Resources android/app/src/main/assets android/apps/*/src/main/assets \
    -type f \( -name '*.onnx' -o -name lexicon.txt -o -name tokens.txt \) \
    -print 2>/dev/null
)

is_model_entry() {
  case "$1" in
    *.onnx|*/lexicon.txt|*/tokens.txt)
      return 0
      ;;
    *)
      return 1
      ;;
  esac
}

for artifact in "$@"; do
  if [ -d "$artifact" ]; then
    while IFS= read -r entry; do
      if is_model_entry "$entry"; then
        fail "$artifact contains bundled model payload: $entry"
      fi
    done < <(find "$artifact" -type f -print)
  elif [ -f "$artifact" ]; then
    if [[ "$artifact" == *.aab ]]; then
      aab_bytes=$(wc -c < "$artifact" | tr -d '[:space:]')
      aab_max_bytes=${AAB_MAX_BYTES:-36700160}
      if [ "$aab_bytes" -ge "$aab_max_bytes" ]; then
        fail "AAB size $aab_bytes bytes exceeds limit $aab_max_bytes bytes: $artifact"
      fi
    fi
    while IFS= read -r entry; do
      if is_model_entry "/$entry"; then
        fail "$artifact contains bundled model payload: $entry"
      fi
    done < <(unzip -Z1 "$artifact")
  else
    fail "artifact does not exist: $artifact"
  fi
done

if [ "$failed" -ne 0 ]; then
  exit 1
fi

echo "No bundled MeloTTS model payload found."
