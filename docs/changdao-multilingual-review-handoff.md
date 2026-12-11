# Chang Dao multilingual iOS review handoff

This is a local release draft. Do not copy into App Store Connect until the
signed candidate, download origin, review instructions and disclosure are
verified against the same build. The draft does not authorize submission,
a website deployment or a price change.

## App Review

Use [the English Notes draft](../store/review-drafts/changdao-multilingual-ios.en-US.txt).
Apple's [version information reference](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information)
sets a 4,000-byte limit for these notes. The
[App Review checklist](https://developer.apple.com/help/app-review/before-submitting-for-review/complete-review/)
also calls for the tested device/OS and an explanation of core external
services. Add only the actual tested device/OS, and attach a new recording
of the same candidate if needed. Do not reuse the old first-release recording
as evidence of multilingual download or restore.

- No in-app login: do not provide personal Apple Account, TestFlight tester
  or Sandbox tester credentials to App Review.
- With a clean eligible Sandbox account, record opening a chapter, previewing
  without payment, seeing the Wi-Fi/mobile choice, declining, then approving.
  Verify the same canonical chapter stays unlocked after a locale switch.
- Capture the actual StoreKit price and successful one-time entitlement on
  a verified Sandbox build. Reinstall with the same test account, check
  entitlement before Restore, then record explicit Restore and its outcome.
  Automatic entitlement refresh is not a newly completed purchase.
- Rehearse an in-place update on an authorized test device from an older
  installed build with saved bookmarks and a known existing Full Access
  transaction. Check chapter access in both English and a new edition
  without buying again. The isolated simulator reading-state test does
  not cover an existing App Store or TestFlight purchase.
- On that candidate, add a bookmark and complete a trial chapter, then
  close and reopen the app immediately. Verify the bookmark, completed
  count and already-redeemed chapter. This is separate from migrating
  state that was saved by an older build.
- If a sixth chapter is demonstrated, explicitly choose five distinct
  chapter IDs first. Chapter 6 is not inherently locked; the free offer is
  any five chapters, not chapters 1 through 5.
- Recheck that the exact signed candidate can reach both the English model
  and the approved prerecorded catalog origin from a fresh installation.
  Attach only actual-device screenshots from the final candidate.
- On the signed iPhone candidate, begin a Wi-Fi-only prerecorded download,
  disable Wi-Fi with mobile data on, and reopen the app. Verify the job
  waits without advancing on cellular, then resumes from verified progress
  when Wi-Fi returns. Test separately that explicit mobile-data approval
  can continue the same download. Simulator tests do not prove the radio
  handoff on a physical device.

## Website updates to stage alongside this release

The published [support page](https://rockhammerlabs.com/daodejing/support/)
describes the existing voice path but not the new Wi-Fi/mobile consent
and prerecorded editions. The published
[app privacy policy](https://rockhammerlabs.com/daodejing/privacy/)
describes on-device speech but does not explain the new file delivery.
The website worktree's existing uncommitted copy describes a first-launch
175 MB model transfer. Leave those changes intact. Use version-scoped copy
for the iPhone update; do not announce feature parity on Android.

Proposed support copy, after candidate readback:

> On iPhone, open Me, then Settings and Language to select your edition.
> Text and Reflection are available without preparing audio. For the new
> editions, tap the speaker in a chapter, check the size, and choose Wi-Fi
> only or allow mobile data. Once downloaded, the chapter can play offline.
> The narration card in Settings shows preparation and storage controls.
> English uses an on-device voice after its files are prepared.
>
> To recover Full Access, open Me, then Settings and Restore Purchases.
> Use the same App Store account that made the original purchase. A restored
> purchase unlocks all editions on this platform without another charge.

Proposed audio-delivery disclosure for the app-specific privacy page:

> In the multilingual iPhone version, the text is included in the app.
> English speech is generated on your device after the voice files have
> downloaded. The other editions download prepared audio and files that
> synchronize highlighting. When you request these files, our delivery
> provider Cloudflare receives information needed to serve the request.
> For English voice-file downloads, Cloudflare keeps request logs that
> include the source IP address, requested file path and request time.
> Rockhammer Labs uses the English download logs only for delivery,
> security and troubleshooting, not for analytics, advertising or
> identifying individual readers.
> In a prerecorded edition, the requested file path can identify the
> language, chapter or reading being prepared.
> The app does not send bookmarks, your reading progress, or your StoreKit
> purchase receipt with these file requests. Playing prepared audio offline
> does not need a new download request.

This does not settle the App Store privacy label. Apple distinguishes
[request-time data from retained readable data](https://developer.apple.com/app-store/app-privacy-details/).
Check actual Cloudflare settings for the model and narration origins before
finalizing disclosure: access logs, Logpush or other sinks, retention
periods and provider handling. Review the privacy label and support copy
against those facts and the signed build. Do not infer that no data is
retained from the absence of a third-party SDK or app login.

### Delivery privacy evidence and open checks — 2026-11-09 to 2026-11-10

- **Client:** English model and prerecorded narration range requests use
  the same transfer driver. New requests do not use URLSession's cookie or
  credential stores. This limits what the client attaches; it does not
  prevent the delivery provider from seeing the request IP, path and time.
  Confirm the settings in the signed candidate before publishing the copy.
- **Existing English origin (confirmed, applies before the update):**
  the shipping model delivery configuration uses
  `models.rockhammerlabs.com/tts/melo-en/fp32-v1/`. On 2026-11-09 the
  authenticated Cloudflare dashboard, Observability → Logs → HTTP
  requests, returned matching requests using an exact Host and Path-prefix
  filter. The table displayed Source IP, timestamp and asset path.
  At least one matching record was still accessible about 20 hours after
  the request. The zone's Logpush page prompted to subscribe and its
  Workers Routes page showed no configured routes; neither prevents the
  observed HTTP logs. This supersedes the earlier API permission-only
  result. No raw request, source IP or precise event time was archived.
  The observation is a lower bound, not a configured deletion period.
  The domain- and account-level Logs views did not expose the existing
  HTTP dataset's configured period. “Add more datasets” led to a
  subscription/billing screen, which was exited without enabling or
  purchasing anything. Do not subscribe merely to inspect retention.
  On November 10 the exact-host/path query in the same zone returned
  matching rows from October 12–25, proving **at least 15 days** of
  readable history. The zone's selector did not identify an enabled
  paid dataset, and the official Manage datasets link did not resolve
  for this account. The
  [redacted observation](../store/review-drafts/changdao-download-log-readback-20261110.json)
  does not infer a maximum or deletion period. Cloudflare's
  [dataset guide](https://developers.cloudflare.com/observability/logs/datasets/)
  distinguishes the sampled HTTP view and Log Explorer. The
  [settings query](https://developers.cloudflare.com/analytics/graphql-api/features/discovery/settings/)
  gives a queryable age limit where authorized, not a deletion guarantee.
- **Private narration QA:** the local worker configuration disables Workers
  observability. That does not verify deployed settings, other log sinks,
  or provider retention. Do not use this private route or its configuration
  as evidence for the new production origin.
- **New production narration:** record the exact hostname, Worker (if any)
  and delivery path from the approved signed candidate. An authorized
  operator should check both production routes for zone/account
  [Logpush jobs](https://developers.cloudflare.com/api/resources/logpush/subresources/jobs/methods/list/),
  edge/access and security logging, and any
  [Workers Logs](https://developers.cloudflare.com/workers/observability/logs/workers-logs/)
  or downstream sink. For each, record whether IP, time and asset path are
  readable after the request, who can read them, and retention at the
  provider and destination. Record settings, not live request samples.

For the **existing app**, App Store Connect's product-page preview and
the [public US listing](https://apps.apple.com/us/app/tao-te-ching-chang-dao/id6801332005)
both show no collection, contrary to the verified retained download logs.
The [local form draft](../store/review-drafts/changdao-live-ios-app-privacy.md)
records the evidence for changing the collection answer. Rockhammer Labs
confirmed its own use is limited to delivery, security and troubleshooting,
with no analytics, advertising or user identification. Data types,
provider processing, linkage, tracking and retention remain separate
checks. The shipping English correction does not need to wait for
translated text approval or a new binary. Publish any policy or label
corrections only through the separately authorized process.

Candidate copy for an existing-version correction: “Chang Dao does not
require an app account. When it downloads English voice files, our
delivery provider Cloudflare keeps request logs that include the source IP
address, requested file path and request time. The English reading is
generated on your device; the download does not upload your reading text
or generated audio.” Revise the blanket no-collection wording in the
opening, data collection and children sections together. Include the
confirmed operator purpose, how to ask about or request deletion, and
verify applicable retention before finalizing policy wording. Do not
present the observed lower bound as a deletion schedule.

An [unpublished Astro patch](../store/review-drafts/changdao-live-ios-privacy.astro.patch)
for the tracked website page stages this existing iOS correction alone.
It does not claim Android logging parity or that multilingual audio is
live. Apply it in an isolated website checkout, reconcile the site's
other local edits separately, and set the real effective date only when
publishing. It is not a deployment artifact. Separately confirm any
account/device linkage, use of derived location, provider processing and
retention before finalizing the privacy label.

For the **new editions**, finish the equivalent origin and retention
readback with the signed candidate before publishing the multilingual
copy. The draft above does not assert that the new origin has the
same logging settings or retention.

## State and next approvals

The [current six-edition offline review bundles](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/offline-review-bundles/index.html)
contain the [editorial sheets](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/whole-book-review/index.html)
with all 521 finalized Meaning edits and [regional auditions](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/regional-listening/listen/index.html).
The [chapter coverage receipt](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/meaning-review-coverage.json)
tracks all 81 chapter IDs without adopting the five held spoken proposals
or claiming whole-edition acceptance.
They stay on NAS; no external reviewer has been contacted. An existing
findings export may be rechecked with the exact prior map rather than
asking a reviewer to start over. For editorial JSON, use
`editorial_review_handoff.py check --prior-core-map …`; optionally write
one new `--resume-output` for the reader to import in the current sheet.
For voice JSON, use `voice_review_response.py --prior-core-map … --prior-source-key …`
with the current map and key. Files are findings only. Full-edition semantic and
prose acceptance and narrator/listening evidence remain separate; the
prior voice pilots are still script-matched, not production-approved.
There is no signed multilingual TestFlight candidate or public release.
The existing permanent SKU, exclusion of China mainland, and sequencing
of the US reference price change after public availability remain unchanged.
Do not add the existing IAP as a new product just to test the updated app.

### First production render after acceptance

The [local Qwen candidate readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/qwen-runtime-candidates-v1/report.json)
keeps the ordinary and short-chunk guarded configurations separate, with
four explicit voice IDs for each. Use it only to identify the configuration
to assess; no runtime in the report is approved. The 47 historical auditions
are bound to the original queue WAV/request and matching renderer inputs.
That match does not prove the old inference-library or weight bytes, accent
quality, or current production generation.

French chapter 1 now has a [guarded Aiden Text and Reflection pair](/Volumes/local/agents/changdao-multilingual-20261105/qa/fr-ch01-guarded-text-20261112-v1/readback.json).
The completed Text control is byte-identical to the earlier ordinary
Text WAV, with the same four frame ranges and source lines. The existing
private phone preview therefore needs no replacement. The two guarded
requests match in argv, deployment pins, voice and seed; the original
ordinary Reflection is still excluded for known truncation. Reverified
blind ASR clears 80% on both, but the provisional word timings and
regional narrator review are not approved. No need to queue another
Text comparison for this source and configuration.

Use the [German chapter 1 archive supplement](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/guarded-chapter-one-archive-supplement-v1/index.html)
alongside, not in place of, the blinded regional packet. It links the exact
guarded Serena and Ryan Text/Reflection pairs without changing the blind
order or the phone app. Both Reflection takes clear the rough word screen
but fail precise cue coverage. The phone preview uses different source WAVs
and is a separate synchronization check.

After an edition has explicit current editorial, listening and regional-accent
acceptance, and the local queue is safe to run, use a **new** NAS output path.
For example, use `de-DE` only if that is the accepted region:

```sh
python3 -B scripts/narration/production_executor.py --plan --pilot-locale de-DE \
  --config .local/production-executor-v1.json \
  --book SharedContent/editions/chapters.zh-Hans.json --core-map "$CORE_MAP" \
  --acceptance "$RENDER_ACCEPTANCE" --output "$FRESH_NAS_PLAN"
```

The planner still validates the entire book and the exact acceptance file.
Only the selected locale's chapter 1 Text and Reflection can appear in
`batches`. Read `renderScope.planned`, `reused` and `blocked` for that pilot;
the `preflight` counts still cover all 972 readings. Reuse means the raw
receipt matched, not that ASR, cues or listening passed. A blocked region
does not fall back to another region or to English. The command does not
register a provider, submit work, clear a safety latch or run a model.

Keep the queued input files immutable. If an import reports an existing
failed job, inspect and use the queue's explicit retry workflow; importing
the same request again is not a retry. Complete audio, independent ASR,
cue and device checks for this pilot before planning the remaining approved
readings. This pilot is not the complete multilingual release.
