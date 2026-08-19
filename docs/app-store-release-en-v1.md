# Tao Te Ching: Chang Dao 1.0 — English App Store release checklist

Last audited: 2026-08-19

## Release scope

- [x] English-only UI and English Tao Te Ching content
- [x] American English voice is the default
- [x] Chinese language picker is hidden
- [x] Only the small, integrity-pinned English MeloTTS manifest is bundled;
      the approximately 175 MB payload downloads from Cloudflare R2 after launch
- [x] App Store name is `Tao Te Ching: Chang Dao`; in-app display name is
      `Chang Dao`; bundle ID is `com.rockhammerlabs.daodejing`
- [x] Version is `1.0.0`; the upload build number must be unique
- [x] Version 1 is iPhone-only (`TARGETED_DEVICE_FAMILY = 1`)
- [x] No account or login is required
- [x] Native-only reliability monitoring: TestFlight/App Store Connect, Xcode
      Organizer, MetricKit, and privacy-safe local logs; no third-party
      analytics or crash-reporting SDK
- [x] One non-consumable IAP unlocks all chapters: `com.rockhammerlabs.daodejing.fullaccess`
- [x] US reference price in the local StoreKit configuration is USD 2.99

The opening animation still uses traditional Chinese calligraphy as artwork.
There is no Chinese navigation, setting, chapter content, metadata, or voice in
the version 1 product flow. Replace the animation before release only if the
store version must contain no visible Chinese characters at all.

## Verified locally

- [x] Tuist generates the workspace successfully
- [x] iPhone 17 Pro Max simulator build succeeds
- [ ] New release app contains `en.lproj` and the model manifest, but no Melo
      `model.onnx`, `lexicon.txt`, `tokens.txt`, `zh-Hans.lproj`, or `melo-zh`
- [x] Unit and English UI smoke tests pass
- [x] Settings uses `System`, `Light`, and `Dark`; the focused UI test rejects
      any visible Han characters on the Settings screen
- [x] Launch `Begin` control is opaque and positioned over the video's
      lower-right star mark; the Chinese calligraphy remains as approved artwork
- [ ] Purchase, restore, interrupted purchase, and offline launch pass on a real iPhone
- [x] Release archive exports with Apple Distribution signing and an App Store profile
- [x] Build 1 uploaded successfully to App Store Connect on 2026-08-14, but it
      predates remote model delivery and must be replaced by a new build
- [ ] TestFlight build passes an internal test cycle

## App Store Connect — Codex can prepare or operate

The owner authorized Codex to prepare the App Store Connect record and upload
the first build. No final App Review submission is authorized yet.

- [x] Audit the app record and report every incomplete field
- [x] Set the primary language to English (U.S.) and omit Simplified Chinese metadata
- [x] Enter the English name, subtitle, description, keywords, URLs, copyright,
      category (`Books` recommended), and version metadata
- [x] Generate five upload-ready English iPhone screenshots at 1242 × 2688
- [x] Upload the five approved iPhone screenshots
- [x] Upload signed build 1 to App Store Connect/TestFlight
- [x] Select processed build 1 (version 1.0.0) for App Store version 1.0
- [ ] Upload a new build containing remote model delivery, replace build 1 on
      the App Store version, and attach the new build to `Internal QA`
- [x] Fill the App Review contact fields and review notes from owner-provided details
- [x] Configure the non-consumable's English display name and description
- [x] Upload the IAP review screenshot
- [x] Add the first IAP to the draft review submission
- [x] Add App version 1.0 to the same draft after the owner confirms content rights
- [x] Create the `Internal QA` TestFlight group, attach build 1, and invite
      `skankproxies@gmail.com` as an internal tester

Suggested IAP localization:

- Display name: `Unlock Full Book`
- Description: `Unlock all 81 chapters with audio and commentary.`
- Review note: `This non-consumable purchase permanently unlocks chapters 6–81. To review, open any locked chapter and tap “Unlock Full Book,” then complete the sandbox purchase. “Restore Purchases” is available in Settings.`

## Owner must provide, decide, or complete

