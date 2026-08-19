# Chang Dao for Android

Native Android companion to the iOS app, built with Kotlin and Jetpack Compose.
The package name is `com.rockhammerlabs.changdao`; version 1 is English-only,
requires no account, and uses a one-time Play product named `full_access`.

## Architecture

The project deliberately starts with three Gradle modules rather than one module
per screen:

- `app`: Compose UI, navigation state, reader feature, theme, and app assembly.
- `core:content`: serializable domain models and the asset repository. It owns no
  prose; it reads the canonical files under `../SharedContent`.
- `core:platform`: DataStore preferences, Play Billing, speech segmentation, and
  the `SpeechController` platform boundary. The primary adapter uses the same
  MeloTTS/sherpa-onnx English model as iOS. Its signed manifest ships in the
  app; the payload is downloaded from R2 after first launch and then runs
  entirely on-device. There is no system-TTS fallback, so reading text is never
  handed to a voice service whose network behavior the app cannot guarantee.

This keeps editorial data, business state, and UI independent without creating
small modules that add build cost but no ownership boundary.

## Shared content and i18n

`app/src/main/assets/content` contains links, not copies:

- `manifest.json` → `SharedContent/releases/en-v1/manifest.json`
- `editions/chapters.en-US.json` → the canonical English edition

The release manifest is a validated subset of the global registry, so the
English bundle cannot accidentally package the Chinese edition. UI strings stay
in Android resources; 81-chapter editorial content stays in the shared JSON.

## Build

Requirements: JDK 17 and Android SDK 37.

```bash
python3 ../scripts/validate_shared_content.py
../scripts/fetch-android-sherpa-onnx.sh
./gradlew testDebugUnitTest assembleDebug
```

Install on a connected device:

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n com.rockhammerlabs.changdao/.MainActivity
```

Run the device-side model test (recommended on a 16 KB page-size image or
physical device):

```bash
./gradlew :app:connectedDebugAndroidTest
```

## Store configuration

- App name: `Tao Te Ching: Chang Dao`
- Application ID: `com.rockhammerlabs.changdao`
- One-time product ID: `full_access`
- U.S. base price: USD 2.99
- Free preview: chapters 1–5
- Paid entitlement: chapters 6–81, their interpretations, and audio

The price shown in production comes from `ProductDetails`; `$2.99` is only the
offline placeholder before Play returns localized pricing. Test purchases must
be performed from an internal-testing build installed through Google Play.

## Audio

After first launch the app downloads the same 167 MB English MeloTTS model used
by iOS, verifies its size and SHA-256 digest, and runs it locally through
sherpa-onnx. The download is resumable and the app shows progress if playback is
requested before it is ready. Synthesis has a four-segment lookahead queue,
playback has a short cold-start prebuffer, and progress is derived from the PCM
playback clock. American is the default; British, Indian, and Australian voices
use the other speaker IDs in the same model. Native engine failures remain
visible and retryable instead of falling back to another speech service.

Model delivery writes low-volume structured diagnostics to the local Android
log under the `ModelDelivery` tag. Inspect them during release validation with
`adb logcat -s ModelDelivery:I`. Each line is limited to release/object/status,
verified byte count, retry count, and a fixed result code; reader text,
chapters, account data, and device identifiers are never included. Streaming
buffer reads do not emit logs.
