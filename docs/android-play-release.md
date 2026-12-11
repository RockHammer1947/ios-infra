# Android / Google Play release checklist

## Product parity

- [x] English-only 81-chapter reader uses the iOS canonical content payload
- [x] Original text and interpretation modes, including localized quote transitions
- [x] Horizontal reader swipes switch between Text and Interpretation without blocking vertical scrolling
- [x] Android system/predictive-back gestures return from a chapter to its source list instead of exiting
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
- [x] Test purchase, acknowledgement, clean-data restore, refund/revoke, and offline access through Play internal testing
- [x] Add explicit TalkBack labels/selection semantics for Settings controls and verify them across rotation on the Android 37 16 KB emulator
- [ ] Complete hands-on TalkBack, tablet, and supported physical-device QA

## Play Console

- [x] Create app `Tao Te Ching: Chang Dao` with default language English (United States)
- [x] Confirm final package `com.rockhammerlabs.changdao` before first upload; it cannot be changed later
- [x] Create one-time product `full_access`, base price USD 2.99, active in intended markets
- [x] Use the same global availability decision as iOS, excluding China mainland
- [x] Complete content rating, target audience, ads, data safety, and app access declarations
- [x] Declare no account/login and provide the non-payment Play-review unlock path for restricted chapters
- [x] Publish Android-aware privacy and support pages on `rockhammerlabs.com`
- [x] Enter and publish the privacy policy plus public support contact/website in Play Console
- [x] Prepare English phone screenshots, 512 px icon, short description, and full description
- [x] Prepare the 1024 × 500 Play feature graphic
- [x] Create an upload keystore, keep it outside Git, and enroll in Play App Signing
- [x] Upload signed version code 3 to Internal testing and add the `Chang Dao Android Testers` list as both internal and license testers
- [x] Pass internal real-device acceptance
- [ ] Generate and review a Play pre-launch report (Console currently shows no report)
- [x] Submit the tested version-code-3 artifact and production countries for Production review
- [ ] Confirm Play approval and live Production availability

The Play Payments merchant profile is connected. The `full_access` one-time
product was created and activated at USD 2.99 across Play's available countries
and regions on 2026-08-28; China mainland is not offered by Play in the product
availability table. Keep Production unpublished until the full billing matrix
below passes on the internal-test build.

On 2026-08-28, the store listing and policy declarations (content rating,
target audience, privacy policy, ads, Data safety, health, category, app access,
advertising ID, government, and financial-feature declarations) were submitted
for review. By 2026-08-29, Publishing overview showed a last publication date of
2026-08-28 and no remaining policy-review item. Production country availability
is saved as 175 named countries/regions plus `Other countries/regions`, with
China excluded.

Production release `3 (1.0.0)` is prepared from the already-tested version-code-3
App Bundle with the canonical English release notes and saved to Publishing
overview. Its only validation warning is that the bundle contains native code
without a native debug-symbol archive; this is non-blocking and affects native
crash/ANR symbolication rather than release eligibility. On 2026-08-29, the
country availability submission was approved and marked published, but the
version-code-3 Production release itself remained a draft; the public Play URL
therefore continued to return HTTP 404 for non-test accounts. On 2026-09-01,
the draft was reopened, verified, saved as `Start full rollout`, and submitted
as a separate Production change. Publishing overview now reports that
`3 (1.0.0) — Start full rollout` is under review. Because managed publishing is
disabled, approval should make the release public automatically.
On 2026-08-29, the pre-launch report overview still showed `Upload an artifact
to generate a pre-launch report`; it contained no failed test, crash, performance,
accessibility, security, or privacy result. This missing report is recorded as an
open QA item rather than a failed release check.

## Pixel real-device acceptance (2026-08-28)

The signed version-code-3 build was installed from Play and exercised on the connected Pixel
(`39230DLJH00574`, Android target SDK 37):

- Android left-edge back returned from a reader opened from Today to Today, and
  from a reader opened from Chapters to `All 81 Chapters`; the activity stayed
  in the foreground in both cases.
- A horizontal reader swipe changed the selected mode from Text to
  Interpretation and rendered the interpretation payload.
- The hidden reviewer flow accepted the Keychain-managed code, removed all
  chapter lock markers, opened chapter 6 with its full original text and reader
  controls, and remained unlocked after the app process was force-stopped and
  relaunched.
- `emohacker.us@gmail.com` accepted the internal-test invitation, and version
  code 3 was installed from the internal Play listing. Package Manager reports
  `com.android.vending` as both installer and initiating package.
- Play returned `full_access` with localized price `US$2.99`, and the Settings
  purchase button remained enabled after the Activity/Billing reconnection
  race. The license-tester list is selected and saved; complete the
  purchase/acknowledgement/restore matrix after the test-payment methods have
  propagated to the Pixel's Play account. A 2026-08-28 retry after clearing only
  the Play Store cache still offered the real `Visa-7901` payment method rather
  than Play test cards, so no purchase was submitted.
- On 2026-08-29, Play Console was rechecked: `Chang Dao Android Testers` remains
  selected for license testing, its sole member is `emohacker.us@gmail.com`, and
  the license response is `RESPOND_NORMALLY`. The Pixel still has the internal
  Play build installed by `com.android.vending`, but Android reports the active
  Wi-Fi as `PARTIAL_CONNECTIVITY`. Repeated `queryProductDetailsAsync` requests
  returned Play Billing response code 6, so the purchase button correctly stayed
  disabled and no checkout or payment was attempted. Resume the matrix after the
  device has a fully validated Google Play network path.
- After switching the Pixel to a validated VPN-backed network, Play returned the
  `full_access` product and enabled the purchase button. The checkout displayed
  `Test card, always approves` plus Google's no-charge test-order notice. The
  test order completed successfully and remains `Processed` in Play Console
  after the three-minute acknowledgement deadline. Settings reports `Full access
  unlocked`, chapter 6 renders its complete text and controls, a force-stop and
  relaunch restores ownership from Play, and a separate offline force-stop and
  relaunch retains cached access. Clearing all local app data and relaunching
  restored ownership from Play without retaining the old entitlement cache. A
  100% refund with `Remove entitlement` then changed the order to `Refunded`;
  after the next online ownership query, Settings returned to the enabled
  `Unlock Full Book · US$2.99` button and chapter 6 regained its lock marker.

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
