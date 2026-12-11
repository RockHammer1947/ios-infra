// Android-only instantiations for the unsupported frontends' shared stubs.
// Melo's file-based lexicon path is retained unchanged. No espeak code is used.
#include <android/asset_manager.h>

#include "sherpa-onnx/csrc/piper-phonemize-lexicon.h"
#include "sherpa-onnx/csrc/matcha-tts-lexicon.h"
#include "sherpa-onnx/csrc/kokoro-multi-lang-lexicon.h"

namespace sherpa_onnx {

template <typename Manager>
PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    Manager *, const std::string &tokens, const std::string &data,
    const OfflineTtsVitsModelMetaData &meta)
    : PiperPhonemizeLexicon(tokens, data, meta) {}

template <typename Manager>
PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    Manager *, const std::string &tokens, const std::string &data,
    const OfflineTtsMatchaModelMetaData &meta)
    : PiperPhonemizeLexicon(tokens, data, meta) {}

template <typename Manager>
PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    Manager *, const std::string &tokens, const std::string &data,
    const OfflineTtsKokoroModelMetaData &meta)
    : PiperPhonemizeLexicon(tokens, data, meta) {}

template <typename Manager>
PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    Manager *, const std::string &tokens, const std::string &data,
    const OfflineTtsKittenModelMetaData &meta)
    : PiperPhonemizeLexicon(tokens, data, meta) {}

template <typename Manager>
MatchaTtsLexicon::MatchaTtsLexicon(
    Manager *, const std::string &lexicon, const std::string &tokens,
    const std::string &data, bool debug, bool skip)
    : MatchaTtsLexicon(lexicon, tokens, data, debug, skip) {}

template <typename Manager>
KokoroMultiLangLexicon::KokoroMultiLangLexicon(
    Manager *, const std::string &tokens, const std::string &lexicon,
    const std::string &data, const OfflineTtsKokoroModelMetaData &meta, bool debug)
    : KokoroMultiLangLexicon(tokens, lexicon, data, meta, debug) {}

template PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    AAssetManager *, const std::string &, const std::string &,
    const OfflineTtsVitsModelMetaData &);
template PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    AAssetManager *, const std::string &, const std::string &,
    const OfflineTtsMatchaModelMetaData &);
template PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    AAssetManager *, const std::string &, const std::string &,
    const OfflineTtsKokoroModelMetaData &);
template PiperPhonemizeLexicon::PiperPhonemizeLexicon(
    AAssetManager *, const std::string &, const std::string &,
    const OfflineTtsKittenModelMetaData &);
template MatchaTtsLexicon::MatchaTtsLexicon(
    AAssetManager *, const std::string &, const std::string &, const std::string &,
    bool, bool);
template KokoroMultiLangLexicon::KokoroMultiLangLexicon(
    AAssetManager *, const std::string &, const std::string &, const std::string &,
    const OfflineTtsKokoroModelMetaData &, bool);

}  // namespace sherpa_onnx
