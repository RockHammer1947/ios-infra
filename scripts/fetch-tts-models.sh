#!/usr/bin/env bash
# Stages trusted MeloTTS source files for manifest verification and R2
# publishing. The app does not package this directory and normal app builds do
# not call this script; production clients download immutable objects at runtime.
#
# Models are selected with TTS_MODEL_LANGUAGES (default: en). Both are 44.1kHz
# MeloTTS / VITS:
#   melo-zh  <- vits-melo-tts-zh_en (bilingual; used for 中文 · 1 voice)
#   melo-en  <- vits-melo-tts-en    (English · 5 accent voices)
#
# fp32 is intentional: int8 quantization was measured 2.3x slower than
# real-time on A14 (ConvInteger fallback), and fp16 doesn't convert cleanly.
# See docs/kokoro-tts-integration-plan.md history + memory notes.
#
# Mirror for users behind restricted networks:
#   SHERPA_ONNX_MIRROR=https://ghproxy.com/https://github.com ./scripts/fetch-tts-models.sh
set -euo pipefail
cd "$(dirname "$0")/.."

LANGUAGES="${TTS_MODEL_LANGUAGES:-en}"
VERSION="melo-fp32-1:$LANGUAGES"
DEST="apps/DaodejingReader/BundledTTS"
STAMP="$DEST/.version"

ZH_ARCHIVE="vits-melo-tts-zh_en.tar.bz2"
ZH_SHA256="e58351ed7149f290a54534538badd4077cdbe6fddc964b24d0bee870415d1514"
EN_ARCHIVE="vits-melo-tts-en.tar.bz2"
EN_SHA256="f87bc5752ea3ec34273a2cc0c5086854c18b6b89dfd0534b5248e86a14cedb5d"

if [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$VERSION" ]; then
  echo "TTS models $VERSION already staged"
  exit 0
fi

BASE="${SHERPA_ONNX_MIRROR:-https://github.com}/k2-fsa/sherpa-onnx/releases/download/tts-models"
CACHE="${TTS_MODEL_CACHE:-$HOME/Library/Caches/ios-infra/tts-models}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$CACHE"

fetch() { # name sha256
  local archive="$CACHE/$1"
  if echo "$2  $archive" | shasum -a 256 -c - >/dev/null 2>&1; then
    echo "==> Using cached $1"
  else
    echo "==> Downloading $1"
    # Keep archives in a persistent cache so slow or interrupted downloads can
    # resume instead of restarting both ~160 MB model files from zero.
    curl -fL --retry 8 --retry-all-errors --retry-delay 2 \
      --continue-at - -o "$archive" "$BASE/$1"
  fi
  echo "$2  $archive" | shasum -a 256 -c -
  tar xjf "$archive" -C "$TMP"
}

case ",$LANGUAGES," in
  *,zh,*) fetch "$ZH_ARCHIVE" "$ZH_SHA256" ;;
esac
case ",$LANGUAGES," in
  *,en,*) fetch "$EN_ARCHIVE" "$EN_SHA256" ;;
esac

if [[ ",$LANGUAGES," != *,en,* && ",$LANGUAGES," != *,zh,* ]]; then
  echo "TTS_MODEL_LANGUAGES must contain en and/or zh (comma-separated)" >&2
  exit 2
fi

echo "==> Staging into $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"

# 中文 (bilingual model): weights + lexicon + jieba dict + normalization FSTs.
if [[ ",$LANGUAGES," == *,zh,* ]]; then
  mkdir -p "$DEST/melo-zh"
  ZH_SRC="$TMP/vits-melo-tts-zh_en"
  cp "$ZH_SRC/model.onnx" "$ZH_SRC/lexicon.txt" "$ZH_SRC/tokens.txt" "$DEST/melo-zh/"
  cp -R "$ZH_SRC/dict" "$DEST/melo-zh/"
  cp "$ZH_SRC/phone.fst" "$ZH_SRC/date.fst" "$ZH_SRC/number.fst" "$ZH_SRC/new_heteronym.fst" "$DEST/melo-zh/"
fi

# English: weights + lexicon (no dict/FSTs needed).
if [[ ",$LANGUAGES," == *,en,* ]]; then
  mkdir -p "$DEST/melo-en"
  EN_SRC="$TMP/vits-melo-tts-en"
  cp "$EN_SRC/model.onnx" "$EN_SRC/lexicon.txt" "$EN_SRC/tokens.txt" "$DEST/melo-en/"
fi

echo "$VERSION" > "$STAMP"
echo "==> Done: $(du -sh "$DEST" | cut -f1) staged"
