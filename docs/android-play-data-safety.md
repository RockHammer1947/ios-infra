# Google Play data safety draft

This is the repository-backed answer sheet for the current Android release. It
must be checked again against the exact AAB uploaded to Play Console.

## Current implementation audit

- No account, sign-in, advertising, analytics, crash-reporting SDK, remote
  content service, or developer-operated backend.
- Android 11+ historical process-exit reasons and model diagnostics are reduced
  to controlled technical categories and kept in local Logcat only. They are
  not transmitted by the app; Google Play's separate Android vitals processing
  remains governed by the platform and the user's diagnostics setting.
- Reading settings and bookmarks stay in Android DataStore on the device and may
  use Android's encrypted cloud backup or device transfer. The Play-verified
  unlock flag is stored separately under Android no-backup storage and is never
  restored onto another device.
- English book content is bundled. On first launch, the app downloads the
  approximately 175 MB MeloTTS speech model from Cloudflare R2, verifies it,
  and then performs speech synthesis entirely on-device. The request contains
  no reading text, purchase state, account identifier, or app-generated user
  identifier; Cloudflare necessarily receives ordinary network metadata such
  as IP address and request headers to deliver the static files.
- The app uses Google Play Billing for a one-time purchase. It does not receive
  or retain card or bank details. Purchase state is queried from Google Play,
  acknowledged through Play Billing, and reduced locally to an unlocked flag.
- The app receives the local Google Play entitlement response needed to unlock
  content, but does not send a purchase token, order history, or account
  identifier to a Rockhammer Labs server. Google Play collects payment data
  directly under its own terms.
- If the verified on-device speech engine cannot initialize, playback reports a
  distinct engine error; it does not hand book text to Android system TTS or a
  third-party speech service.
- Manifest permissions in the verified version-one APK: Billing, Internet,
  network state, wake lock, boot-completed delivery, foreground service, and
  Android's automatically generated receiver permission. The latter three are
  WorkManager infrastructure for resilient model delivery. The app does not
  request advertising ID, location, contacts, photos, microphone, camera, or
  notification access.
- Play Billing 9.1 transitively bundles Google Data Transport, Google Play
  services base/location code, and Firebase encoder classes for Google's own
  billing implementation. The app does not initialize Firebase, request location
  permission, or include Firebase Analytics. Any payment-service processing is
  performed directly by Google Play under Google's terms; Rockhammer Labs does
  not receive that telemetry.

## Draft Play Console answers

- Does the app collect or share required user data? **Reconfirm before
  submission.** Google treats off-device transmission as collection even when
  processing is ephemeral (ephemeral handling is then marked inside the form).
  Cloudflare is a service provider, so this is not “sharing,” but the owner must
  confirm how Cloudflare uses and retains request IP addresses and map that use
  to the form's data types before answering the top-level collection question.
  See Google's [Data safety form guidance](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en)
  and Cloudflare's [HTTP log retention documentation](https://developers.cloudflare.com/logs/logpull/enabling-log-retention/).
- Is all declared user data encrypted in transit? **Yes** for the model delivery
  path: it is HTTPS-only with TLS 1.2 or newer. Recheck the complete dependency
  report before submission.
- Can users request deletion? Local app data is removed by uninstalling. If the
  final declaration includes retained Cloudflare network metadata, document the
  applicable retention/deletion route before answering this form item.
- Financial data: do not declare card or bank information merely because the
  purchase is processed by Google Play. Reconfirm the payment-provider exemption
  shown in the current Play form before submission.

Published policy URL:
`https://rockhammerlabs.com/daodejing/privacy/`

The final declaration remains the developer account owner's responsibility.
Re-run the dependency and merged-manifest audit after every SDK change and use
Play Console's App Bundle/privacy report as the last check.
