# Android / Google Play release checklist

## Product parity

- [x] English-only 81-chapter reader uses the iOS canonical content payload
- [x] Original text and interpretation modes, including localized quote transitions
- [x] Pull-to-toggle bookmark and dedicated Bookmarks tab
- [x] Previous/listen/next footer with the listen button centered
- [x] Loading/playback progress, pause/resume/stop, and spoken-range highlighting
- [x] Theme, font size, speech rate, and real-time voice preview
- [x] Chapters 1–5 free; later chapters gated by a permanent entitlement
- [x] Play Billing 9.1 client, acknowledgement, restore query, and cached offline entitlement
- [x] Keep the cached entitlement in Android no-backup storage; only reading preferences and bookmarks may transfer between devices
- [x] Ship the Melo/sherpa native engine, download the integrity-checked model after install, and never fall back to system TTS
- [x] Launch and synthesize speech on an Android 37 ARM64 emulator using 16 KB memory pages
- [x] Bundle sherpa-onnx, MeloTTS, and ONNX Runtime third-party license notices
- [x] Provide in-app Privacy Policy and Support links under Settings
- [x] Audit the release dependency graph and merged manifest: no advertising, analytics, crash reporting, login, or sensitive runtime permissions
- [x] Use Android vitals, Android 11+ historical process-exit diagnostics, and
      privacy-safe local model logs as the version-one observability baseline
- [ ] Benchmark cold start and uninterrupted chapter playback on supported physical devices
- [ ] Test purchase, acknowledgement, reinstall/restore, refund, and offline access through Play internal testing
- [x] Add explicit TalkBack labels/selection semantics for Settings controls and verify them across rotation on the Android 37 16 KB emulator
- [ ] Complete hands-on TalkBack, tablet, and supported physical-device QA

## Play Console

- [ ] Create app `Tao Te Ching: Chang Dao` with default language English (United States)
- [ ] Confirm final package `com.rockhammerlabs.changdao` before first upload; it cannot be changed later
- [ ] Create one-time product `full_access`, base price USD 2.99, active in intended markets
- [ ] Use the same global availability decision as iOS, excluding China mainland
- [ ] Complete content rating, target audience, ads, data safety, and app access declarations
- [ ] Declare no account/login; complete the final Data safety answers after reviewing Cloudflare's transient network-metadata handling
- [x] Publish Android-aware privacy and support pages on `rockhammerlabs.com`
- [ ] Enter the privacy, support, and marketing URLs in Play Console
- [x] Prepare English phone screenshots, 512 px icon, short description, and full description
- [x] Prepare the 1024 × 500 Play feature graphic
- [ ] Create an upload keystore, keep it outside Git, and enroll in Play App Signing
- [ ] Upload a signed release AAB to Internal testing and add license testers
- [ ] Pass pre-launch report and internal real-device acceptance
- [ ] Promote the tested artifact to Production with managed publishing

The approved English title, descriptions, and version-one release notes are
stored under `android/play/listings/en-US`. Keep this copy in source control as
the canonical Play listing even if the first upload is entered manually.

The verified 1080 × 2400 phone screenshots and 512 px store icon are under
`android/play/assets`. Capture the paid screen again from an internal-test build
after Play returns its localized product price; do not use the disabled sideload
state as a listing screenshot.

The implementation-specific draft for the Data safety form is in
`docs/android-play-data-safety.md`; recheck it against the final signed AAB.
Exact values prepared for every Play Console section are in
`docs/google-play-console-values.md`.

The native monitoring workflow and the conditions that would justify a future
third-party crash/performance SDK are defined in
[`native-observability-runbook.md`](native-observability-runbook.md).

## Release signing environment

The repository never stores signing material. The release build reads the
following local/CI secrets and remains unsigned when none are present:

- `ANDROID_KEYSTORE_PATH`
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`

Run `scripts/create-android-upload-key.sh` to create the first upload key under
`~/.android/keystores` without placing credentials in the repository. Back up
the keystore and password separately before uploading the first bundle.

The Play Console service-account JSON is needed only for automated upload, not
for local builds or Billing tests.
