# Chang Dao shared content

This directory is the single source of truth for the Tao Te Ching text used by
the iOS and Android apps. Platform projects may package these files, but must not
maintain edited copies.

## Localization model

UI localization and editorial-content localization are separate layers:

- Short interface copy uses each platform's native string catalogs/resources.
- Long-form book content is a complete edition identified by a BCP-47 locale.
- A locale falls back as a whole edition. Fields from different editions are
  never mixed, which protects tone, quotation alignment, and TTS sequencing.
- `chapter.number`, interpretation `index`, note `index`, and pair `index` are
  stable cross-platform IDs. Localized titles and prose are not IDs.
- `contentVersion` changes independently of the iOS/Android app version.
- Speech-only localized phrases such as the quote introduction live in
  `manifest.json`, not in reader code.

Version 1 exposes only `en-US`. The `zh-Hans` edition remains authored here for
a later bilingual release but is excluded from the English production bundles;
Android packages `releases/en-v1/manifest.json` plus the English edition only.

## Files

- `manifest.json`: edition registry, version, locale metadata, and checksums.
- `releases/<release>/manifest.json`: an exact subset of the registry that
  controls which editions are packaged by a particular store release.
- `editions/chapters.<locale>.json`: the complete 81-chapter localized edition.
- `schema/chapters.schema.json`: portable JSON Schema for editors and CI.
- `../scripts/validate_shared_content.py`: dependency-free semantic validator.

Run the validation before either platform build:

```bash
python3 scripts/validate_shared_content.py
```

When prose changes, update `contentVersion` and run the validator with
`--update-hashes`, then commit the content and manifest together.
