# Classics mobile — Chang Dao & Zhuangzi

The iOS and Android implementations of **Tao Te Ching: Chang Dao** and
**Zhuangzi: Taoist Stories**, with shared versioned book content and product contracts.

**New machine / project handoff:** start with
[研发交接与下一步计划（中文，2026-12-11）](docs/DEVELOPMENT_HANDOFF.zh-CN.md).
It distinguishes code from shipped releases, lists private build/media inputs,
and records the French-first iOS work remaining before Android alignment.

Long-form content has one source of truth under `SharedContent/`. iOS bundles it
through `Modules/DaodejingContent`; Android packages the same English JSON into
the app. Run `python3 scripts/validate_shared_content.py` before either build.

## What's inside

| Layer | Tooling | Where |
|---|---|---|
| iOS apps | SwiftUI, StoreKit | `apps/DaodejingReader/`, `apps/Zhuangzi/` |
| Android apps | Kotlin, Jetpack Compose, Play Billing | `android/app/`, `android/apps/zhuangzi/` |
| Shared book content | Versioned JSON editions + manifest + schema | `SharedContent/` |
| Project generation | [Tuist](https://tuist.dev) (Swift manifests + scaffold templates) | `Tuist/`, `Workspace.swift`, `apps/*/Project.swift` |
| Shared code | Swift dynamic frameworks and Kotlin core modules | `Modules/`, `android/core/` |
| Tests | Swift Testing (unit) + XCUITest (UI) + coverage | `apps/*/Tests`, `apps/*/UITests` |
| Lint/format | SwiftLint + SwiftFormat | `.swiftlint.yml`, `.swiftformat` |
| Signing | fastlane **match** + App Store Connect API key | `fastlane/Matchfile`, `fastlane/Fastfile` |
| Release | fastlane (TestFlight + App Store) | `fastlane/Fastfile` |
| CI/CD | GitHub Actions, reusable workflows | `.github/workflows/` |
| Toolchain pinning | mise + Bundler | `.mise.toml`, `Gemfile` |

## Quick start (macOS)

```bash
git clone https://github.com/RockHammer1947/ios-infra.git
cd ios-infra
bash scripts/bootstrap.sh   # tools + gems + sherpa-onnx + workspace
open iOSInfra.xcworkspace
```

### Android

Install JDK 17 and Android SDK 37, then:

```bash
cd android
./gradlew testDebugUnitTest assembleDebug
```

The debug APK is written to `android/app/build/outputs/apk/debug/app-debug.apk`.
See `android/README.md` for architecture, device commands, and Play release setup.

Generated `*.xcodeproj`/`*.xcworkspace` are **not committed** — always regenerate
with `tuist generate`.

### Large binaries (not in Git)

TTS source models and the sherpa-onnx frameworks are **git-ignored** (too large
for GitHub). Bootstrap stages the native inference frameworks needed to build.
The App Store/Play binaries contain only a signed model manifest; model payloads
are downloaded from R2 after first launch. Maintainers preparing an R2 release
can stage and verify the source model separately:

```bash
./scripts/fetch-tts-models.sh     # maintainer-only model source staging for R2
./scripts/fetch-sherpa-onnx.sh    # onnxruntime + espeak-free sherpa build → Modules/Audio/Vendor/
```

| Script | What | Approx size / time |
|---|---|---|
| `fetch-tts-models.sh` | Maintainer-only MeloTTS source files for R2 publishing | ~150–200 MB download |
| `fetch-sherpa-onnx.sh` | onnxruntime xcframework + **from-source** espeak-free sherpa-onnx | ~42 MB download, then ~20 min compile (`cmake` required: `brew install cmake`) |

Both scripts are idempotent (stamp files skip re-download). Behind a restricted
network, point them at a GitHub mirror:

```bash
export SHERPA_ONNX_MIRROR=https://ghproxy.com/https://github.com
./scripts/fetch-tts-models.sh
./scripts/fetch-sherpa-onnx.sh
```

Without the sherpa-onnx step, `tuist generate` fails because its xcframework
paths are missing. The model staging step is not required for an app build.

### Run / debug locally

- **In an iPhone simulator** (no signing needed): pick the `DaodejingReader` or
  `Zhuangzi` scheme, choose an installed iPhone simulator, then `⌘R`.
  Both app targets currently support iPhone, not a standalone My Mac destination.
- **On a real iPhone**: export your Apple Developer **Team ID** before generating so
  it's baked into the project (never committed) and survives regeneration:

  ```bash
  export DEVELOPMENT_TEAM=XXXXXXXXXX   # Xcode ▸ Settings ▸ Accounts ▸ your team
  mise exec -- tuist generate
  ```

  Then select your device and `⌘R`; first run, trust the developer cert on the
  phone under **Settings ▸ General ▸ VPN & Device Management**.
- **Test the paywall locally**: Edit Scheme ▸ Run ▸ Options ▸ StoreKit Configuration →
  `apps/DaodejingReader/StoreKit/Configuration.storekit`.

## Everyday commands

```bash
bundle exec fastlane ios lint     # SwiftLint --strict + SwiftFormat --lint
bundle exec fastlane ios test     # generate + unit/UI tests on a simulator
APP_VERSION=1.1.0 bundle exec fastlane ios beta     # verified candidate to TestFlight (needs secrets and release stage)
APP_VERSION=1.1.0 bundle exec fastlane ios release  # build + upload to Connect; review submission stays manual
```

For the French-first Chang Dao update, both upload lanes default to
`CHANGDAO_RELEASE_SCOPE=french-first` (shipped English plus France French)
and require
`CHANGDAO_RELEASE_STAGE` and `CHANGDAO_RELEASE_EVIDENCE_DIR` on the trusted
release machine. Prepare and verify this stage with `--scope french-first`.
The separate `all-regions` scope is not the current release. Use the `beta`
lane for the actual candidate, then select
that same TestFlight-tested build in App Store Connect for review; do not
run a new archive just to submit it. The Chang Dao `release` lane uploads
the binary only; it does not apply the repository's existing listing files
or update the draft version. Hosted CI does not receive the private
staging evidence. The multilingual stage uses the shipped 1.0.1 (6) English
chapter bytes rather than the editable English draft. The release check
also pins the English edition metadata and voice model contract. Recreate
any old local stage that does not contain `content/chapters-en.json`; do not
copy the editable draft into it. A deliberately English-only diagnostic may use
`CHANGDAO_DIAGNOSTIC_BETA=1` locally, without either release input. It is not
an App Review candidate. Never distribute the separate listening QA build
to Apple via these lanes.

## Adding a new app

```bash
scripts/new-app.sh MyApp          # scaffolds apps/MyApp + regenerates
```

Then add a one-line CI job (`.github/workflows/ci.yml`) with `scheme: MyApp`.
Full walkthrough: [docs/adding-a-new-app.md](docs/adding-a-new-app.md).

`new-app.sh` is the legacy iOS shell generator; it is not sufficient for a new
independent classic product. Before starting Zhuangzi or another title, review:

- [Independent classic app architecture](docs/architecture/classic-independent-app-matrix.md)
- [Zhuangzi v1 PRD](docs/product/zhuangzi-v1-prd.md)

Both documents are proposals. They do not authorize generating another store
app until the product decisions and migration gates in the PRD are approved.

## Shipping to the App Store

Release lanes exist, but private signing credentials and verified media stages
are not stored in Git. On a new machine, recover the authorized existing identities
and follow the [handoff](docs/DEVELOPMENT_HANDOFF.zh-CN.md); do not recreate the
already registered apps, products or Android upload keys from an old checklist.
The [original setup guide](docs/app-store-setup.md) and
[CI/CD guide](docs/ci-cd.md) provide background, not current store-status evidence.

## Status

- Both products have iOS and Android implementations; the new prerecorded
  French edition is iOS-first, not existing Android feature parity.
- Current build/test results, remaining lint issues, Android dependency limits
  and last verified channel states are recorded in the
  [dated handoff](docs/DEVELOPMENT_HANDOFF.zh-CN.md).
- Earlier setup/status sections may describe historical stages. A source-tree
  version, successful build or uploaded artifact is not proof of a public release.
