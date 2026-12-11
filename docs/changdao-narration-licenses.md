# Chang Dao prerecorded narration: candidate license evidence

This record covers the two local TTS candidates and their current audio-tokenizer
and runtime evidence. It does not select a narrator or approve a release. The
six new languages use prerecorded audio; their generation weights are not intended
to ship in the iOS app. The existing English on-device pipeline is outside this
pass and must keep its existing notices.

## Installed candidates

| Component | Recorded revision | Declared license | Evidence |
| --- | --- | --- | --- |
| Qwen CustomVoice 1.7B, MLX 8-bit conversion | `41d3337e8b7f2843a75841595fc14e4b9a7a4b96` | Apache-2.0 | [Pinned conversion card](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit/blob/41d3337e8b7f2843a75841595fc14e4b9a7a4b96/README.md) |
| MOSS-TTS 8B, MLX 8-bit conversion | `b9262754ad5245942472c7b4ff2b53cec3a07ec0` | Apache-2.0 | [Pinned conversion card](https://huggingface.co/mlx-community/MOSS-TTS-8B-8bit/blob/b9262754ad5245942472c7b4ff2b53cec3a07ec0/README.md) |
| MOSS Audio Tokenizer | `3cd226ba2947efa357ef453bcad111b6eafba782` | Apache-2.0 | [Pinned tokenizer card](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer/blob/3cd226ba2947efa357ef453bcad111b6eafba782/README.md) |

Fresh public revision metadata confirms those three license declarations, and
each pinned remote README matches the installed copy byte for byte. None of
those three model repositories lists a standalone LICENSE or NOTICE file in its
captured file inventory. That absence is recorded, not repaired by adding files
to the byte-pinned model directories.

The official [Qwen CustomVoice card](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice)
and [MOSS-TTS card](https://huggingface.co/OpenMOSS-Team/MOSS-TTS) also declare
Apache-2.0. Their current revisions were captured separately. Those revisions
are not asserted to be the exact upstream weight revisions used when the MLX
conversions were originally made.

## Runtime and retained notices

The active `mlx_audio` import resolves to the deployed source checkout, not
merely to the installed wheel metadata. Its local LICENSE matches the
[MIT license at the recorded runtime commit](https://github.com/Blaizzy/mlx-audio/blob/b80c4edb4181c102f72b56bbf6ce9438a2050354/LICENSE).
The installed distribution reports version 0.6.3. This check does not assert
that the entire source checkout is unmodified.

The audit also inventories the installed license metadata and available license
files for MLX, MLX-Whisper, Transformers, SoundFile and NumPy. This is an evidence
inventory of six direct packages, not a legal audit of every transitive
dependency. In particular, a package's top-level license must not erase licenses
of bundled components.

Complete captured upstream Apache license texts, runtime notices, model cards,
revision metadata and available installed-package license files are retained in
the NAS audit directory:

`/Volumes/local/agents/changdao-multilingual-20261105/qa/model-license-audit-v1`

No model files, package licenses or deployment manifests are overwritten.

## Distribution handling

The captured Apache-2.0 terms grant royalty-free rights in the licensed work and
allow redistribution subject to their conditions. If we distribute that work
or a derivative, section 4 requires the license, retained notices, modification
notices where applicable, and relevant upstream NOTICE content when present.
The license does not grant general trademark rights and disclaims warranties.
See the [Qwen license](https://github.com/QwenLM/Qwen3-TTS/blob/main/LICENSE)
and [MOSS license](https://github.com/OpenMOSS/MOSS-TTS/blob/main/LICENSE).

These software/model declarations do not, by themselves, certify copyright in
every generated recording or rights in a person's voice. The captured model
cards do not provide a separate output-ownership guarantee. The current MOSS
references are cropped synthetic Qwen Aiden recordings with retained source,
text and frame provenance; they are not recordings supplied as a real person's
identity. This does not establish native pronunciation or regional accent.

Before publishing an audio package:

- Record the selected engine, exact model closure, runtime, synthetic-reference
  provenance and license-evidence snapshot alongside its generation receipt.
- Keep full applicable license/notice copies available with the production
  artifacts, and review the actual distributed package rather than assuming
  that all offline generation tools are bundled in the app.
- Do not describe generated narration as a real actor's performance or imply
  endorsement by the upstream teams.
- Keep text rights, perceptual acceptance, accurate word cues and device
  acceptance as separate checks. License metadata cannot pass those checks.

The evidence supports retaining both models as candidates; it does not reveal a
noncommercial-only condition in the three checked model declarations. It is not
a blanket legal clearance or a production audio approval. The final release
must use the chosen pipeline's actual artifacts and notices.