- [x] Chinese calligraphy in the opening animation may remain
- [x] App Review contact provided: Jin Li, hello@rockhammerlabs.com,
      +1 307-381-8193
- [x] Confirm ownership or public-domain/licensing rights for the English source
      translation and the original reflections
- [x] Complete the age-rating questionnaire; current result is 4+
- [x] Complete the content-rights declaration as third-party content with the
      necessary rights
- [x] Complete Digital Services Act trader status/contact verification for EU distribution
- [x] Current Paid Apps Agreement, banking, and U.S. tax form are active
- [ ] Enter passwords, two-factor codes, API keys, or other credentials personally
- [x] Availability decision: all countries/regions except China mainland
- [x] Release mode set to manual after approval
- [ ] Personally confirm the final `Submit for Review` action

No reviewer demo account is needed because the app has no login. Review notes
should explicitly say that first launch downloads an approximately 175 MB static
voice model from Cloudflare, all text and TTS processing remain on-device, five
chapters can be previewed, and the IAP unlocks the remaining content.

## Current external blockers

- [x] Publish and verify HTTP 200 for the app-specific pages:
  - `https://rockhammerlabs.com/daodejing`
  - `https://rockhammerlabs.com/daodejing/privacy`
  - `https://rockhammerlabs.com/daodejing/support`

All three URLs are live and entered in App Store Connect. The support page includes
the company contact details. The privacy page states that the app has no account,
analytics, advertising, or tracking. It also discloses the one-time Cloudflare
model download and ordinary network metadata; reading text, bookmarks, progress,
reminders, TTS audio, and purchase entitlement remain on device except for
Apple's StoreKit transaction processing.

- [x] Fresh English iPhone 17 Pro Max screenshots generated by the UI smoke test
- [x] Curate and upload five English iPhone screenshots; iPad screenshots are not
      required because the release target is iPhone-only
- [ ] Reconfirm App Privacy after the R2 change. Apple defines collection by
      off-device transmission plus retention beyond servicing the request; verify
      Cloudflare's applicable IP/log retention before keeping `Data Not Collected`
      or declaring the corresponding app-functionality data. See Apple's
      [App privacy details](https://developer.apple.com/app-store/app-privacy-details/).
- [x] Verify Paid Apps agreement, banking, and all required tax forms are active.
      On 2026-08-14, the Paid Apps Agreement was `Valid`, Sunrise Banks account
      ending 8902 was `Available`, and U.S. Form W-9 was `In Use`.
- [x] Apply the review contact and availability selections in App Store Connect:
      174 countries/regions, excluding China mainland
- [x] Wait for build 1 processing, select it for version 1.0, and add the first IAP
      to the draft review submission
- [x] Confirm the English translation/reflection content rights and complete the
      content-rights declaration
- [x] Prepare one App Review draft containing both version 1.0 and the IAP; both
      items are `Ready for Review` (the final submission remains unsubmitted)
- [x] Configure internal TestFlight distribution: `Internal QA` has one tester
      and one build; the tester status is `Invited`

Local evidence identifies the classic English text as James Legge's translation
(for example, Chapter 1 begins “The Tao that can be trodden…” and the reflections
explicitly refer to Legge). Project Gutenberg eBook 216 identifies James Legge as
the translator and the work as public domain in the USA. Because the app displays
a pre-existing translation, the conservative App Store Connect answer is “Yes,
it contains third-party content and I have the necessary rights,” but the owner
must confirm that the modern renderings and reflections are original or otherwise
licensed before that declaration is saved.

## Recommended release order

1. Build and upload the new remote-model build, then replace build 1 in both the
   App Store version and `Internal QA`.
2. Install the new TestFlight build and run the model interruption matrix plus
   purchase and restore on at least one older iPhone and one current device.
3. Reconfirm App Privacy and every field in the draft submission.
4. The owner confirms and submits; after approval, manually release version 1.0.

The native monitoring workflow and the threshold for reconsidering a
third-party provider are documented in
[`native-observability-runbook.md`](native-observability-runbook.md).
