# Native observability runbook

Last audited: 2026-08-19

## Release decision

Version 1 uses Apple and Google platform diagnostics plus privacy-safe local
structured logging. It does not embed analytics, advertising, crash-reporting,
or third-party performance SDKs, and it does not upload diagnostics to a
Rockhammer Labs service.

This is intentionally separate from product analytics. Store acquisition,
sales, and usage reporting stay in App Store Connect and Google Play Console.

## Signals collected locally

Allowed fields are controlled technical values only:

- app version and build;
- operating-system version and controlled exit reason;
- model release and model-delivery phase;
- HTTP status, verified-byte count, retry count, and controlled result code;
- model initialization/synthesis duration, real-time factor, thermal state,
  and low-power state;
- coarse memory/exit measurements exposed by the operating system.

Never log or persist:

- Tao Te Ching or commentary text;
- synthesized audio or a user's voice;
- complete URLs, request headers, file-system paths, hashes, or access tokens;
- Apple/Google account data, purchase receipts, email addresses, phone numbers,
  advertising identifiers, or a developer-generated persistent user ID;
- app-generated free-form exception descriptions when a controlled error code
  is available. Apple's bounded MetricKit diagnostic payloads remain local,
  excluded from backup, and are never uploaded by the app.

## iOS operating procedure

1. Keep the MetricKit subscriber active for release builds and retain only a
   bounded set of Apple-generated reports inside the app sandbox, excluded
   from backup. No payload is uploaded by the app.
2. Mark model bootstrap and synthesis intervals with low-frequency MetricKit
   signposts. Do not emit a signpost for audio samples or playback progress.
3. During TestFlight, review sessions, crashes, and tester feedback after every
   build. Reproduce model initialization and first-speech behavior on the
   oldest supported physical iPhone.
4. After release, review Xcode Organizer Crashes, Hangs, Disk Writes, Memory,
   and Terminations at least weekly for the first month. Apple crash reports
   and memory-limit terminations remain authoritative even if a third-party
   tool is added later.
5. Preserve each release archive and dSYM until that build is no longer in use.

## Android operating procedure

1. Read the newest previous-process `ApplicationExitInfo` once on Android 11+
   and record a controlled local exit classification. Deduplicate it so the same
   system record is not logged on every launch.
2. Keep model delivery and native-engine events low frequency. Do not log
   WorkManager progress callbacks or audio-buffer callbacks.
3. Enable Google Play Android vitals notifications when the production app
   record is available. Review crashes, ANRs, user-perceived LMKs, startup, and
   rendering at least weekly for the first month.
4. Treat Android vitals as authoritative for LMK/system kills and older-device
   ANRs; an in-process crash handler cannot reliably observe those events.

## Release gates

- Unit tests verify controlled classifications, sanitization, and deduplication.
- Release dependency scans find no Firebase Analytics, Crashlytics, Sentry,
  App Center, Bugsnag, Datadog, or equivalent telemetry SDK.
- TestFlight/internal testing completes model download interruption, resume,
  integrity failure, insufficient storage, native-engine failure, background,
  and cold-launch checks on physical devices.
- App Store Privacy, Google Play Data Safety, and the public privacy policy are
  re-audited after every dependency or telemetry change.

## When to reconsider a third-party service

Evaluate one minimal crash/performance provider only when at least one of these
conditions is observed:

- repeated user reports have no actionable native crash/termination record;
- non-fatal model failures cannot be tied to a controlled phase and release;
- the team needs near-real-time cross-platform alerts rather than daily native
  reporting;
- model latency needs an aggregate production p50/p95 dashboard rather than
  TestFlight/device profiling.

If that happens, select one provider, disable product analytics, omit user IDs
and content, rate-limit non-fatal events, and update both store disclosures and
the public privacy policy before shipping the SDK.
