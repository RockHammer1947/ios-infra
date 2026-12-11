# Chang Dao multilingual release

## Isolate the first two formal French recordings — 2026-11-15

The nine-wave worklist opens with chapters 1, 8 and 38. The standalone
chapter-one production plan did not previously carry that smaller scope into
the guarded PCM and blind timed-ASR handoffs. `french_wave_handoff.py --pilot
--wave 1` now uses the chapter-one planner and stages only the two chapter-one
readings or their exact receipts. Intake rejects extra, omitted or duplicated
tracks, a later wave labeled as the pilot, and a plan with different counts.
Normal wave 1 still covers all three chapters and reuses matching receipts.

The real NAS dry run with the pending acceptance record blocked both pilot
tracks, produced zero jobs and left no handoff directory. Positive scope and
negative integrity checks are automated fixtures; no audio has been generated.
Evidence: `production-ch01-pilot-gate-readback-v1.json` in the French QA
directory. The only remaining admission decisions for this pilot are the
current manuscript, listening quality and accent. No queue, R2, TestFlight,
App Store or English changes.

## Verify French delivery AAC on the source PCM clock — 2026-11-15

Reproduced an offline packaging gap: a different equal-length AAC satisfied
the release preflight after recalculating the technical package's object
digests, despite the cues being derived from the original WAV. French-only
preflight now decodes the actual delivery bytes and checks sampled windows
inside each source passage for waveform match within ±1 ms. It rejects
materially unmatched active windows and requires a strong match in every
passage. Byte hashes are checked again after decoding. Hash/codec/duration
checks, raw ASR verification, and exact human approvals remain separate.

On NAS, the existing chapter 8 Text package passed (3 passages, 14 strong
windows). The retained chapter 8/38 Reflection diagnostic encodes passed the
PCM leg (31/41 passages; 129/182 strong windows, 1/3 inconclusive active
windows). An active window at 74.12 s in chapter 8 Reflection demonstrates
why one sub-.95 window is not itself evidence of a wrong clock; each passage
must still contain positive evidence. These checks do not approve acoustics,
French pronunciation, word timestamps, or unseen samples. Records:
`delivery-pcm-preflight-readback-v1.json` in the French NAS QA directory.
No production approval, queue submission, R2 upload or App Store change.

## Capture a French store artwork review set — 2026-11-15

Six 1320 × 2868 RGB PNGs use native iPhone 17 Pro Max simulator captures
from the French-first two-edition fixture with the pinned current French book.
The reader test captured Text, Reflection, Contents, a real saved bookmark,
and the trial gate with restore visible. The trial gate exposed the test
fixture's USD price; it is deliberately not in the reviewed artwork. Contents
takes its place until storefront pricing is verified on the actual candidate.

A second test downloaded the pinned chapter-one QA media from local HTTPS,
captured visible word highlighting during playback, then backgrounded and
terminated the app. With the local origin disabled, both cached modes played
and Reflection resumed with visible highlighted glyphs. The wire log shows
seven 206 responses before outage; the only 503 after outage was the independent
negative control. This does not verify the production origin or timing quality.
Both tests passed. An initial fixture bootstrap used macOS LibreSSL, which
does not accept the test's `verify -verify_ip` option; rerunning with OpenSSL 3
kept strict certificate validation and passed. The dedicated simulator with
the temporary CA was deleted and default Tuist generation restored.

The review set and hashes are in `.local/french-store-artwork-v2`. Verify and
recapture against the final TestFlight candidate before uploading. No changes
to the English assets, French text or audio, R2, product settings or App Store
submission.

## Read back historical French render lineage — 2026-11-15

Reconciled the stable completed-job selection with the pinned 162-reading
French edition and the six-track technical ledger. Fifteen completed French
WAV attempts contain four short voice tests, two older spoken scripts, one
non-Aiden take and eight exact current-script Aiden takes for six readings.
The short guarded command, seed and historical input pins match for chapter 1
Text and chapters 1, 8 and 38 Reflection. All four also replay the guarded
PCM checks. Chapter 1 Reflection still has an older manuscript-file pin,
despite matching the spoken script. Chapters 8 and 38 Text have only plain
takes. The guarded chapter 1 Text WAV is byte-identical to the plain QA WAV.

These are diagnostics, not production receipts. The current guarded runtime's
model closure was verified separately; matching historical command and input
pins does not prove historical weight bytes, accent, pronunciation or timing.
There are zero production receipts and no matching queue WAVs for the other
156 readings. No model inference, queue mutation, audio asset changes, R2,
TestFlight or App Store operation occurred.

## Keep exact French numeric notation separate from actual alignment mismatches — 2026-11-15

The strict alignment path now recognizes audited standalone French cardinal
digits 2–9 against the same source word. It preserves the source spelling,
UTF-16 offsets, recognizer clock and original transcript. Wrong digits,
signs, compound numbers, ordinals and unrelated word substitutions remain
blocked. A chunk-level match is logged even if another chunk blocks the track,
and does not approve word timing or narration.

On the six retained diagnostic readings, chapter 8 Reflection's chunk
11 (`Sept façons de bien faire` versus `7 façons de bien faire`) is the
only removed text-form flag; its seven other flags remain. No new full
track passes and no TTS, cue files, app, cloud or store changes. This
is a limited orthographic mapping, not an accent or listening verdict.

## Verify French bundled narration resumes after background termination on an iPhone — 2026-11-15

On the iPhone 12 Pro (iOS 26.7.1), the independent QA Build 13 played
chapter-one Reflection to 6%, entered background and was terminated without
Pause or Stop. A fresh process retained the Debug-only lifecycle marker and
offered `Reprendre (passage 10/122)`. Playback resumed at 6%, advanced again,
and the Text tab played separately without using the Reflection checkpoint.
Neither reading required download consent; these were exact bundled preview
assets, not the R2 or TestFlight path. No material or timing approval.

The first test hit a localized restart selector, and later attempts exposed
that XCUIApplication state alone could still report foreground while another
app was visibly foreground. The passing test observes the old process's real
background scene event using a unique persisted marker, enabled only in the
private Debug bundle for that test. No release behavior was changed.
The App Store app remains 1.0.1 (6); default Tuist graph restored.
One XCTest passed, no failures or skips. No inference or store/R2 operation.

## Verify local AAC delivery clock on the French chapter 8/38 Reflection WAVs — 2026-11-15

Shared the existing AAC encoder (24 kHz mono, target 48 kb/s) between
package generation and this local diagnostic. Encoded the exact two retained
WAVs on NAS; neither the WAVs nor the candidate cue bytes changed. All 72
passages have at least one strong comparison window; all 191 windows with
correlation ≥ .95 measured zero sample lag. ffprobe and the native
AVAudioPlayer agree with the declared 358.68 and 485.36 seconds. The ffmpeg
PCM decode has 448 and 384 extra samples at the tail, both within one AAC
frame, not a measured shift in speech timing. These two files total
5,387,984 bytes compared to 40,513,008 bytes of source WAV.

Native low-energy screening on the same candidate cues still finds 35/44
possible early highlights on the AACs vs 35/43 on WAV. At chapter 38,
paragraph 65, word 12 (`Laozi`, ~5:12), the -48 dBFS low-energy interval
ends at the same 312.648042 s in both files. The AAC interval begins
17.709 ms earlier, crossing the scan's 35 ms inclusion condition; -54 dBFS
does not support moving only its start. This is a waveform-threshold
difference, not observed decoder lag or a confirmed phoneme onset. Keep for
listening; do not shift the whole timeline or approve either reading.
Three targeted clock tests, including real AAC conversion, passed;
the 17 packaging and two PCM-clock tests also passed. No model inference,
release assets, R2, app installation, TestFlight or App Store updates.

## Recheck the French blind-ASR handoff against raw recognizer outputs — 2026-11-15

The read-only ASR intake binds a completed queue attempt to its exact staged
French WAV/sidecar set, admission hashes, and the current Swift script. It
recomputes each source clip digest and each merged word timestamp from the raw
recognizer result plus the source frame offset. Diagnostic inputs are explicitly
separate from production waves; the latter must also bind the wave's accepted
edition and render receipts. The output feeds strict technical QA and never
grants a timing, pronunciation, or release decision.

Replayed the archived chapter-8 and chapter-38 Reflection job on unchanged
NAS files: 31 + 41 source clips matched, the known 98.58% / 97.06% lexical
screen results reproduced, and strict word alignment is still under review
for both. Ten passages are machine-ranked for priority listening before
reviewing already corroborated headings or likely notation/term differences.
The priority rank is not a confirmed misread. Tests reject a changed clip,
changed timestamp, changed queue pin, or added ASR prompt. No neural jobs,
build, publishing action, manuscript edit, or external data transmission.

## Prepare exact French-only production handoffs — 2026-11-15

The French-only nine-wave schedule now has a non-submitting production
handoff. It bounds each wave to 20 tracks, checks the current edition and
guarded Aiden runtime, excludes all other locales, and leaves matching raw
render receipts out of the missing-render batch. Before timed blind ASR,
it revalidates the complete wave's exact receipt, script, raw hashes,
guarded 24 kHz PCM and inter-passage silence. Expected words are not put in
the ASR request. Neither stage registers providers, starts jobs, approves
cues or publishes files.

The real French full-edition dry run returned 162 blocked and zero planned.
The empty acceptance file was rejected with no output directory or queue
changes. A local, byte-checked audition page presents 18 seconds of Aiden
and four focal passages, linked to the exact edition and runtime. This is
not editorial, accent or timing approval. Both local queues used by this
feature remain unchanged (the Chang Dao-specific queue is paused, empty).
No new inference, device install, R2/TestFlight upload or store mutation.

## Reduce early French highlights and reconcile three pilot chapters — 2026-11-15

The exact chapter 8 and 38 Reflection WAVs (31 and 41 passages) stayed on NAS.
Blind Whisper checked both whole chapters; separate local Qwen ASR verified
chapter 1's two controls and ran 32 suspected clips. Three suspected changes
were shared and remain listening questions, not rerecord requests. In chapters
8/38, seven bounded second-pass clips included exact PCM controls, context
for the two low-agreement passages, and the 49-word chapter-8 passage.
The chapter-8 heading matched with context; the long sentence matched in full.
Chapter 38's fruit/flower heading still needs perceptual confirmation.

Two local A/B candidates retain the whole WAV, script, unflagged word times,
word ends and paragraph boundaries. The native reader clock now estimates
the first visibly highlighted Swift Character using the reader's own code.
Three noise thresholds and a 120 ms residual word window support 28 and 18
changes. The waveform screen retains 35 and 43 findings, including 12 and
17 with visibly highlighted characters at least 180 ms before the low-level
interval ended. Waveform energy is not a phoneme timestamp. No release cue
or recording was replaced.

The scoped 162-track ledger now has six diagnostic inputs: one strict
alignment pass, five pending review, and 156 missing. The old candidate's
executor pin was stale. Refreshed the runtime candidate record, checking
all 16 Qwen model files and tracing retained auditions. No approval was
carried forward; full production remains gated on the current French text
and narrator evidence. The independent queue is paused and empty; both
additional ASR runs retained 24 GiB and recorded zero swap growth.
The physical iPhone 12 Pro on iOS 26.7.1 was upgraded in place from QA 12
to QA 13. The separate store 1.0.1 (6) did not change. The targeted XCTest
passed both chapter-one tabs without download consent, with visible
Reflection highlighting during playback and cleared on Stop. The signed
offline files match the QA stage, and the default Tuist graph was restored.
This does not measure audible sync, production network or StoreKit. The
Python suite ran 373 tests (two skips). No R2, TestFlight, store or other
locale changes.

## Prepare the handoff for the two existing French guarded runs — 2026-11-14

Added a local, non-submitting handoff for the designated chapter 8 and 38
Reflection jobs. Checks the queue output hash, archived request and input
pins, French Aiden model and seed, full 24 kHz PCM, measured chunk rate and
exact 220 ms synthetic gaps. Does not infer correctness of the words or
publish cues. On success the next step is a private timed ASR request only;
it sends no expected text to the recognizer. Synthetic end-to-end cases
cover exact output, missing or tampered WAV, and non-silent gaps. The real
guarded chapter-one Text passed the PCM validator. The live two-job queue
is paused; invocation against it safely refused to stage results. No new
jobs, audio, phone installation, R2 or App Store actions.

## Build a non-executable French-only 162-track worklist — 2026-11-14

Checked every current French Swift speech identity against the QA ledger
and the exact short-passage renderer's splitter: 64,709 normalized word
tokens and 2,437 passages, with the spoken word order unchanged. The first
wave contains the six tracks of chapters 1, 8 and 38: four retained
diagnostic takes cannot be called approved reuse, and two queued guarded
reflections are marked do-not-duplicate. Eight subsequent waves cover all
remaining readings; the worklist has no queue requests. Four sentences are
46–54 whitespace words despite the 45-word target, which intentionally
preserves individual sentences. Check chapter 8 Reflection passage 12 for
truncation in the first diagnostic render, then the named chapter-15 and
51 passages in later work. Historical Aiden rates imply 7.3–7.8 audio hours
and 157–169 MB AAC before cue and retry overhead; they are not guarded-run
throughput or a completion estimate. The live queue is still paused with
only the two French jobs, zero running, and their provider uses a 24 GiB
reserve. No production acceptance, rendering, R2, phone or store changes.

## Triage the current French chapter-38 Text without changing the audio — 2026-11-14

Bound the current Swift speech script and the retained chapter-38 WAV,
sidecar, independent transcript, QA AAC and cues to their exact hashes.
Although the preview used an older script-file revision, the spoken digest
and every app-visible cue segment match the current script. Strict lexical
matching fails only in the closing 19.36-second chunk; listen for `d’avance
est la fleur` and `au fruit` before any rerecord decision. Exported the exact
PCM clip and four chapter-position jump points to a private listening page.
Of 12 WAV/AAC comparison windows, 10 correlated at least 0.95 at zero lag
and two lacked enough acoustic activity. The three flagged `quand` windows
would leave 79–111 ms if only their starts moved; `Celui` fails the
cross-threshold consistency check. No cue was changed, no release gate
was promoted, and the pause, installed apps and remote state are unchanged.

## Separate French-first store and review copy from the future rollout — 2026-11-14

Prepared a standalone en-US/fr-FR store draft and a conditional App Review
walkthrough covering language selection, shared trial, first download,
offline playback and restoring the existing permanent unlock. The
scope-aware mechanical lint rejects a future all-region draft, extra
locale rows, common out-of-scope language claims and changes to the product
metadata flag. Both draft scopes still pass their own checks. The French
and English keywords fit the current Apple 100-byte reference rule at 71
and 69 bytes, respectively. Screenshot copy is a capture plan only.
No store changes; requires approved audio, final screenshots and a passing
TestFlight build before submission.

## Verify the French-first trial and narration-consent paths — 2026-11-14

A task-owned simulator ran the two-edition complete-catalog fixture under
the normal access rules (no review bypass). The language picker offered
only English and French; a German system language fell back to English.
Using chapter one in English let the same chapter open in French without
spending again; chapter two stayed gated. The French consent sheet showed
one chapter for a trial reader (corrected the singular), and 81 with the
Debug-only entitlement override. Wi-Fi and cellular were separate choices;
both tests cancelled without accepting. The preferences showed `fr-FR` and
one trial chapter, with no durable download journal. Restore exists in the
trial and settings UI but was not executed. The fixture uses synthetic
entries outside the exact chapter-one media; it is not a release candidate.

Two UI tests, eight scoped Swift tests and eight lane tests passed. The
initial switch assertion used the argument-domain `contentLanguage` override
and could not reflect the user's selection; the passing run uses system
locale to choose the starting edition and reads the saved setting back.
No phone install, real purchase, TestFlight, R2 change or queue execution.

## Separate exact French source clips from recognition disagreements — 2026-11-14

Rechecked the 32 outstanding chapter-one French Reflection differences and
both controls against the unchanged source WAV and pinned PCM hashes. Wrote
an eight-clip local listening packet. Triage: 8 potential changes for
priority listening, 14 dominated by romanized terms, 7 context-dependent and
3 spelling/number presentation. These categories order listening only;
they do not grant text, pronunciation or timing acceptance or remove any
of the 32 clips from the full blind comparison. Added a comparison gate
that rejects mismatched PCM and bad controls, and separates exact support
from matching suspicions requiring a listen. It was tested with fixtures,
not executed against a new recognizer result. Two diagnostic synthesis
jobs remain queued and paused. No device, narrator, media, R2 or store changes.

## Validate a French-only listening pilot and one timing outlier — 2026-11-14

Built a signed, Debug-only QA Build 13 with the pinned French 81-chapter
manuscript and shipped English. Verified the signed app has no other new
locale resource, no production catalog and no model payload; the English
model manifest is unchanged. The four chapter-one assets match the sparse
QA catalog, seven chunk hashes and the retained transport receipt. iOS
simulator tested both tabs' playback progress without a download prompt and
visible Reflection highlights. No phone install: retained QA Build 12 and
store 1.0.1 (6); restored the default Tuist graph.

French chapter-eight Text's technically packaged AAC and cues match the
prior QA files exactly. Its exact 93-word sequence does not settle timing:
one `dans` at ~0:24 lights about 207 ms before the AAC leaves a low-level
interval. Three thresholds on the raw WAV agreed within 10 ms. The shared
native verifier passed one same-audio A/B change; the other five flagged
leads fall below this review's 180 ms threshold. No alternative cue was
published or installed; audible timing and tone still need listening.
The two queued French Reflection jobs remain paused. No store or R2 writes.

## Unblock German chapter-one playback in the private iPhone build — 2026-11-14

On Build 11, Safari could open the QA hostname, but restarting the German
Reflection download still did not play. The previous handset-side request for
the actual media timed out before HTTP. The reason that app network path
timed out remains unverified; no origin, TLS or consent setting was changed.

Debug-only **Chang Dao QA Build 12** carries the exact German chapter-one
Text and Reflection AAC and cue files from the existing private catalog
(four assets, six verified chunks, 3,451,511 bytes). The app checks size
and whole-file SHA-256 and uses the same playback and highlight path.
The bundle lookup requires the QA application ID; other tracks keep using
the existing delivery path. No saved QA data was cleared. Build 12's other
17 JSON resources are identical to Build 11. No model was added.

Upgraded only the QA app in place on the iPhone 12 Pro (11 → 12); the
separate store app remains 1.0.1 (6). The iPhone and simulator each passed
the focused UI test: both tabs reached playback progress without download
consent; Reflection drew the spoken-color highlight and cleared it on Stop.
50 Audio tests passed on iOS Simulator. Audible output and perceptual sync
are still for human listening. No Cloudflare, TestFlight or App Store change.
See the [handset test instructions](changdao-iphone-narration-qa.md).

## Verify a bounded French Reflection cue correction on the exact media — 2026-11-14

Rebound the French chapter-one Reflection QA AAC and cues to the verified
private delivery receipt, and required the exact current Swift segment
layout and the retained ASR's original WAV. Replayed the waveform at
−54/−48/−42 dB. The six selected first words previously lit 260–277 ms
before the recorded low-level interval ended; all three thresholds agreed
within 25 ms, the raw WAV −48 dB boundary matched AAC within 5 ms, and
each cue retained at least 120 ms after the proposed change. Conservative
skips include the highest-ranked `On` because too little of its cue would
remain. DAW/phone sound and actual phoneme starts are not established by
this energy screen.

The [local A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch01-reflection-pause-ab-v1/index.html)
keeps the same AAC and modifies only six word starts. Native AVAudioPlayer
decoding, exact Swift cue contract and before/after highlight checks passed;
two new threshold/guard tests passed. No original recording or distributed
cue was edited. Also prepared the [blind follow-up inputs](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/ch01-reflection-second-asr-v1/preflight.json)
for 32 still-discrepant Reflection chunks and 2 exact controls, omitting the
already corroborated heading. Reference text stays out of the ASR request.
Not submitted or run. The two queued French synthesis attempts remain
paused pending explicit resume; no R2, TestFlight or store change.

## Isolate and verify the French-first iOS release path — 2026-11-14

The active release now targets `en-US` + `fr-FR`. The build, exact-stage
receipt, archive/IPA check and Fastlane upload gate all enforce that scope.
The previous six-region scope remains explicit for later use. The English
book, manifest entry and model contract are pinned; an extra locale's
chapter JSON or catalog fails the exported-bundle check. Dry-run rendering
and technical audio QA now have one-edition scopes. None of these steps
can manufacture an approval or skip the 162 French readings.

The Debug-only iOS 27.0 simulator contained only English and French chapter
resources and one French catalog. With the exact French chapter-one QA
audio and cues, it advanced Reflection, relaunched after a simulated
HTTPS origin outage, played Text and resumed Reflection from its saved
position. Seven verified ranges went through strict loopback TLS; no app
media request hit the disabled origin, and a host control returned 503.
The fixture contains diagnostic cues for the sample and synthetic catalog
rows elsewhere. It is not signed, production-approved or handset evidence.

Rechecked the live NAS book against its current Swift speech inventory.
Of 162 French entries, four retained takes had current pinned timing inputs.
Chapter 8 Text was packaged after passing strict cue validation; chapter 1
Text and Reflection and chapter 38 Text still need timing review. The
remaining 158 entries have no usable current candidate in this run. The
correlation scan of the exact raw WAV vs decoded QA AAC found zero sample
lag in every strong window (multi-window coverage: 4/4 Text and 46/48
Reflection chunks). This points away from an encoding offset without
accepting any cue times.

Two diagnostic guarded Aiden/42 Reflection requests for chapters 8 and 38
are imported (`16e4303933fc`, `760a9e6c461d`) with inputs and model closure
checked and a 24 GiB reserve. The worker is alive; the isolated queue is
still paused, two queued and zero running, awaiting explicit resume.
The guard's live `psutil` sample rose to 41.67 GiB; the earlier menu-bar
total-minus-used estimate is not its admission metric. The separate
[production admission dry run](/Volumes/local/agents/changdao-multilingual-20261105/qa/french-first-technical-qa-20261114-v1/production-gate-readback.json)
emitted no production jobs: all 162 remain blocked without current
edition and runtime acceptance. For the local infrastructure changes,
the Python 3.14 narration and store suites and Ruby lane tests passed;
the system Python 3.9 is too old for unrelated test utilities. No inference, R2
or store write, device install, pricing or English change. See the [French-first release checklist and
listening links](changdao-french-first-release.md).

## Recover interactive narration from a stalled download — 2026-11-12

The handset could reach the QA hostname in Safari but the existing QA
download still did not advance. Reproduced the app-side defect: confirming
Listen again left the active, zero-progress background task in place. The
specific reason iOS did not deliver bytes to that task is not established.

An accepted on-screen Listen now prioritizes the current reading's audio
and cues in a bounded foreground session. It can replace a stale task
without losing verified chunks or changing per-file cellular consent. An
inactive app returns unfinished authorized work to the background queue;
repeated timeouts expose Retry and a manual retry clears the stale failure
before preparing again. Other editions, assets and the English model
configuration are unchanged.

The regression suite plus loopback HTTP checks passed (94 named tests, one
optional media-fixture skip). The iOS simulator exercised the private QA
origin and advanced German chapter 1 Reflection playback and highlighting.
With the final source and a separate local HTTPS fixture, the iOS simulator
also played both tabs from cache after relaunch with the origin returning
503, and resumed Reflection at its saved point without any media request.
Signed arm64 QA Build 11 matches Build 10's 17 JSON resources byte for byte.
Upgraded only **Chang Dao QA 1.0.0 (10 → 11)** in place on the iPhone; the
store app is still **1.0.1 (6)**. No R2, TestFlight or App Store changes.
The handset did retry and terminated with `.network`, four pending files
and zero downloaded bytes. A bounded, Wi-Fi-only `URLSession` probe from
the QA process, outside the download coordinator, timed out before HTTP
for both the one-byte Reflection audio range and the QA origin root
(`NSURLErrorTimedOut`, -1001). The same process got HTTP 200 from the
company website. This isolates the remaining failure to the handset app's
current path to the QA origin; it does not determine the underlying DNS,
proxy or routing cause. The debugger was detached and only the three
task-generated diagnostic cache records were removed. Retest on another
Wi-Fi network before changing the origin or attempting handset playback
acceptance. See the
[handset checklist](changdao-iphone-narration-qa.md) and
[install readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-private-qa-build-11-20261112-v1/verified-install.json).

## Diagnose a physical iPhone German download that stays at zero — 2026-11-12

On QA Build 10 the iPhone journal has four pending German chapter-1
assets, all Wi-Fi-only and not paused. The first item is Reflection
audio. No file or verified chunk is installed; the actual app-scoped
CFNetwork temporary file is zero bytes. A separate read from the Mac
using the existing test bundle's origin verified all ten German asset
first-byte ranges and all six exact chapter-one chunks, with HTTP 206,
strong ETags and the expected digests. A bounded, QA-filtered iPhone
Console capture produced no matching error and was stopped.

This isolates the wait before the phone receives audio data, not the
player or a full-edition download. The phone's current Wi-Fi path versus
an iOS background transfer stall is still open. Next: use a known good
Wi-Fi connection, retry the same chapter, and compare Safari reachability
to the QA hostname if it stays at zero (unauthenticated root 404 is
expected). No app data or build, network setting, Cloudflare or store
state was changed. [Readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-de-ch01-download-stall-20261112-v1/verified-readback.json).

## Install private QA Build 10 on the iPhone — 2026-11-12

Reverified the existing signed development artifact and exact
`com.rockhammerlabs.daodejing.listeningqa` identifier, then upgraded that
app in place on the unlocked iPhone 12 Pro. Before/after device readback:
Chang Dao QA **1.0.0 (9) → 1.0.0 (10)**; the separate store app remained
**1.0.1 (6)**. No uninstall or store-app installation was performed.
The user will run the [handset checklist](changdao-iphone-narration-qa.md);
offline resume and audible highlight sync on the phone are not yet verified.
[Install readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-private-qa-build-10-20261112-v1/verified-install.json).

## Sign private iPhone QA build 10 with the tested resume fix — 2026-11-12

Prepared **Chang Dao QA 1.0.0 (10)** as a development-signed arm64
device app, not an archive or TestFlight upload. The first invocation
reported a missing development team. Reused the existing, valid Build 9
profile's team for this command only; no signing configuration, profile
or App ID was changed. Verified the actual strict signature, precise
`com.rockhammerlabs.daodejing.listeningqa` development entitlement and
target-device membership. The checked source matches the successful iOS
outage run, and the new Audio binary contains its checkpoint field.

All 16 checked resources match Build 9 byte for byte, including six
complete chapter files (486 chapters), six private catalogs (25 readings),
the QA English book and model manifest. No production narration catalog,
recording or model payload is included. The normal Tuist graph is restored.

[Signed build readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-private-qa-build-10-20261112-v1/verified-build.json).
The phone reports passcode required. This is an install-ready artifact,
not a device install or handset playback receipt. When the connected
iPhone is unlocked, upgrade only its existing QA bundle and read back
both bundle versions. The [handset checklist](changdao-iphone-narration-qa.md)
separates playback recovery from editorial/voice approval. No R2 or
App Store update, audio generation or price change.

## Pass the actual iOS background termination and origin-outage replay — 2026-11-12

Mac first-launch authorization is now complete: Xcode 27.2 returns 0 and
CoreSimulator is 1174.21. Used an already installed iOS 27.0 runtime
with a task-owned iPhone 17 Pro; the installed 27.1 runtime only offered
iPhone Duo. The iPhone 12 Pro is detected but locked; its current app
inventory was not re-read and no phone install was attempted.

The first simulator build crashed before reading: the private book stage
has only the six new texts, while the release-style fixture graph now
also requires `chapters-en.json`. The fixture copies the byte-pinned
shipping English file from its existing template and checks the actual
test-target bundle before launch. The private stage, source English and
production artifact gates are unchanged. The next UI test passed but its
host negative-control probe rejected the ephemeral CA's missing key
usage. The fixture now produces a strict-valid loopback chain and checks
it before build, without bypassing TLS validation.

On a third fresh simulator the complete run passed (one test, no skips).
German chapter 1 Reflection reached 8%, the app went to the background
and was terminated without Stop, and after the origin was disabled,
Text played from cache and Reflection offered `Abschnitt 12/128` and
resumed at 8%. Read back all four installed files against their exact
SHA-256s and six expected online ranges. After the cutoff there were
zero app media requests and a separate strict-TLS request returned 503.
Five fixture tests passed. Deleted only the task-created simulators and
temporary TLS private keys, and regenerated the default Tuist graph.

[Simulator readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-narration-outage-simulator-20261112-v1/verified-readback.json).
This is one German simulated origin outage, not handset, TestFlight,
radio, accent or perceptual sync evidence. The current six-edition
approval intake still has no positive returns. First accepted region can
enter the pinned production pilot; no full release, audio generation,
handset install, R2 change, store action or pricing change was made.

## Locate the Xcode authorization wait and pin the next iOS replay — 2026-11-12

Opened the installed Xcode and started its required system-component
update. The dialog says “Waiting for other install tasks on the system,”
but the running installer is blocked in `AuthorizationCopyRights`.
The system authorization log names Xcode and `system.install.apple-software`;
its SecurityAgent is live. This does not establish another active installer.
User-side authorization is still needed. First-launch status remains 69.
Did not intervene in other installers, remove locks or change authorization settings.

Rebuilt the current batch-17 private book stage into a disposable directory
and compared all 14 staged JSON files byte for byte to the existing stage.
All six editions (486 chapters) and 25 private cue layouts match. The
outage fixture now verifies the exact catalog reading, stored origin
readback, audio and cue SHA-256s, every chunk, and cue identity before
launching a simulator. Its `--verify-only` path checks the real German
chapter 1 Text and Reflection: four files, six chunks, no origin request.
Three Python tests include same-path stale catalog, bad chunk and incorrect
readback status. This is input evidence only; the iOS test did not run.

After the local Mac authorization succeeds, check that first-launch status
returns 0, then boot the dedicated **Chang Dao QA Origin Outage** simulator.
Use `private_qa_origin_outage.py` with the current
`.local/private-book-review-b17-20261110-v1` stage, the retained NAS
`qa/private-listening-qa-20261109-v1` evidence, the existing synthetic
`.local/changdao-staged-ui-fixture-v1` catalog template, and fresh output
and DerivedData paths. This is separate from signed-device/TestFlight QA.

[Readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-narration-replay-input-20261112-v1/verified-readback.json).
No new editorial return or edition approval, new audio, phone install,
Cloudflare write, App Store update or price change.

## Preserve prerecorded progress if the process ends without Stop — 2026-11-12

The recorded session originally wrote resume progress only on Pause,
Stop or completion. Using the existing German chapter 1 Reflection
AAC and cues, the muted macOS decoder reached two completed segments
after switching the session to inactive, but the old code still returned
no saved marker. The session now records a checkpoint only when the
completed segment changes. The key remains scoped to locale, chapter,
reading and cue hash; finishing clears it. English uses a different path.

With the fix, process 71597 was still playing at 4.314 s after entering
inactive at 1.630 s. The controller killed that probe without calling
Pause or Stop. Process 71656 then read segment index 2 from the isolated
preferences, started at its cue at 4.54 s and advanced to 4.835 s.
The exact two cached assets passed SHA-256 checks; neither process
started a transfer. The four local recorded session/player/download/cache
suites passed all 53 tests, including advancing a background checkpoint
and clearing it on completion.

The opt-in iOS origin-outage test now backgrounds and terminates the app
before testing Resume, with the existing Stop/clear-highlight check kept
in the separate listening test. It typechecked with Swift 6 against the
actual iOS Simulator SDK, but did not execute. Xcode first-launch status
still returns 69; this turn's task-owned `devicectl` wrapper and first-launch
child were stopped. Complete Xcode setup before running the fixture.
This is not a real iOS background-audio or device receipt.

[Local readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-narration-background-resume-20261112-v1/verified-readback.json).
No candidate, handset, manuscript, QA asset, Cloudflare, pricing or store
change. The current batch-17 map and scoped review intake still have no
accepted production editions; the last bound preflight has all 972 held.

## Verify native cold resume from exact cached QA audio — 2026-11-12

The previous iOS outage test had exercised Start over, not Resume. A
new local macOS probe compiled the production recorded-narration cache,
session, cue and player code. It installed the exact two German chapter 1
audio/cue pairs through the content-addressed cache and decoded them with
AVAudioPlayer muted locally. All four final cache hashes match the existing
Cloudflare QA receipt. A rejecting test transport saw zero starts.

One process stopped Reflection at 118.89 s after a diagnostic seek and
persisted index 32 of 128. A second process read that marker from the
isolated preferences and began at its segment's start, 118.74 s. The native
clock advanced to 119.03 s, and cached Text independently started at 0.
No preference or cache in the real app was used. This verifies graceful
Stop/relaunch on the native runtime, not a force-quit while playing, iOS
action-sheet behavior, real radio handoff or audible word-onset timing.

The opt-in iOS outage UI test now waits for meaningful online progress,
chooses the localized Resume action after relaunch, and checks that the
offline clock did not start over. The test typechecked against the iOS
Simulator SDK with the real XCTest Swift overlay but did not run. Xcode
27.2's first-launch check exits 69, and its simctl wrapper expects a newer
CoreSimulator than installed and waits in first-launch setup. The two
task-owned probes were stopped; no license, components or global developer
setting was changed. Complete the existing Xcode setup before replaying
the dedicated simulator fixture.

[Native readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-narration-cold-resume-20261112-v1/verified-readback.json);
local probe: `.local/changdao-offline-resume-20261112-v1/Probe.swift`.
No TTS, signed app, handset, private QA asset, R2, store or price change.

## Calibrate the four open German Reflection starts under two contexts — 2026-11-12

Replayed the exact handset source with the existing local German acoustic
model: four unresolved words plus three waveform controls, each with two
source crops. Re-read all 14 source ranges and PCM hashes, current spoken
script, and both private playback asset hashes. The thresholds and role
assignments were frozen before inference.

Both contexts put the four forced starts 0.25–0.40 s after the QA starts,
with a maximum crop-to-crop shift of 0.01 s. Three also match the nearby
unprompted word sequence; the shorter `noch` context does not. Only two
of three waveform controls pass. `Wer` was just as stable and lexically
matched, but its estimate fell about 92 ms after the waveform bracket.
This fails the frozen control gate: none of the four new starts is
approved and no transcript difference is promoted to a confirmed misread.

[Local four-point A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/de-ch01-reflection-context-timing-20261112-v1/index.html)
uses the existing QA AAC and highlight renderer. A is unchanged; B is an
explicitly unaccepted hypothesis with only four start fields different.
Word ends, text, neighboring cues and audio are identical. The comparison
is not installed or uploaded. [Exact readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/de-ch01-reflection-context-timing-20261112-v1/verified-review.json).
The CPU job completed under the 24 GiB reserve, without swap growth.
The isolated queue is paused with no active or queued work. No TTS,
manuscript, QA asset, R2, store or price change.

## Recheck the two French Text recognition differences on the same PCM — 2026-11-12

Ran the installed Qwen3-ASR locally, without manuscript text, on the
four exact source chunks. The two controls cleared the 80% rough screen
but neither was exact in the second engine. The last chunk matched the
manuscript exactly, including both `Mystère` instances where timed Whisper
used the plural. The other contrast still differed; the two occurrences of
`nommons` were right in timed Whisper but varied between the second engine's
isolated, 18.54-second contiguous, and full-reading inputs. The PCM was
identical in those overlaps, so none of these text differences alone
establishes an actual misread. No TTS rerun or prose change.

Replayed the strict word-cue validator against the same current script
and timed transcript: it still rejects exact coverage. The second engine
reports no word times. On the last chunk, timed Whisper estimates 34.46 s
for the start of the sentence's `Mystère`; the current QA cue starts at
34.13 s and the existing local A/B alternative starts at 34.64 s after a
quiet interval. Those are diagnostic clocks, not a listener verdict.
The handset and both QA assets remain unchanged.

[Exact-source follow-up](/Volumes/local/agents/changdao-multilingual-20261105/qa/fr-ch01-text-second-asr-20261112-v1/verified-review.json).
Both ASR jobs completed with no swap growth; the 24 GiB guard stayed in
force and the independent queue is paused with no queued or running work.
No edition/voice approval, new app build, R2 write, or store action.

## Complete the guarded French Text control and verify the exact listening pair — 2026-11-12

After the host restarted, available RAM recovered and the NAS share was
reconnected at the original mount. Reinitialized only the isolated paused
worker and waited for fresh telemetry. Reverified the current source, runtime
pins and 16 model files. Used the explicit retry of job `de99b0c91608`;
no duplicate job was added. The original failed attempt is retained.

The guarded Aiden / seed 42 control completed in 12.36 seconds with a
69.82 GiB measured available-memory minimum and no swap growth. The NAS WAV
fully decodes: 39.78 seconds, mono 24 kHz PCM16, four complete source chunks.
It is byte-for-byte the same as the prior French Text preview source. The
new sidecar differs, but all four chunk texts and frame ranges match; the
old independent ASR still binds the same PCM and exact chunk inputs.

Re-read both retained raw WAVs, sidecars and transcripts; recomputed the
word screen against the current Swift scripts without repeating ASR.
Text is 95.56% (4 edits / 90 words, zero chunks below 80%); Reflection is
95.35% (67 / 1441, one short heading below 80%). Its exact-source second
ASR matches that heading. Reflection matches the new Text's guarded
provider, argv, deployment pins, voice and seed. This completes the
same-configuration French chapter-one audition pair, not a narrator or
edition approval. The existing QA Text and Reflection still have 15
and 155 estimated word boundaries, respectively; device listening
remains separate. The four local compressed audio and cue hashes match
the existing QA plan. No phone update is needed to hear this Text.

[NAS readback](/Volumes/local/agents/changdao-multilingual-20261105/qa/fr-ch01-guarded-text-20261112-v1/readback.json).
Thirty-two focused existing tests pass. The isolated queue is back in
paused mode with no active or queued jobs. The 24 GiB memory guard,
English, manuscript decisions, R2 objects, store and price are unchanged.
There is still no independent whole-edition or regional narrator approval.

## Identify safe sources of RAM headroom — 2026-11-12

The isolated queue is still latched paused with the same failed French
diagnostic, no queued or active attempts, and 25–26 GiB system available
memory. Local disk remains above 67 GiB. A host memory readback identified
the largest single footprint (about 16 GiB in `top`) as Docker Desktop's
virtual machine by the open disk image. The local Docker context has 32
running containers. No VM, container or service was stopped, and no
iOS simulator is booted. Chrome has many open processes; saving work and
closing unneeded browser windows is the lower-impact first option. Neither
per-process nor summed resident numbers promise a reclaimable amount.

No new editorial or voice acceptance export appeared. Do not clear the
memory latch or retry the same request on the same marginal headroom. No
generation, build, upload or external change occurred in this check.

On the third resumed check, available RAM was 25.75 GiB and the exact
French request still had one failed attempt with no output. No reviewed
edition decision had appeared; the matching batch-17 preflight still
admits zero of 972 readings. The release remains held for safe memory
headroom and real manuscript/voice acceptance. Build 9 stays a private
25-reading synchronization check, not a production candidate.

## Disk recovered; French Text diagnostic stopped by memory guard — 2026-11-12

The NAS was mounted and the local queue volume had over 67 GiB free against
the existing 15 GiB reserve. Re-read the batch-17 core map and approved scope,
all four input assets, seven deployment pins and all 16 installed model
files. The French chapter 1 Text request is the pinned guarded Qwen/Aiden
control with seed 42; its four spoken lines and source hash match batch 17.

The paused, empty independent queue admitted only `de99b0c91608`. Its runtime
started with 26.68 GiB available. About 6.9 seconds into the attempt the live
24 GiB protection stopped it and latched the queue paused. The last periodic
sample above the guard was 24.15 GiB; it does not disprove the trip. No WAV
or segment metadata was produced, so no ASR was started. The failed
[attempt result](/Volumes/local/agents/changdao-multilingual-20261105/queue-runs/de99b0c91608/7f09744c26b24b55a67dd70e77cf9f30/render.result.json)
and guard record remain intact.

The retained successful same-provider French chapter 1 Reflection had about
50.68 GiB available at start and a 37.53 GiB measured minimum. That is one
historical host measurement, not a fixed footprint. Aim for about 40 GiB
available before another attempt; keep the actual 24 GiB guard unchanged.
Once headroom is materially better and the existing queue/provider/pins
check again, use the explicit retry flow on the same job rather than
importing the batch again. No new content or regional acceptance appeared,
and no English audio, QA assets, production R2, store or price changed.

## Release held at disk and acceptance gates — 2026-11-10

Read back the batch-17 core map, its editorial coverage, and the signed
private iPhone QA receipt. The map still binds 521 finalized Meaning changes
across the 81 tracked chapters, including all 14 batch-03 items, with all
five held spoken proposals untouched. Build 9 is a separate Debug app with
25 private readings, not a TestFlight or perceptual acceptance receipt.

The NAS is mounted, but the local volume has only 6.1 GiB available against
the 15 GiB disk reserve. The unchanged queue is paused with 235 completed
and three failed historical jobs, no queued or running work. No new review
response appeared in the checked handoff locations or Downloads; the known
acceptance files contain no edition decisions. The recorded production
preflight has 972 blocked readings and zero render or reuse candidates.

Resume the prepared single French guarded Text diagnostic only after safe
local headroom returns. An explicitly accepted region can then take the
production pilot; rough ASR and iPhone sync feedback remain separate from
editorial and regional voice acceptance. No new job, build, R2 upload,
store submission or price change was made during this readback.

## Verify older retained English download records — 2026-11-10

Read the authenticated free zone's Cloudflare HTTP requests view with the
exact shipping English voice host and path prefix. The October 12–25
window showed 50 visible matching rows on November 10; this establishes
a lower bound of 15 days, superseding the earlier 20-hour observation.
Source IP and Country columns were visible. No individual records,
values or timestamps were exported. The readback does not identify
whether the Country field is separately stored or used by the operator.

The US App Store still shows `Data Not Collected`, and the live privacy
page still has the earlier blanket statement. Cloudflare documents both
sampled HTTP requests and paid Log Explorer in the Logs interface. The
zone showed no enabled paid-dataset controls and the official management
link returned 404. Neither the vendor's defaults nor the observed lower
bound prove the account's exact deletion period, exports or data linkage.

Updated the [local App Store form draft](../store/review-drafts/changdao-live-ios-app-privacy.md)
and staged an iOS-only website patch with retention and a route to request
deletion. The patch passed `git apply --cached --check` against the
website index; the site's working changes were not touched. Verify the
actual provider/deletion policy and final label choices before publishing.
The future multilingual origin remains a separate readback. No Cloudflare
configuration, site deployment, listing, queue or app build was changed.

## Recover two exact German chapter-one pairs without synthesis — 2026-11-10

The regional handoff excluded two obsolete German scripts. The completed
queue also retained current, guarded-Qwen Text and Reflection takes for
Serena and Ryan. The [archive supplement](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/guarded-chapter-one-archive-supplement-v1/index.html)
links the four original NAS WAVs and 35 listening checkpoints; it does not
copy the recordings or change the blinded packet. The associated report
binds each attempt, runtime inputs, current Swift script, exact audio and
timed ASR, and distinguishes the installed QA preview's other source WAVs.

The four whole-reading word scores are 97.47% (both Text takes), 97.01%
(Serena Reflection) and 96.48% (Ryan Reflection); each Reflection has
two chunks below the rough screen and fails precise coverage at 16 or
19 chunks, respectively. The blind Text ASR controls pass; its exact
chunk counts are 4/4 for Serena and 3/4 for Ryan. This is technical evidence
for reusing the auditions, not a narrator decision or a playable cue upgrade.

The stable queue contained two completed French chapter-one Text attempts,
but neither used the guarded Qwen setup. An unsubmitted, single-job diagnostic
uses the same guarded profile, Aiden and seed 42 as the retained French
Reflection. The installed queue normalizer verified its real dependencies
and retained 24 GiB memory reserve without opening a writable database.
The supplement read back all four media links and 35 time links; 16 related
Python tests passed. Local space remains about 5 GiB against the 15 GiB disk
guard. No job was queued or run and no manuscript, cue, QA installation,
R2 object, App Store state or price changed.

## Trace the two local Qwen configurations to actual auditions — 2026-11-10

The French chapter 1 Reflection in the regional handoff used the guarded
45-word target runner after a truncated ordinary run. The Text used ordinary
Qwen. The production adapter previously rejected the guarded entry point.
It now accepts that exact variant, requiring its pinned sibling base
renderer, the declared model closure, and at least 24 GiB memory reserve.
It checks the guarded chunk limits before starting the renderer. A receipt
from ordinary Qwen cannot satisfy a guarded runtime with the same voice.

Four new executor regressions first failed, then passed, together with three
provenance tests. 65 targeted tests passed in Python 3.14.7 and the TTS
runtime's Python 3.12.13 (62 plus three). The live-file, offline
[candidate report](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/qwen-runtime-candidates-v1/report.json)
checks the SHA-256 of all 16 current Qwen model files and both chunkers on
all 972 current scripts. It validates eight different runtime identities:
four voice IDs for each configuration, all at 24 GiB. It reads the exact
offline WAV copies, original queue WAVs and archived requests for 47 clips.
Matching command, seed and renderer/configuration/deployment hashes identify
24 short and 22 long ordinary takes and one long guarded take. These
historical matches are not proof of historical package/weight bytes,
perceptual sync or native accent.

French chapter 1 has no one-configuration Text/Reflection pair in that
packet. No narrator was chosen and no mixed pair becomes acceptance. The
two candidate manifests are stored on NAS outside the registered providers.
The queue is still paused (235 completed, three failed, none queued or
running); local free space is about 5.2 GiB, below the 15 GiB guard. No new
synthesis, device install, R2 upload, App Store or price change occurred.

## Bound the first production render to one region and chapter — 2026-11-10

The production planner now accepts `--pilot-locale` to emit at most chapter 1
Text and Reflection for one explicitly accepted locale. It leaves the
full 972-reading preflight and the later full plan intact. Matching raw
receipts are not queued again, a blocked region cannot fall back to another,
and the planner fails if the acceptance file changes while it reads the
book. No renderer, provider registration or queue admission is part of planning.

The five new tests first failed, then 55 executor, preflight and capacity
tests passed in Python 3.14.7, the TTS runtime's Python 3.12.13 and the
system Python 3.9.6.
The [real batch-17 dry run](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/production-pilot-de-readback-v1.json)
returned two blocked pilot readings, zero jobs and zero provider manifests.
It still reports all 972 blocked in the full preflight. It uses an explicitly
empty diagnostic acceptance input, not approval evidence. The
[operator handoff](changdao-multilingual-review-handoff.md#first-production-render-after-acceptance)
now points to the scoped command, and the editorial index points to batch 17
instead of the superseded batch 12.

The Chang Dao queue is paused with 235 completed and three failed historical
jobs, and no queued or running jobs. Local free space moved from about
3.2 to 4.2 GiB, still below the 15 GiB disk guard; NAS is mounted. The next real pilot
requires current edition and narrator acceptance plus safe disk headroom.
No existing manuscript, WAV, cue, QA install, queue state, R2, App Store or
pricing was changed.

## Private iPhone QA updated to batch 17 — 2026-11-10

**Chang Dao QA 1.0.0 (9)** replaced the independent Build 8 on the
iPhone 12 Pro. The device still reports **1.0.1 (6)** for the store app.
The [install receipt](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/private-ios-book-review-build-9.json)
records the signed arm64 bundle and the device readback. The bundle
contains all 486 staged chapters, the exact prior QA catalogs for 25
matching readings and the same English chapter file. No recorded
audio payload or production narration catalog was bundled. The
ordinary Tuist graph was restored after the build.
The next pass corrected a two-character transcription omission in the
NAS receipt's core-map digest. The actual signed bundle, staging marker,
and core map already matched; no rebuild or installation was needed.

Use the [iPhone checklist](changdao-iphone-narration-qa.md) to inspect
the German chapter 66 Meaning and listen for sync in chapter 1
Reflection. This verifies packaging and installation; no new
perceptual, regional narrator or production approval was recorded.
No synthesis, R2 upload or App Store action was performed for Build 9.

## Close the delegated Meaning pass across all chapter IDs — 2026-11-10

[Batch 17](changdao-editorial-batch-17.md) finalizes 66 Meaning paragraphs
in 36 manuscripts for chapters 5, 16, 35, 59, 66 and 68. It restores the
bellows that do not collapse, the return to the root, the great image,
the argument from economy to preserving a country, the kings of the
valleys and the separate clauses on winning and leading. Chapters 11
and 33 were checked and left as they were.

The [coverage receipt](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261110-editorial-batch-17-confirmed-v1/meaning-review-coverage.json) checks 13
confirmation files across 17 numbered batches against their successive
map hashes. It counts 521 actual Meaning adoptions, including all 14
user-confirmed batch-03 items, across 73 chapter IDs. The remaining
eight are pinned to separate reviews or retained findings; chapter 8
is reviewed with its spoken proposals held. The five batch-02 spoken
IDs are unchanged and excluded. This closes the internal Meaning
pass, not independent semantic, native-prose or narrator acceptance.

Current map: `qa/validation/20261110-editorial-batch-17-confirmed-v1/core-file-map.json`
(SHA-256 `853bc1879579b05ffcbfe2ac5724ea3f9451070bdc1f28ccbb430fbefbe8d900`).
Stage and application verify 72 exact Swift readings; all 972 spoken
text/script hashes and six layouts match batch 16. The 47 editorial
regression tests pass. Six updated offline bundles remain private,
with 24 short and 23 long listening specimens. The installed private
QA remains the older build with the same 25 matching audio previews.

Production preflight still has zero executable or approved reusable
readings. The full release still requires whole-edition and regional
narrator decisions, production audio and cues, then signed device
and distribution checks. No new synthesis, upload, phone install,
external contact, price change or App Store submission.

## Delegated batch 16 keeps the original questions and images — 2026-11-10

[Batch 16](changdao-editorial-batch-16.md) finalizes 66 Meaning paragraphs
in 54 manuscripts for chapters 26, 37, 40, 43, 44, 45, 47, 58 and 70
(455 cumulative). It keeps the ruler's ten thousand chariots, restores
the first-person statement about nameless simplicity, keeps the three
questions in chapter 44 as questions, and restores the door and window,
the shifting relations of fortune, and jade beneath rough cloth.
The project's interpretation choices and narrated text are unchanged.

Current map: `qa/validation/20261110-editorial-batch-16-confirmed-v1/core-file-map.json`
(SHA-256 `af9613c608fc55e6e20e5b7bf18d7b97bda32ca24f149093e1b4995ab9313f54`).
Both stage and application verify 108 exact Swift readings. All 47
editorial regression tests pass. No narrated source, layout, audio or
timeline change. The six NAS review bundles are not external transfers.

The 16 proposal files cover 68 distinct chapter IDs; this is a count of
chapters with proposals, not a whole-edition acceptance decision. For
coverage closeout, use the separate chapter 2/17 and 4/7/22 readbacks and
finish the checks for chapters 5, 11, 16, 33, 35, 59, 66 and 68. Do not
auto-approve disputed wording or reopen the five batch-02 spoken holds.
Fresh production preflight still allows zero executable readings. No new
inference, production R2 upload, phone install, store or pricing change.

## Delegated batch 15 clarifies chapter 61 and restores source images — 2026-11-10

[Batch 15](changdao-editorial-batch-15.md) finalizes 66 Meaning paragraphs
in 42 manuscripts for chapters 6, 13, 14, 21, 29, 32 and 61 (389
cumulative). Chapter 61 keeps the selected distinction: the larger
state gains the smaller's approach; the smaller gains a welcome.
It no longer explains how the edition reads `qu` in Meaning. Chapter 13
retains the unease of both receiving and losing favor. Chapter 29
keeps the sacred vessel. Chapters 4, 7 and 22 are unchanged after
comparison.

Current map: `qa/validation/20261110-editorial-batch-15-confirmed-v1/core-file-map.json`
(SHA-256 `84af6e352b4cb1c7bcadd16539e51d89843dfa1c73a1423409b64be880be7f30`).
Both stage and application verify 84 exact Swift readings. Compared
all 972 text and script hashes and six speech layouts with batch 14;
all match. The 47 editorial regressions pass. The keyword screen now
has six rather than twelve flags: the six chapter-61 notes are gone;
the existing interpretive qualifiers in chapters 33 and 38 remain.
This screen does not approve the book's semantics or spoken quality.

The six NAS review bundles still have the same 24 short and 23 long
specimens; the 25 private phone previews stay compatible. The current
production preflight reports 972 blocked, zero executable and zero
approved reuse. No inference, production upload, iPhone install,
external sharing, store or pricing mutation.

## Delegated batch 14 restores details in eight chapters — 2026-11-10

[Batch 14](changdao-editorial-batch-14.md) compares chapters 3, 10, 15,
20, 28, 64, 69 and 73 with the fixed source and six regional versions.
Applied 66 exact Meaning paragraphs in 48 manuscripts (323 cumulative).
The revisions preserve the hidden virtue label, the wary neighbors,
the speaker's self-doubt, the nine-level terrace and thousand-li journey,
and the host/guest and cun/chi contrast. They do not select new readings
for “the gate of heaven”, chapter 20's opening or the war images.

Current map: `qa/validation/20261110-editorial-batch-14-confirmed-v1/core-file-map.json`
(SHA-256 `5640970630ca22a59c8cdbc82d318007a1d7d5b4eeb8683d9834d4554ace8a36`).
The stage and application each verified 96 Swift exports. All 972
spoken hashes and six speech layouts are identical to batch 13.
Reissued 24 short and 23 long listening specimens without audio changes;
the 25 private app previews remain compatible. All 47 editorial
regression tests pass. The keyword screen of 1,446 Meaning paragraphs
returned 12 flags across chapters 33, 38 and 61. These are not automatic
changes: the chapter-61 editorial asides and the wording of the fixed
source should be checked together before the next decisions.

The full preflight still has zero eligible renders and approved reuse.
No new inference, production R2 objects, iPhone build or installation,
store submission, price change, or external reviewer contact.

## Delegated batch 13 restores source images and explicit claims — 2026-11-10

[Batch 13](changdao-editorial-batch-13.md) compares the fixed Chinese source
with the six regional editions of chapters 27, 46, 53, 67, 77 and 78.
Applied 48 exact Meaning paragraphs in 36 manuscripts (257 cumulative).
The edits restore the unlatchable door and rope-free knot, field manure
and wartime foals, court finery beside empty grain stores, compassion in
battle and defense, the actual movements of a drawn bow, and bearing a
country's shame or calamity. The source, English, narrated text and five
held batch-02 speech proposals remain unchanged.

Current map: `qa/validation/20261110-editorial-batch-13-confirmed-v1/core-file-map.json`
(SHA-256 `8f38b5b122bf191b79de1cb797776c5f8a0d68124ba8f20ef9b01c2d577d2f97`).
Both stage and application verify 72 unchanged Swift exports. All six
speech-layout identities, the 25 private previews, and the 24 short
auditions / 23 long pilots remain compatible. The latest six offline
review bundles are local on NAS only. The 47 editorial regression tests
pass. A fresh 486-manuscript / 972-reading production preflight still
finds zero eligible renders and approved reuse. No iPhone installation,
synthesis, production upload, store action or price change.

## Measure a full local narration pass before scheduling — 2026-11-10

The [capacity report](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261109-editorial-batch-12-confirmed-v1/production-capacity-v1.json)
binds the batch-12 map and counts 373,236 normalized spoken word tokens in
972 readings. It checks the actual queue output hashes, WAV frames and
submitted text of 36 Qwen whole-reading pilots (23 exact current scripts;
13 older scripts used only to estimate speed), and six blind ASR batches
covering 37 readings. It times two real book/model read checks without
running inference: 9.43 + 1.38 seconds, then 4.27 + 1.24 seconds. Both
read checks verify all 16 Qwen model files and the whole current inventory.
The cache was not controlled; these are observations, not a guarantee.

Using the observed regional Text/Reflection rates: about 45–48 audio
hours, 8.7–9.7 hours for local Qwen synthesis, 0.9–1.0 hour for the first
batched ASR pass, and about 4.4 hours of inventory/model verification at
the measured two-pass rate. Budget roughly 14–15 machine hours on this
Mac for that first pass, excluding waiting, additional ASR, cue work,
retries, listening, uploads and release. Estimate about 8.1 GB of raw
WAV on NAS and 1.0 GB of AAC at the 48 kb/s target before cues, overhead
and retries. None of these times or storage estimates select a narrator.

Reproduce with `scripts/narration/production_capacity.py` against the same
core map, the stable read-only Chang Dao queue database and the retained
Qwen model closure. The initial report SHA-256 is
`8ca155384cfff27a907c5238af7b638e8af6f3d5fea26d01889f7da04179e24d`.
The production tests passed in Python 3.14 and the actual TTS Python 3.12;
the final nine capacity tests also passed in both. The active-queue test
exposed a runtime difference: Python 3.12 needs an explicit `uri=True`
to open the same read-only SQLite URI. No queue-state migration is needed.

The Qwen and MOSS payload validators accept the current text of all 972
readings offline. Of the 486 Reflection readings, 459 use more renderer
chunks than app paragraphs. Both engines preserve the complete canonical
text, and the existing receipt check compares joined text, so a split by
itself is not an error. Exact cue timing remains a separate acceptance step.

The local queue remains paused on its 15 GiB disk guard, with no queued
or active job. The formal preflight still allows zero readings: there
is no complete edition/narrator acceptance record. After disk headroom
and real acceptance for a region, start with one Text and one long
Reflection for its approved runtime. Check raw receipts, blind ASR and
on-device cues before running the remaining batch. This pass changed no
guards, content, recordings, iPhone install, object storage or store listing.

## Install the full current book in private iPhone QA — 2026-11-09

Build 7 had a sparse manuscript as well as a sparse narration catalog.
The new staging path reuses the verified private transport receipt,
checks each of its 25 cues against the exact current Swift segments,
then stages all 486 batch-12 manuscripts. Each packaged private audio
catalog is byte-identical to build 7. The signed app has no narration
files or production narration catalog. Its bundled English is unchanged.

Debug, the separate bundle ID and an explicit resource marker are all
required for full-text review. The six new editions open without spending
a preview or granting a StoreKit entitlement; only cataloged readings
show a Listen action. The live/test purchase boundary is unchanged. The
production IPA guard also rejects the private marker. 26 ReaderFeature
checks and 49 packaging/store tests passed. Two iOS simulator UI tests
passed: chapter 51 showed the new inline Meaning with neither trial
gate nor Listen; German chapter 1 Reflection still downloaded from
the existing private origin and played with advancing/seekable highlights.
These are not a perceptual judgment or purchase-channel acceptance.

The actual iPhone now reports Chang Dao QA 1.0.0 (8) and the unchanged
store app 1.0.1 (6). [Readback receipt](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261109-editorial-batch-12-confirmed-v1/private-ios-book-review-build-8.json).
The normal project was regenerated after testing. No audio rerender,
object-store write, full-edition approval, TestFlight upload, price or
App Review submission. See the [phone checklist](changdao-iphone-narration-qa.md).

## Delegated batch 12 restores seven concrete readings — 2026-11-09

[Batch 12](changdao-editorial-batch-12.md) compares Text and Meaning
in all six regions for chapters 23, 30, 31, 34, 51, 54 and 74 and
checks the relevant Reflection quotes and selected explanation passages.
Applied 42 exact Meaning paragraphs (209 cumulative). Among the
restorations are the time limits in the wind and rain analogy, years
of famine after war, victory treated as mourning, the return of things
without domination, the name of hidden virtue, and the carpenter's
warning. Kept the project chapter-31 source boundary, the conditional
argument in chapter 74, and the five held spoken proposals. Public
source lookup cost $0; no draft or audio was sent.

Current map: `qa/validation/20261109-editorial-batch-12-confirmed-v1/core-file-map.json`
(SHA-256 `81a1416518677c4e05e007d404248722d48444d48afdebe7c0f8974a97b96b47`).
Stage and application both verified 84 exact Swift reading exports;
all six speech layouts and the current iPhone previews are unchanged.
Production preflight rechecked 486 manuscripts/972 readings: 0
eligible renders, 0 approved reuse and 972 blocked. The local queue
is still paused below its 15 GiB disk reserve. No synthesis, R2, phone,
English or store mutation.

## Resume six-region review without discarding unchanged findings — 2026-11-09

Reissued the 24 blind short takes and 23 long pilots against the current
batch-11 map. Kept their A–D order, exact WAVs, pilot scripts and audit
identities; 14 previously excluded pilots are still excluded. The
[six offline review bundles](/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261109-editorial-batch-11-confirmed-v1/offline-review-bundles/index.html)
contain the current manuscript and listening forms, not the private
blind key. They remain on NAS and were not shared.

The previous return verifier rejected a whole older review after any
edition hash changed. With an explicit prior map, the editorial check
now restores only exact unchanged chapter findings; edited chapters
reopen. The voice check also requires both source keys, exact copies of
the reviewed WAVs, unchanged book-wide speech and the same pilot and
blind context. Neither path writes an approval or alters the original
response. Both red-to-green regressions pass; the narration suite ran
323 tests (321 passed, two optional tests skipped). Against the real
chapter-17 and batch-11 maps, in-memory fixtures retained 332 exact
manuscript identities, reopened 154, and revalidated all 47 listening
clips and 12 form scripts. No fixture was saved as a review or release
decision.

CoreDevice reads back the separate iPhone QA 1.0.0 (7) and live 1.0.1
(6) installs. The production plan still has no accepted edition and no
eligible job. The isolated queue is paused with no queued/running jobs;
its active disk-reserve latch reports less than the 15 GiB floor (about
12 GiB free on the Mac). No guard changes, inference, iPhone install,
new uploads, pricing changes or App Store submission.

## Delegated batch 11 and retained-audio readback — 2026-11-09

[Batch 11](changdao-editorial-batch-11.md) compares the localized Text and
Meaning of chapters 17–19 and 65 with the pinned Chinese edition and
spot-checks the corresponding Reflection. It keeps the explicit chapter
19/20 shared line, the chapter-65 interpretation boundary and all five
held spoken proposals. Applied 18 exact Meaning paragraphs across
chapters 18, 19 and 65 in six editions, bringing the total to 167. Both
stage and application re-exported all 36 affected app readings; exact
lines, segments and spoken hashes are unchanged.

Current map: `qa/validation/20261109-editorial-batch-11-confirmed-v1/core-file-map.json`
(SHA-256 `bc2333e83c356602ffa23b90f370d8e6bcb3e0ab0eb4b5a5da53e7b4c8dffbf3`).
Rebuilt the six whole-book sheets. The same directory contains the fresh
reuse report: 52 distinct attempts, 25 current matches (9 exact-cue
candidates and 16 with cues to review), 11 stale-only readings and 936 not
in the inspected inventory. The four audit entries whose script-file pins
changed relative to the earlier report still match the same spoken hashes;
no audio or cue pin changed. The current 25 iPhone previews are unaffected.

Production preflight still reports zero renderable or approved reuse and
972 blocked on complete edition and narrator evidence. This pass did not
generate audio, submit queue work, change R2, ship a build or change English.

## Apply the confirmed batch 03 and delegated Meaning decisions through batch 10 — 2026-11-09

Applied the 14 user-confirmed batch-03 choices and, after explicit
delegation for reviewed non-spoken edits, independently reviewed and
applied the 129 Meaning choices in batches 04–10. The latter decisions
are recorded as `delegated-editor`, not as user approval of each line.
Review refinements are versioned in `docs/changdao-editorial-batches-*-review-overrides.json`.
Kept the existing chapter-39 praise and chapter-76 collapse/break readings
where the public Wang Bi transcription differs, without touching the
Chinese source or Text/Reflection. Kept health and interpretation
boundaries in chapters 52 and 55. Public source lookup cost $0.

These 143 decisions touch 130 locale/chapter manuscripts. Re-exported
260 corresponding readings during application and compared lines, exact
segments and spoken hashes; all matched. The full-book speech layout
hashes for all six editions are unchanged at each overlay. The latest
NAS `qa/validation/20261109-editorial-batches-08-10-confirmed-v1/core-file-map.json`
contains all 149 cumulative Meaning revisions from batches 01–10.
The five spoken proposals held in batch 02, all 25 private QA recordings,
English, the queue and production services were not changed.

Rebuilt the six private whole-book review sheets from this exact map:
`qa/validation/20261109-editorial-batches-08-10-confirmed-v1/whole-book-review`.
The fresh production preflight in the same directory checked 486 manuscripts
and 972 scripts, but still has zero eligible renders or approved reuse:
none of the six editions has complete edition-level and narrator evidence.
This is progress on editorial scope, not acceptance of the whole book,
audio production, upload or App Store release.

## Apply the five confirmed batch-02 Meaning edits and recheck batch 03 — 2026-11-09

The user adopted V1R, V2R, V3R, V4R and V7 and held all five spoken
revisions. Applied only the five chapter-38 Meaning paragraphs to the
versioned cumulative NAS overlay
`qa/validation/20261109-editorial-batch-02-meaning-confirmed-v1/core-file-map.json`.
Batch 1 F1 is retained. Re-exported all ten affected readings; exact
lines, segment arrays and spoken hashes are unchanged. All six full-book
speech layout fingerprints also match the previous overlay. Revalidated
486 manuscripts and 972 reading exports. No edition or release approval.

Reviewed chapter 25 and 48 in all six editions, checking the app's source
against the Wang Bi text. The new review-only packet contains 14 Meaning
proposals: two chapter-25 prose fixes, six restorations of chapter 48's
daily accumulation and repeated subtraction, and six direct explanations
of governing without unnecessary interference. The chapter-25 human/king
variant stays in the existing Text/Reflection layers. A public source
lookup cost $0 and did not include project text or audio.

Verified eight candidate manuscripts and 16 exact Swift reading exports
against the confirmed overlay; all 25 existing previews still match if
batch 03 is accepted. NAS evidence: `qa/editorial-batch-03-recheck-20261109-v2`.
No batch-03 acceptance, audio generation, phone, Cloudflare or store change.

## Recheck chapters 8 and 38 after the confirmed F1 overlay — 2026-11-09

Read the 12 current manuscripts against the pinned Chinese chapters and
the public Wang Bi text. Refined the French promise and humanity lines
and the Brazilian Portuguese heading. For chapter 38, the revised Meaning
drafts restore presumed foreknowledge and the surface/substance contrast
in five editions; four of those also restore the beginning of folly.
The German Meaning is retained, as is the confirmed lower-virtue variant
policy in all six editions. Only the new review packet contains the
suggestions. Historical batch-02 evidence and the accepted F1 overlay
remain intact. Public source lookup cost $0; no project text or audio was sent.

Verified 10 proposals against the exact texts and 16 native Swift exports
from eight candidate manuscripts. The five Meaning proposals have no
spoken impact, independently checked with ten more Swift exports for
the Meaning-only subset, without creating a user response. The other
five would change nine readings, five of which
are in the current private QA package. The offline v2 decision page only
imports old choices for identical W1 and W3. Evidence on NAS at
`qa/editorial-batch-02-recheck-20261109-v2`. No edition approval, audio
rerender, phone installation, Cloudflare or store change.

## Apply confirmed chapter 1 editorial decision and log-use purpose — 2026-11-09

The user confirmed F1 and retained the rest of editorial batch 1. The
new authoritative working overlay is NAS
`qa/validation/20261109-editorial-batch-01-confirmed-v1/core-file-map.json`.
It changes only the fourth French Meaning paragraph (plus the review and
two regenerated Swift export files). Exact text, segment arrays and
spoken hashes are unchanged for Text and Reflection. Revalidated the
complete 486-manuscript/972-reading inventory. The earlier decision packet
remains valid for gathering batches 2–10; combine its returns with the
recorded F1 decision before creating the next cumulative overlay.

The operator confirmed English model download logs are used only for
delivery, security and troubleshooting, not analytics, advertising or
user identification. Updated the local privacy form and website patch;
`git apply --cached --check` against the website index passed without
changing it. Provider processing, linkage and retention are not established
by this decision. No App Store, Cloudflare, device or synthesis change.

## Release readiness recheck: awaiting editorial and listening input — 2026-11-09

Recomputed the current source inventory from the exact core map referenced
by the ten editorial batches. Verified 486 manuscripts and 972 Swift
reading exports; no edition has an unresolved source-variant choice, but
none has a production acceptance record. The plan returned zero eligible
renders, zero approved reuse and 972 blocked readings. No selection or
listening response was found in the known handoff directories or Downloads.
Evidence: NAS `qa/production-preflight-v1/readiness-release-blocker-20261109-v1.json`.

Both real local device archives lack a verified signature and contain no
production recorded catalogs. The phone reports private listening QA
`1.0.0 (7)` alongside the unchanged App Store `1.0.1 (6)`. The 163 passing
simulator checks and 25 private previews do not supply editorial or human
sync decisions. Do not enqueue the production book or submit an incomplete
candidate. First accept or revise a returned editorial batch and record
any phone sync observations against its exact QA take; complete the remaining
scope before production R2 publication and the signed TestFlight candidate.
No queue, R2, store, device, or price mutation.

## Recover concurrent lookups of a corrupt narration cache file — 2026-11-09

Reproduced an iOS cache race with 48 concurrent lookups of a real
installed, same-size corrupted asset: one lookup evicted the file,
then another returned Cocoa error 4 instead of a cache miss. The
recorded narration cache now treats only file-not-found errors during
readiness checks as an absent asset. Existing digest checks remain
mandatory; other I/O failures still propagate. The regression confirms
that all lookups return not-ready and that a subsequently verified
replacement becomes playable again at the cache boundary.

Results: `.local/cache-race-red.xcresult` reproduced the failure;
`.local/cache-race-green.xcresult` recorded 154 passed, no failures,
and nine optional HTTP/media cases skipped. The fix affects prerecorded
cache lookups only. No handset build, production data, English asset,
R2 or App Store change. No new editorial or listening response was found
in the checked task handoff and Downloads locations.

Follow-up on the same source: built a fresh iOS 27.1 simulator test runner
and enabled all nine optional cases. All 163 tests passed with no skips.
The native URLSession loopback fixture saw 26 requests across eight cases,
including disconnect/resume, ETag changes, corrupt responses, identity
ranges, retry and terminal failure. The archived NAS AAC sample decoded
with matching script and cues. The handset still reports private QA
`1.0.0 (7)` and App Store `1.0.1 (6)`; neither was changed. This run did
not exercise physical radio handoff or the production origin. Evidence:
`.local/ios-simulator-qa-20261107-v1/native-http-cache-recovery-20261109-v1-media.xcresult`
and NAS `qa/ios-simulator-20261107-v1/native-http-cache-recovery-20261109-v1-media`.

## Require first-party privacy manifests in the exported IPA — 2026-11-09

The release verifier now reads the app and the Audio, ModelDelivery and
ReaderFeature framework manifests from the actual artifact. It rejects
missing or misplaced manifests, invalid plists, duplicate categories and
incorrect required-reason entries. The previous validator accepted all
seven negative fixture cases. All four declarations also passed direct
readback from the existing unsigned iOS device diagnostic archive. This
only checks the known first-party required-reason declarations; it does not
settle provider logging, collection disclosures or store privacy answers.

The same run exposed a local distribution failure: Fastlane invokes
`python3`, which on this Mac is Python 3.9.6, and the IPA identity check
used a newer `zip` argument. It now compares the same explicit bundle,
version and build fields without that dependency. The real unsigned archive
read back `com.rockhammerlabs.daodejing` / `1.1.0` / `7` via system Python;
this diagnostic version does not reserve any App Store build number.
All 49 store-tool tests passed on both Python 3.9 and 3.14; eight stubbed
Fastlane cases passed. No signed release candidate, upload, R2 change or
handset installation was performed.

## Keep daily reminders in the latest language and honor Off — 2026-11-09

Previously each settings update started an independent authorization
callback and removed/added the same notification ID without waiting for
the add to finish. An older callback could overwrite the current locale
and hour or restore a reminder after the user switched it off. The
reminder scheduler now discards obsolete authorization responses and
serializes system mutations, waiting for an in-flight add before applying
the latest preference. The existing reminder ID and opt-in behavior stay
unchanged.

Three deterministic iOS simulator regressions exercise late language/hour
changes, Off during authorization, and Off during the system add. All
three failed when the ordering guards were removed and all 24 ReaderFeature
tests passed with the guards restored. Evidence:
`.local/reminder-ordering-regression.xcresult` and
`.local/reminder-ordering-final.xcresult`. The notification center boundary
was simulated; actual notification delivery remains a device check. No
phone build, audio asset, R2, or App Store change.

## Install the latest private listening QA build on iPhone — 2026-11-09

Built and signed the arm64 Debug listening QA app `1.0.0 (7)` with the
exact-character highlight fix. Verified the bundle ID and strict code
signature and byte-compared all six packaged QA catalogs against the
existing private stage. No cue or audio assets were replaced or uploaded.
The signed executable SHA-256 is
`5174ccff0b0a3e327b74f9ace89521486a48e332840542bea12a6656f9af86e3`.
Installed in place on the iPhone 12 Pro and read back `1.0.0 (7)` for
`com.rockhammerlabs.daodejing.listeningqa`; the App Store bundle
`com.rockhammerlabs.daodejing` remained `1.0.1 (6)`. Restored the normal
Tuist workspace. No TestFlight or store submission. The existing 25
private R2 takes are available for manual sound-to-text timing review;
installation does not constitute perceptual acceptance.

## Reject stale sentence grouping before the production R2 upload — 2026-11-09

The reader already rejects cues whose exact segment array differs from
the Swift export. The upload planner previously checked the spoken text
hash and approved package-audit hash but could admit a trusted package
from older segmentation with identical words. Source inventory now
derives a locale-level digest of all 162 ordered Swift segment arrays.
The R2 planner independently reconstructs it from the verified cue
packages and checks the approved digest before producing an upload plan.
Staging checks the same digest against the current source, and receipt
verification rejects a substituted plan. No public catalog fields or
runtime changes are required.

A same-text/merged-segment fixture reproduced the old acceptance. 47 store
tests and 46 narration/R2 tests passed (one optional SDK test skipped).
Recomputed all six digests from the real NAS inventory and independently
read all 972 script arrays back. The prior readback of all 25 private
preview timelines matched their 1,197 exact segments. This is validation,
not source approval, timeline acceptance, a production upload or a new
build. The phone and English assets remain unchanged.

## Preserve the exact cue character count in the reader — 2026-11-09

Scanned 7,128 Text, Reflection heading and body lines in all 486 current
regional manuscripts with the app's Swift segmenter: no first-occurrence
match differed from a sequential match. Separately reverified all 25
private cue files against their pinned Swift exports; all 1,197 segment
strings matched exactly. Of those segment lengths, 635 have at least one
possible integer boundary where the old fraction round-trip undercounts.
The regression uses the real 44-character German sentence `Laozi möchte
vom Grund aller Dinge sprechen.`: the cue reports 15 characters, but the
old reader shows 14. The reader now uses the exact integer from a matching
recorded snapshot and retains the prior fallback for live TTS. Pause and
stop are covered. No new timeline or English narration contract change.

The new assertion failed on the old calculation; 153 Audio tests then
passed (nine optional transport/media cases skipped) and all 21
ReaderFeature tests passed. Results: `.local/recorded-highlight-count-red.xcresult`,
`.local/recorded-highlight-count-green.xcresult`, and
`.local/recorded-highlight-reader-green.xcresult`. No handset build,
audio object, content approval, upload, or store state changed.

## Verify visible highlight through pause, seek, resume and stop — 2026-11-09

Extended the actual private R2 German chapter 1 Reflection UI test.
On a clean iOS 27.1 simulator it downloaded and played the current
private take, checked the real reading viewport for rendered spoken-gold
glyphs after forward and backward seeking, checked that neither the
clock nor those pixels advanced while paused, verified resumed elapsed
time advanced from the rewound position, and checked the gold cleared
on Stop. The first test's fixed screenshot crop missed a gold line at
the very top of the scrolled paragraph; the recording confirmed a
measurement error, and the passing test uses the scroll view bounds.
Evidence: `.local/private-qa-visible-highlights-viewport.xcresult`
(1 pass, no skips). The QA simulator was shut down and the normal Tuist
graph restored. This verifies rendering/state, not whether the audio
and a given glyph line up perceptually. No production code, iPhone
build, asset, R2 object, or App Store change.

## Compare the Portuguese heading with the same word in the same take — 2026-11-09

Verified the installed pt-PT chapter 8 Reflection source WAV hash and
found a same-speaker, same-take control: the text says `desce` both in
the opening heading and after `Além disso` at about 1:01. The retained
timed ASR writes `desse` in the heading and `desce` in the body. Measured
the original 24 kHz PCM, not normalized previews: both occurrences have
a similarly high-frequency sibilant band (heading 1.18–1.30 s; body
60.83–60.90 s). The heading is longer and its preceding vowel spectrum
differs. This context-mismatched pair is not a validated phonetic minimal
pair. In particular, the positive ASR spelling for the body is not
proof that the body is a native-accent reference.

[Porto Editora's compound entry](https://www.infopedia.pt/dicionarios/lingua-portuguesa/sobe-e-desce)
supplies a European Portuguese pronunciation reference for `desce`.
Do not assign the IPA on its
[`desse` page](https://www.infopedia.pt/dicionarios/lingua-portuguesa/desse)
to every sense: that notation is attached to the contraction, separately
from the verb form. For the other flag,
[Ciberdúvidas](https://ciberduvidas.iscte-iul.pt/consultorio/perguntas/porquepor-que-e-a-virgula/32485)
supports the displayed `Porquê` in this type of question; the ASR spelling
alone does not establish missing content or the spoken accent.

The private heading cue already extends `desce` from 0.94 to 1.52 s,
beyond the raw recognizer's 1.22 s word end, and contains the measured
sibilant. Added both playback locations to the iPhone guide. The evidence
does not warrant a rerender or replacing the cue; full accent and visible
timing remain unapproved. No media was sent to a research service and
no WAV, Cloudflare object, phone build or store listing changed.

## Add same-take context to the three remaining Portuguese flags — 2026-11-09

Ran one local blind Qwen ASR job (`2a1315442fc4`) on three new PCM
windows. Each begins at the flagged heading and includes the next
source segment. No isolated clips or prior jobs were repeated; the 24 GiB
guard stayed in force and the worker returned to manual idle. Bound each
result to the same preview WAV, source frame interval and exact PCM hash.
`Duas maneiras de olhar` now matches in context. The chapter 8 Reflection
headings still differ: at 0:00 both recognizers write `desse` for `desce`;
at 0:26.04 the recognizers write `Porque` / `Por que` for `Porquê`.
The former is the first pronunciation check; the latter is not evidence
of a missing phrase. Neither establishes a confirmed misread or bad cue.
Evidence: `qa/private-preview-asr-context-20261109-v1/verified-review.json`.
Six focused tests passed; no TTS rerender, WAV replacement, upload, phone
change, or release acceptance.

## Blind second-engine follow-up for the eight short headings — 2026-11-09

Ran Qwen3-ASR locally with no script or hotword hint. All three isolated
queue jobs (`14412b4a15e4`, `0c9d264e01f7`, `75de55e71d67`) completed
under the existing 24 GiB reserve. The queue returned to manual idle;
no mode or threshold changed. Verified exact WAV hash, source frames
and PCM hash for all 13 clips: eight flags, three controls and two
additional same-take context windows. Each language's control cleared
the 80% lexical screen, but was not an exact transcript.

Two German headings and the French heading matched the source letters
under case/word-division normalization. Both Portuguese `No dia a dia`
instances were distorted in isolated recognition but decoded exactly
as headings with the following sentence included. That supports the
source wording and does not validate timing. The three remaining pt-PT
headings (`Duas maneiras de olhar`, `Um exemplo que desce`, `Porquê a água?`)
are unresolved rather than confirmed misreads. No TTS was rerun.
Evidence: `qa/private-preview-asr-second-20261109-v1/verified-review.json`.
Eight focused tests passed. The phone, R2, English and store are unchanged.

## Run the 80% local ASR screen on the exact private previews — 2026-11-09

Revalidated the pinned NAS WAV, ASR, metadata and Swift script for every
current handset preview. All 25 whole readings cleared the 80% lexical
screen using one retained independent transcript per reading (95.35% to
100%; German chapter 1 Reflection: 98.01%). Per-chunk word edit distance
flagged eight short headings across five readings, even when the whole
reading passed. These are review points, not eight misreads. In the
German chapter 1 heading at 1:58.74, the current recognizer differs only
in word division and case (`Nichtsein und Sein` / `Nicht sein und sein`).
An older second-engine report for a nearby take is not transferable: the
PCM for source chunk 12 differed, not just the whole-file hash.
Prioritize the two European Portuguese `No dia a dia` flags (chapter 1
Reflection 8:03.98; chapter 8 Reflection 4:23.26) for exact-take follow-up.

Evidence: `qa/private-preview-asr-word-screen-20261109-v1.json` on NAS;
seven focused tests passed. ASR measures transcript agreement, not
naturalness, faithful translation, exact timing, or final voice approval.
No rerender, upload, iPhone install, English or production change.

## Bind the entire editorial book to release evidence — 2026-11-09

The old gate accepted a changed regional title or vernacular passage if
the candidate's own file hashes were recomputed and speech was unchanged.
The inventory now derives an exact canonical editorial-book hash from the
81 pinned manuscripts per edition. The independent delivery approval
must identify that hash; both the resource stage and exported IPA check
it in addition to all speech hashes and audio/cue readbacks. A title,
vernacular or note change cannot be substituted after approval, but this
does not change which text is spoken or make a text edit require rerendering.

Both substitution regressions failed on the old code. 46 store tests
and 41 narration/R2 tests passed (one optional SDK case skipped). The
current NAS source readback produced six book hashes from 486 manuscripts
and 972 speech exports; the inventory still reports not ready for app.
No approval, manuscript, audio, Cloudflare, device, or App Store change.

## Match prerecorded byte ranges to production origin verification — 2026-11-09

On the iOS simulator's native background URLSession, the old downloader
sent `Accept-Encoding: gzip, deflate` for both AAC and cue JSON, while the
release readback checked `identity` ranges. The readback also omitted the
app's `Accept: application/octet-stream`. The prerecorded downloader and
the production verifier now send the same two representation preferences,
so the checked lengths, offsets and hashes refer to the same byte form.
The English model's request negotiation did not change.

The old native wire and readback-header assertions failed as expected.
The new iOS simulator run passed 161 tests with no skips; all 26 loopback
asset requests, including retry/resume traffic, sent `identity`. The R2
and fixture Python suites ran 23 tests with one optional SDK test skipped.
Evidence: `.local/ios-simulator-qa-20261107-v1/native-http-encoding-green-20261109-media.xcresult`.
This verifies the clients, not the future signed app's production origin.
No new upload, device install, content approval, or change to the live app.

## Preserve network consent across prerecorded download restoration — 2026-11-09

The old restore path accepted a background descriptor with cellular access
or no recorded policy against a saved Wi-Fi-only request. It also let a
stale HTTP 404 fail a new request if the callback arrived before restoration.
Both routes now check the same durable consent. Matching live transfers
are kept without a duplicate request; mismatched transfers are cancelled,
and the replacement starts after the verified prefix with the saved policy.
The driver marks cancellations before enumerating URLSession tasks so a
queued resume cannot bring a rejected task back.

The targeted tests reproduced the failures on the old code. The full iOS
simulator Audio suite then passed 160 tests with no skips, including seven
native loopback HTTP cases (23 requests) and the optional NAS AAC fixture.
Evidence: `.local/recorded-consent-restore-red-v2.xcresult` and
`.local/ios-simulator-qa-20261107-v1/native-http-restored-consent-20261109-v1-media.xcresult`.
The review handoff now includes the separate physical Wi-Fi/cellular
transition. No phone install, audio/timeline, English assets, R2, or App
Store change.

## Verify the shipping privacy label and stage the correction — 2026-11-09

Both the App Store Connect product-page preview and public US 1.0.1
listing show no data collection. The live policy similarly denies
personal-data collection. These blanket statements do not match the
verified retained English download logs. The local form draft records a
collection answer of Yes, but leaves data categories, actual uses,
linkage, tracking, and the retention period to evidence rather than
guesswork. Apple's current guidance allows a label-only correction
without resubmitting the app; the website patch remains separate.
No change to the public label, website, Cloudflare, or app binary.

## Hand off current cloud-backed readings for manual sync review — 2026-11-09

Rechecked all 25 current-script recordings across the six editions on
the private R2 QA route. All 50 audio and cue objects matched the pinned
size and SHA-256 (37,953,746 bytes); each also returned the expected
partial bytes. CoreDevice readback confirmed Chang Dao QA 1.0.0 (6) on
the physical iPhone next to the unchanged store app 1.0.1 (6). Start
with German chapter 1 Reflection in the [phone checklist](changdao-iphone-narration-qa.md).
The installed diagnostic app can be reviewed now without text sign-off.
This is not full-book coverage or approval: 11 readings had only stale
recordings and 936 had no retained candidate in the inventory. No new
uploads, synthesis, phone install, or production changes.

## Persist bookmarks and completion before leaving the reader — 2026-11-09

Reproduced the prior simulator observation with a real disk-backed
SwiftData test and autosave disabled: the old mutation path showed a
bookmark and completed chapter in memory but a fresh container read
neither. The current app now explicitly saves when it adds or removes
a bookmark or records chapter progress. The bookmarks-list removal
shares that path. No model schema change; progress still cannot move
backward. A save error logs a generic message without reading data and
leaves pending changes for a later save.

Three Library tests passed, including fresh-container readback of
bookmark add, both removal paths and completion with autosave disabled.
On a fresh task-owned iOS 27.1 simulator, the app exercised an actual
trial chapter, added a bookmark, marked the chapter read, immediately
terminated, then relaunched. It still showed one completed chapter and
the bookmark; opening it did not ask for another trial. Verified both
rows on disk after the test process ended. No seed writer was used in
this run. Evidence: `.local/changdao-library-durability-green.xcresult`
and `.local/changdao-library-durability-ui.xcresult`. No StoreKit
checkout, handset install, Cloudflare or App Store change.

## In-place upgrade reads saved legacy library state — 2026-11-09

Built the old 1.0.1 (6) simulator app from its released source and an
unsigned 1.1.0 (7) simulator diagnostic with six inert regional
editions. The old UI exercised one free read, a bookmark and a completed
chapter. Trial preferences persisted, but the short UI pass did not
produce durable SwiftData rows even after backgrounding. This is an
observation about the simulator rehearsal, not a verified production
loss. To test upgrade of already-saved data, used the released model
and library code with an explicit save on the disposable simulator,
then verified the bookmark and completed row directly before update.

Installed the diagnostic over the same bundle without uninstalling
the seeded old app. Read back the original saved rows and trial state
before starting the new app. The new UI displayed the reading count and
bookmark in English, opened the same bookmarked chapter after switching
to German without another free read, and still gated a different
chapter. Persisted trial chapter set remained `[1]`; the locale switched
to German; the bookmark and completed row remained on disk.

Both UI result bundles passed. The runner removes only the target app's
cross-build DYLD search paths: the first attempt loaded the new
ReaderFeature UUID into the old app and crashed before launch, an
automation artifact confirmed by the crash image list. Simulator
installs can relocate the data container while carrying its contents;
validate durable rows, not directory identity. Evidence:
`.local/changdao-upgrade-state-20261109-v4`. The old and new local StoreKit
configurations retain the same non-consumable product ID, but no
purchase, existing transaction, TestFlight install or physical device
was tested. Forty-four store-tool tests passed.

## Enforce remote-only narration in the exported app — 2026-11-09

The old source/IPA shell check covered the original MeloTTS names,
but the complete multilingual artifact gate accepted an embedded
M4A, cue file, packed download, model, or nested duplicate catalog.
Added a product-specific inventory check to the final archive/IPA
verifier used before the staged distribution lanes upload. It rejects
bundled audio, cue files, common model and archive formats, noncanonical
catalog locations and private QA manifests, including nested framework
resources and uppercase extensions. The existing launch video is the
only permitted video path and its bytes are checked against the
shipping archive. The catalog still contains remote asset references,
not audio bytes.

All eight injected payload cases failed the old expectation and are
now rejected. 43 Python and 8 Ruby tests passed. The signed 1.0.1
archive and the unsigned synthetic multilingual archive both passed
the new inventory-only check with the original intro video retained.
This is an artifact gate for known resource forms, not a measurement
of App Store download size or proof of live delivery. No app or
resource was rebuilt, installed, uploaded or changed on the phone.

## Keep the shipped English resources in the multilingual archive — 2026-11-09

The prior staging check trusted the editable English book and manifest.
The current worktree's draft contains a chapter 38 textual note that is
not in the signed Chang Dao 1.0.1 (6) archive. To honor “leave English
unchanged,” staged multilingual builds now load the checked-in mobile
checkpoint that matches the signed archive. The English chapter file
is explicitly staged; the default development and private listening
QA paths still use their existing source. The editable English draft
and the Chinese textual decision were not changed.

Both the pre-authentication stage and exported-artifact checks now
require the shipped English bytes and edition metadata, and the
artifact verifies the exact existing model delivery contract, not just
its name. Old stages without `content/chapters-en.json` must be recreated
from real evidence. Rechecked archive signature and identity locally.
42 Python and 8 Ruby tests passed; red cases had accepted the mutable
English baseline and a rehashed edited book. A fresh unsigned
device archive with synthetic regional resources verified seven
editions and matched the 1.0.1 English book and model bytes by direct
comparison, plus the English edition metadata. The default Tuist graph
was restored. Local evidence:
`.local/changdao-stage-fixture-9c7mf_93/SyntheticOnly.xcarchive`.

This was a packaging test, not a signed multilingual candidate,
translation/audio approval, live R2 check or store upload. The existing
App Store app and handset were not changed.

## Existing iOS privacy correction staged without deployment — 2026-11-09

Read both domain and account Observability → Logs dataset controls.
Neither exposed the current HTTP dataset's configured retention period;
the additional-datasets path presented a billing opt-in and was exited
without enabling anything. The prior approximately 20-hour observation
remains a lower bound, not a published retention period.

Prepared a [website patch](../store/review-drafts/changdao-live-ios-privacy.astro.patch)
against the tracked privacy page for the shipping iOS English download
behavior only. It removes blanket noncollection language, identifies
request log fields, and keeps on-device English generation distinct
from delivery. Checked that it applies to the tracked website source;
the existing dirty website files and published effective date were left
untouched. The draft does not set a retention period, infer use or
tracking, assert Android parity, or announce future narration. No
subscription, Cloudflare setting, website deployment, App Store
privacy answer or handset change.

## Production English model request logging confirmed — 2026-11-09

Read the authenticated Cloudflare dashboard without changing settings.
Zone Logpush prompts for subscription and Workers Routes shows no
configured routes. Separately, Observability → Logs → HTTP requests
returned production English model asset requests with Source IP, path
and timestamp, filtered by the app's exact host and release prefix.
At least one matching record remained readable roughly 20 hours after
the request; no raw values were saved. The retention configuration,
purposes, possible linkage and new narration production origin were not
verified. This supersedes the prior inconclusive scoped API lookup.

Updated the [review handoff](changdao-multilingual-review-handoff.md)
to separate the existing app's privacy review from the new editions.
Apple's [privacy details](https://developer.apple.com/app-store/app-privacy-details/)
distinguish readable retention from real-time servicing, and classify
IP by use. No Cloudflare, live website, App Store, price or build change.

## Editorial changes mapped to actual spoken segments — 2026-11-09

Extended the pinned Swift readback to emit exact segment diffs and a
same-index Qwen chunk forecast for the historic and shorter profiles.
This also runs when a real editorial response is staged; a forecast
cannot grant source, audio or release approval. The forecast marks
shifted chunks separately because Qwen's seed is per index, and a
renderer limit does not block a valid editorial readback.

Fresh comparison of batch 2: the nine affected readings each have one
localized spoken change. Both text chunk profiles predict nine changed
chunks (9/124 historic; 9/182 shorter). The other 142 of the 147 proposed
edits across the ten batches do not affect speech. Five of the nine
readings have current private QA audio; four do not, and 20 of 25
previews would still match if every proposal were adopted.

Verified the five QA source WAV/metadata hashes and checked their
archived requests' spoken hashes, exact chunk text and seed. All match
the historic split; Brazilian Portuguese chapter 8 Reflection and French
chapter 38 Text do not match the current short split. Do not use its chunk
indices to splice historical WAVs. The report is a work estimate, not
permission to reuse, and any revised reading still needs full realignment
and listening. Report:
`qa/editorial-batch-02-narration-work-scope-20261109-v3.json`.
46 editorial tests passed; no editorial selection, render, app, cloud,
or store state changed.

## Three local same-audio A/B checkpoints — 2026-11-09

Prepared a local comparison for Brazilian Portuguese chapter 38 Text
(`quando`), French chapter 1 Text (`Mystère`) and Italian chapter 1
Reflection (`Il`). For each, reverified exact Cloudflare-read-back AAC
and cues, original NAS WAV, and pinned Swift speech script. The relevant
low-energy interval end also occurs in the original WAV within 5 ms of
the QA AAC. B moves one word start to that boundary, keeping its end,
paragraph boundaries, all other cues, words and AAC unchanged.

The native AVAudioPlayer/cue verifier passed all three and observed no
early highlight in B at the probe where A already has visible characters.
The local browser comparison is a review aid, not a native playback
latency measurement or a precise acoustic onset claim. Open
`qa/private-qa-pause-ab-20261109-v1/index.html` on NAS. No synthesis,
installed build, Cloudflare, source manuscript or App Store change.

## Distinguish paragraph activation from visible highlight — 2026-11-09

Compiled a diagnostic against the app's Swift cue and playback snapshot
sources. Verified the private plan and receipt hashes and all 50 asset
hashes again, then replayed all 556 quiet-interval flags. 466 had one or
more new paragraph characters marked before the low-energy interval ended;
285 had at least 150 ms between the first marked character and that end.
These remain detector candidates, not defect counts. The largest gaps in
this screen were Brazilian Portuguese chapter 38 Text (`quando`, 455 ms)
and French chapter 1 Text (`Mystère`, 388 ms).

Italian chapter 1 Reflection (`Il`) activates the paragraph at 183.32 s
but its first character marks at 183.780 s, 323 ms before the low-energy
interval ends. Brazilian Portuguese chapter 8 Reflection (`A`) activates
at 308.58 s but does not mark a character until 309.420 s, after the
interval ended at 309.333 s. The earlier 0.75-second observation was
paragraph timing, not a visible highlight delay. The pinned raw WAVs
contain the same pauses (AAC boundary difference below 0.5 ms); 10 audible
post-pause PCM windows matched the AAC within one 24 kHz sample, with
correlation above 0.995. This is not a device latency or onset verdict.

Updated the handset guide and stored the computed replay at
`qa/private-qa-cue-visible-highlight-20261109-v1.json` on NAS. No media,
timeline, app, cloud or store change. The UI test remains human observation
in the installed QA build.

## Private catalog paragraph-pause triage — 2026-11-09

Verified the byte counts and SHA-256 of all 50 locally retained audio/cue
objects against the private Cloudflare readback receipt. Scanned the 25
exact delivered AAC files and 1,197 paragraph starts against the first
word's cue. The diagnostic requires a continuous interval below −48 dB
of at least 240 ms, with the cue inside the interval and at least 180 ms
remaining. There were 556 diagnostic flags; these are not defect counts.
The two with at least 750 ms remaining were Italian chapter 1 Reflection
(`Il`, 183.32 s, 783 ms) and Brazilian Portuguese chapter 8 Reflection
(`A`, 308.58 s, 753 ms). Added both to the handset listening guide.

The screen advances at character granularity, so the cue start is not
the exact instant a character lights up; the end of low energy is not a
word-level speech onset estimate. This screen does not measure late cues,
non-initial words, pronunciation or physical device output. Four scanner
tests passed; the private report is stored on NAS at
`qa/private-qa-cue-pause-triage-20261109-v1.json`. No timeline, audio,
installed build, cloud or store change.

## Download privacy and production logging evidence — 2026-11-09

Disabled automatic cookie handling on asset requests and disabled cookie
acceptance plus URLSession cookie and credential stores in the shared
download driver. The settings apply to new English model and prerecorded
narration requests. The background identifier, launch events, connectivity,
per-request cellular consent and byte ranges remain unchanged. This does
not change English content, playback, or provider logging.

33 focused iOS simulator tests passed. A fresh, broader simulator run with
the native transfer driver passed 157 tests, including seven loopback HTTP
scenarios (23 requests) and the optional archived AAC specimen. The HTTP
cases cover disconnect/resume, range and integrity handling, retry and
terminal errors. The configuration and request tests verify the cookie
and credential policy; the wire regression verifies transport behavior,
not Cloudflare privacy settings or an on-device production install.
Evidence: `.local/narration-download-privacy-ios.xcresult` and
`.local/ios-simulator-qa-20261107-v1/native-http-no-shared-stores-media.xcresult`.

The live privacy and support pages still lack the multilingual delivery
description. A production zone lookup was denied (HTTP 403); a private
QA worker's local observability setting cannot substitute for production
readback. The [review handoff](changdao-multilingual-review-handoff.md)
now identifies the remaining per-origin logging and retention checks.
No change to the signed handset QA app, Cloudflare, live website, App
Store privacy answers, or price. Timing and editorial reviews remain
independent of this engineering result.

## Listing claims and binary-only upload — 2026-11-09

Adjusted all eight future App Store localizations (six added reader
regions plus en-US and en-GB). Promotional text distinguishes five
free chapter choices from the permanent purchase for all 81. The
reading screenshot caption states the purchase requirement on the
same image that mentions all 81; the free-preview caption says the
reader chooses the five. Offline captions say to prepare narration
while online (English) or download the chosen chapter beforehand
(prerecorded editions), without implying that the app ships all
audio or that one chapter download prepares the entire book.
The draft validator still reports `uploadAllowed: false`; the
caption plans are not captured screenshots. Existing metadata
under Fastlane and the public listing are untouched.

The Chang Dao release lane now skips metadata, screenshots and
draft-version changes independently during binary upload. These
flags are separate in the [Fastlane upload contract](https://docs.fastlane.tools/actions/upload_to_app_store/).
Use the same verified TestFlight build for the eventual review handoff.
Eight offline lane tests (39 assertions) and 40 store tests passed;
no credentials, network uploads, release/price change or store write.
[Apple's metadata accuracy rules](https://developer.apple.com/app-store/review/guidelines/#accurate-metadata)
still require actual screenshots and clear paid-content disclosure.

## Full-candidate TestFlight gate and private asset exclusion — 2026-11-09

The previous TestFlight lane silently permitted an English-only archive
when no verified stage was supplied. Chang Dao's ordinary beta and release
lanes now require a named verified stage and trusted delivery receipts
before Apple authentication/signing, and check the exact exported IPA.
An intentional English-only diagnostic requires explicit local beta opt-in,
cannot be combined with release inputs, and is refused on CI. A private
listening QA build input is rejected before either distribution lane.
Tuist's temporary stage environment is restored even when previously unset.
No trusted CI transport was added; run the actual candidate on the trusted
machine and select the same TestFlight-tested build in App Store Connect.

The artifact checker previously accepted a complete synthetic six-locale
IPA with an extra private QA catalog at the root or inside its framework.
Both red cases now fail. Seven offline Fastlane tests (38 assertions) and
40 Python store tests passed. The Fastlane tests use stubs; no real
signing, authentication, build upload, content, R2 or store change occurred.

## Full private catalog playback check — 2026-11-09

On fresh, isolated iOS 27.0 simulators, the private Debug 1.0.0 (6)
bundle `com.rockhammerlabs.daodejing.listeningqa` opened all 15
locale/chapter pairs. The test confirmed Wi-Fi preparation and then
playing state plus advancing decoder progress for each of the 25
catalog readings. The 10 second-tab plays reused the cache without
another consent prompt. Chapter 38 entered from the second book
in German, French and Brazilian Portuguese. No purchase or debug
unlock was used.

The first combined result includes one Brazilian runner SIGTERM,
not a playback assertion. The same built test passed for all five
Brazilian readings on a clean separate simulator; the other five
locale tests passed in the combined result. Verified the union of
25 exact per-reading pass records against the preview plan and read
back every installed cache file: 50 sizes and SHA-256 values matched
the private Cloudflare receipt, totaling 37,953,746 bytes. Evidence:
`.local/private-qa-full-catalog-v2.xcresult`,
`.local/private-qa-full-catalog-br.xcresult`, and
`.local/private-qa-full-catalog-cache-readback.json`.

This verifies startup/download and cache reuse for the entire
existing private catalog, not complete listening, pronunciation,
word onset accuracy, device audio-route behavior or the full book.
No Cloudflare writes, physical install, new audio, or store changes.

## Verify the exact editorial selection subset before narration work — 2026-11-09

`plan_editorial_selections.py --candidate-directory` now writes only
unqualified, nonconflicting selections to a new diagnostic NAS stage,
builds the app's Swift speech exporter, and verifies Text and Reflection
for each touched manuscript. It compares the readback to the exact
predicted private-preview impact and seals a hash-linked report only
when the two agree. It neither edits the core map nor grants release
approval. A batch with no unqualified adoptions has nothing to stage.

Using the actual nine- and ten-batch input packets with temporary
synthetic returns, staged three of 147 items. Six Swift exports
confirmed that only French chapter 38 Text and Reflection would
change, and only Text has an affected existing QA preview. The
Brazilian chapter 38 Meaning-only selection did not pick up the
unselected Reflection heading; the noted adoption, conflict and
revision request were not staged. All 44 editorial tests passed.
The synthetic response and stage were removed; no user decision,
official content, device, synthesis, R2 or store change.

## Exact AAC/WAV clock check for German chapter 1 Reflection — 2026-11-09

Compared the private Cloudflare-read-back AAC and its pinned raw NAS WAV.
Decoded both to mono PCM at 24 kHz and matched speech windows across all
46 source segments plus the 31 existing checkpoints. All 77 had a
zero-sample best offset in the bounded search (lowest normalized
correlation 0.963). The AAC decoder output had 992 extra samples at
the end relative to the source (41.3 ms); sampled speech did not shift.
This excludes a common compression offset in the measured windows,
not an iPhone audio-route or perceptual latency claim.

The four open word starts remain open: the AAC matches the source at
each, but energy around “Diese”, “noch”, “zu” and “kann” does not
independently identify the word boundary. No change to these cues or
the 14 supported local comparison edits. The calibrated “Nichtsein”
window supports the intended word without approving its entire
segment; the identical “Laozi” suffix at the end receiving different
recognizer outputs remains recognizer instability, not pronunciation
acceptance. No rerenders, upload, English, or store change.
[Clock report](/Volumes/local/agents/changdao-multilingual-20261105/qa/de-ch01-private-aac-clock-20261109-v1.json).

## Batch confirmation and exact legacy import — 2026-11-09

The ten-batch offline review page can now carry forward choices from
the exact prior five-, six-, seven-, eight-, and nine-batch packets.
The current ten-batch packet JSON and hash are byte-identical to the
previous page; only the offline UI changed. The generator matches
source-book and complete item identity. Importing a stale selected
item or an opposing choice aborts without replacing the current
form. Empty rows do not overwrite choices or notes.

Bulk adopt requires one explicit batch and confirmation. It is limited
to visible, unselected, unannotated proposals with no spoken impact.
The page still only exports local selections. On the real 147-item
page, isolated Chrome passed legacy import, rejection of unknown and
opposing selections, cancel/confirm, preservation of notes and hidden
or speech-changing entries, and export with the same fingerprint.
43 editorial tests passed; the synthetic browser selections were not
retained as user choices. No content, phone, audio, R2 or store change.
[Updated review page](/Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-decisions-batches-01-10-20261109-v2/index.html).

## Source comparison outside the keyword screen, editorial batch 10 — 2026-11-09

Compared the complete Text and Meaning passages in chapters 9, 12 and 24
across all six locales. The 18 Meaning-only proposals clarify what
cannot be kept sharp, restore the gallop and loss of composure, and make
the aversion apply to the conduct in the chapter. No source variant
or Reflection text changes. Re-exported 36 readings with the app's
Swift segmenter; every spoken line, segment layout and spoken digest
matches the pinned current manuscript. The ten-batch decision packet
now has 147 proposals, 142 with no spoken impact; the same five prior
proposals would affect nine readings. This does not mark an edition
approved or change the official manuscripts, audio, Cloudflare, or store.
[Batch 10](changdao-editorial-batch-10.md).

## Deliver permanent unlock before StoreKit acknowledgement — 2026-11-09

The shared StoreModel previously called `finish()` before exposing a
verified checkout to the reader. It now grants the configured, active
SKU before acknowledging delivery. Listener updates reconcile with
verified current entitlements first, and leave an active non-consumable
unacknowledged if its grant is not visible. Unknown product IDs are
not consumed by this listener. A late entitlement response cannot
overwrite a newer applied response or the verified checkout; a fresh
StoreKit snapshot can still revoke the grant. No additional StoreKit
lookup or finish retry was added to the direct checkout.

Nine focused native tests passed, including grant-before-acknowledgement,
stale response rejection, and removal on a subsequent authoritative
snapshot (deterministic fixture, not a real refund). Evidence:
`.local/store-deliver-before-finish-ios.xcresult`. This is separate
from the observed local StoreKitTest finish discrepancy and cannot
substitute for physical TestFlight sandbox checkout and restore.
No production purchase, upload, price, or App Store change.

The app-host StoreKitTest re-run proved the local catalog and checkout
routing and returned 13 passed, 2 failed, zero skipped. A verified
checkout unlocked the book and a fresh model read back the grant;
the repeat-restore assertions did not report a duplicate. Both
app checkout/restore cases still failed the strict assertion because
the one corresponding transaction remained unfinished. The direct
StoreKit control passed in this particular run; that does not clear
the app-host failure or override earlier isolated reproductions.
Evidence: NAS `qa/ios-storekit-20261107-v1/deliver-before-finish-ios271-v1`.
The strict gate remains open. Do not use a Simulator lookup or a
second finish as a production workaround.

## In-app seek for timing review — 2026-11-09

The isolated listening QA app shows elapsed/duration and lets a reviewer
seek while paused. The new position comes from the AAC decoder clock;
the same cue mapper redraws the highlight and the reader jumps to the
matching paragraph. Seeking neither starts audio nor acquires the audio
session. Both the view and its bridge require Debug and the private QA
bundle ID.

The real Cloudflare German chapter 1 Reflection simulator test passed
download, playback, pause, forward/back seek and resume. Its paused
screenshot shows 5:32 / 7:59 and the highlighted text in the visible
paragraph. Evidence: `.local/private-qa-seek-ios.xcresult`. The signed
private 1.0.0 (6) build was installed and read back on the iPhone 12 Pro;
the store app remains 1.0.1 (6). The normal Tuist graph was regenerated.
The focused native suites passed 32 tests with one optional NAS specimen
skipped; a normal unsigned simulator Release build used the production
bundle ID and contained neither the QA manifests nor the seek UI identifiers.
No audio, timecodes, editorial approval, production upload or store
change; subjective timing on the physical device is still pending.

## In-app timing review handoff — 2026-11-09

Re-read all 50 existing private QA R2 objects for the 25 current-script
pilot readings: every full response matched its pinned size and SHA-256,
all byte-range checks passed, and an invalid capability returned 404.
This covers all eligible recordings in the retained inventory, not the
972 planned readings; 11 stale-script readings and 936 with no candidate
were not staged. No duplicate uploads or new synthesis were needed.

The connected iPhone 12 Pro still reports the separate Chang Dao QA
1.0.0 (5) and the unchanged store app 1.0.1 (6). The test app could not
be opened from the Mac while the phone was locked; subjective timing
review still needs the user on the device. The [checklist](changdao-iphone-narration-qa.md)
starts with German chapter 1 Reflection. Internal timing review can
proceed before editorial sign-off; no approval, production R2, price,
English or App Store change.

## Mixed-version editorial selection intake — 2026-11-09

Added an intake planner for exported selections across unchanged
proposal identities and the same Chinese mother. Pending entries never
override selections. Opposing choices are held, and adoptions with
notes are held for interpretation. The planner reconstructs the selected
subset against the pinned current manuscript and predicts exact modes
and private previews needing re-verification. This output cannot apply
edits and explicitly requires a fresh Swift export of the chosen subset.

The real five- and nine-batch packets passed a synthetic mixed-return
test: three unqualified adopts, one conflict, one qualified adoption,
one revision request, and 123 pending. Only the French chapter-38
wording would affect two readings, one with an existing phone preview;
the selected Brazilian chapter-38 Meaning patch did not accidentally
pick up its unselected Reflection edit. The synthetic exports were
temporary. No real returned JSON was found in the scoped locations and
no decisions, manuscript, device, R2 or store changes were made.

## Meaning keyword-screen closeout and editorial batch 9 — 2026-11-09

[Chapter 71](changdao-editorial-batch-09.md) restores the cause-and-effect
of treating the previous verse's false certainty as a defect. The six
Meaning-only draft manuscripts produced 12 Swift spoken exports with
unchanged text, segmentation and hash. Recommend retaining the other
eight screen hits (German 33, French 38, and all six versions of 61).
All 129 keyword hits now have a disposition: 121 proposed changes and
eight retain recommendations. The cumulative nine-batch packet covers
129 proposed changes (including eight outside the keyword screen);
124 do not affect narration. This closes the keyword screen only, not
the all-chapter editorial or listening gates. No user decision or
release, audio, cloud, device or store change was made.

## Editorial batch 8 — 2026-11-09

[Chapters 52, 55 and 63](changdao-editorial-batch-08.md) restore 18
Meaning passages without presenting safety promises, medical methods
or an exclusive reading of the punctuation. 36 actual Swift exports
retain the same spoken text, segments and digest. 115 of 129 screened
paragraphs have draft proposals; 14 interpretation/style items remain.
The eight-batch packet contains 123 proposals, 118 with no voice impact.
No editorial acceptance, formal manuscript, phone QA, cloud or store
state was changed.

## Editorial batch 7 — 2026-11-09

[Chapters 49, 60, 62, 75, 79 and 80](changdao-editorial-batch-07.md)
close the remaining 21 direct-restoration findings with Meaning-only
drafts. Compared all touched passages against the Chinese source and
localized Text; checked 40 actual Swift exports for identical spoken
lines, segmentation and digest. The seven-batch packet has 105 proposed
edits, 100 with no voice impact. The screen ledger now has 97 proposed
repairs, 18 restorations with caution and 14 interpretation/style items.
None of the proposals is approved, and no production map, QA build,
audio, Cloudflare or store state was changed.

## Editorial batch 6 — 2026-11-09

[Chapters 36, 56, 57 and 72](changdao-editorial-batch-06.md) restore
the active paired clauses and subtle seeing, the knowing/speaking
contrast, the political opening question, and the consequence of
not oppressing people's livelihood. 24 Meaning-only proposals were
checked against the Chinese mother and all six localized Texts.
The 48 actual Swift exports were identical in spoken text, segment
layout and spoken digest. Of 129 screening hits, 76 have staged
proposals; 53 await further review. The [six-batch packet](/Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-decisions-batches-01-06-20261109-v1/index.html)
contains 84 proposed edits, 79 without spoken impact; the older packet
remains intact. No approval, release content, audio, QA, R2 or store action.

## Offline decision packet for batches 1–5 — 2026-11-09

Combined the 60 exact proposals into one [offline review page](/Volumes/local/agents/changdao-multilingual-20261105/qa/editorial-decisions-batches-01-05-20261109-v1/index.html)
with the Chinese source, full current and proposed text, per-item voice
impact and filters for region/batch/voice. Read the current pinned
manuscripts and checked IDs against the 106 actual Swift draft exports.
The packet fingerprint binds the source book, map, proposals and
reconciliation. Returned choices can be validated read-only against
that fingerprint; they do not apply edits or mark a release approved.
An isolated browser run verified counts (60/55/5), JSON payload, that
59 unselected items stayed pending, and restoring the exact export.
Three verifier tests cover partial, stale, missing/duplicate and
unexplained selections. No user decision has been made on their behalf.

## Screen triage and editorial batch 5 — 2026-11-09

Assigned all 129 flagged Meaning paragraphs a source-anchored review
action: 52 have staged proposals, 45 need source restoration, 18 need
restoration with interpretive/safety boundaries kept, and 14 need
interpretation or style review. This does not cover unflagged paragraphs.
[Batch 5](changdao-editorial-batch-05.md) restores the six warnings and
royal self-names in chapter 39, the full generation sequence and yin/yang
image in 42, and the distinction between helping and giving in 81.
24 Meaning-only changes across 18 drafts have 36 identical actual Swift
spoken exports by text, segments and hash. All five batches now total 60
proposals, 55 of which do not affect narration. No editorial decision,
authoritative map, QA build, cloud, or store action was taken.

## Full Meaning screen and editorial batch 4 — 2026-11-09

Scanned 1,446 Meaning paragraphs in all 486 pinned localized manuscripts
for edition/translation language; flagged 129 paragraphs for review,
not 129 proven defects. Compared chapters 41, 50 and 76 across all six
editions with the fixed Chinese mother and localized Text. [Batch 4](changdao-editorial-batch-04.md)
restores omitted images and clauses in 18 Meaning-only drafts. The 36
actual Swift exports retain their exact spoken lines, segmentation and
hashes. The four-batch reconciliation counts 36 proposed edits, 31 of
them Meaning-only, and the same nine would-change readings from batch 2.
No change to release content, handset QA, R2, audio or store. The remaining
screened passages require human adjudication; this is not complete
semantic or regional-language review.

## German pilot cache survives origin outage and relaunch — 2026-11-09

Used the exact four German chapter-1 private-pilot files verified
against the Cloudflare receipt, served by a temporary loopback HTTPS
origin in a Debug simulator-only full-catalog fixture. No production
staging receipt, signing or deployment was used. The real private QA
catalog correctly rejected an alternate host; its allowlist was not
modified. The origin fixture replayed the published bytes, not tones.

After online Reflection playback, the test terminated the app and
disabled the origin. On relaunch, trial access was intact, Text and
Reflection both started from cache and advanced without download
consent. For Reflection the test selected Start over at the expected
saved-position prompt; this is not a saved-segment seek test. One test
passed with no skips, all four installed asset hashes matched, the
origin saw zero app media requests after being disabled, and a separate
host probe received HTTP 503. Evidence: `.local/private-qa-origin-outage-v4/`
contains `offline.xcresult`, `wire.json` and `cache-readback.json`.

This verifies media-origin unavailability on a simulator, not actual
airplane mode, a paid entitlement, or listening accuracy. No phone,
Cloudflare, formal manuscript or App Store changes. The simulator-only
trust and fixture were removed from the active build setup.

## Private R2 playback on all six locales — 2026-11-09

Expanded the real-cloud private-app UI test to chapter 1 Reflection in
all six locales. An isolated fresh iPhone 16 Pro iOS 27.0 Simulator ran
the private Debug app. For each locale the test reached the expected
localized chapter and opening heading, accepted Wi-Fi download consent,
observed playing state and a nonzero decoder-driven progress readout,
then stopped playback. Six passed, zero failed or skipped. German and
Spanish playback attachments visibly show a gold prefix in the body,
but neither a screenshot nor nonzero progress validates cue accuracy.

All 24 chapter-1 cache files (six locales × Text/Reflection × audio/cues,
25,005,054 bytes) matched the private Cloudflare receipt and QA plan by
size and SHA-256. Only Reflection playback was exercised. Evidence:
`.local/private-listening-qa-six-regions.xcresult` and
`.local/private-qa-six-regions-cache-readback.json`. The review guide now
uses pause/resume, not scrubbing: the QA waveform is a read-only meter.
No uploads, phone install, production content, purchase, or store change.
The final true-device timing and manuscript decisions remain unverified.

## Editorial and handset QA reconciliation — 2026-11-09

Materialized the previously prose-only French chapter-1 F1 proposal
and exported both Swift readings without changing the release map.
Reconciled all three draft batches with the pinned current core map and
the exact private app preview plan. 18 proposed edits span 17 manuscripts
and 34 verified reading exports. 13 Meaning-only edits change no
spoken text. The other five edits would change nine readings, five of
which are in the current handset QA package. 20 of its 25 previews
would still match if all proposals were accepted; German chapter 1
Reflection is unaffected. This was a dry run; no decisions, content,
device, synthesis queue, R2 or App Store writes were made.
[Decision sheet](changdao-editorial-decisions.md).

## Internal editorial batch 3 — 2026-11-09

[Chapters 25 and 48](changdao-editorial-batch-03.md): compared all 12
current localized manuscripts. Two chapter-25 Meaning proposals clarify
phrasing without changing the human/king variant or the note on ziran.
Six chapter-48 Meaning proposals state the interpretation of governing
without burdening the people directly. All eight proposals are confined
to Meaning. All 16 affected draft Swift exports have identical spoken
lines, segments and spoken hashes to current exports; no audio would
need replacement for these edits. Awaiting editorial decisions; the
current map, audio, in-app QA and production are unchanged.

## Retained recording check — 2026-11-09

Cross-checked the current 972 spoken scripts against the current QA
input, pinned recording history and verified isolated queue audits.
52 distinct evidence sets yielded 25 current-script candidates, all
already in the private app: 9 exact-cue candidates and 16 requiring
cue review. 11 other readings had only stale script recordings, and
936 had no candidate in the inspected sources. Missing from this
inventory is not a decision to synthesize again. This did not write to
Cloudflare, change the phone build, or approve text, audio or timing.
[iPhone review checklist](changdao-iphone-narration-qa.md).

## Internal editorial batch 2 — 2026-11-09

[Chapter 8 and 38 proposals](changdao-editorial-batch-02.md) read back 12
manuscripts and the 24 current Swift reading identities. Four localized
chapter-38 Meaning versions omit the explicit “beginning of folly” clause;
their Meaning-only patches preserve the spoken text. Other proposals
clarify keeping one's word, distinguish the French ren from “fully human,”
and shorten one Brazilian Reflection heading. The already decided
chapter-38 lower-virtue textual reading and its variant note are unchanged.

Eight proposed manuscripts and 16 actual Swift draft exports are on NAS
at `qa/editorial-batch-02-proposals-20261109-v1`. Nine readings would
change if all proposals are accepted; five of those have a take in the
private QA app. Neither the authoritative content map nor the private
audio/cue objects were changed. Next: collect the user's decisions by
proposal ID, then advance only accepted changes into the current map.

## Local German cue A/B — 2026-11-09

Built a second cue file against the exact QA AAC and installed-cue hashes.
It moves only the 14 waveform-supported word starts to the midpoint of
each onset bracket. Word ends, UTF-16 offsets, segment bounds, text and
audio are unchanged. The app's actual Swift cue validator and playback
snapshot code, plus AVAudioPlayer AAC readback, accepted both sets.
Sampling immediately before the candidate start produced less early
highlighting in all 14 cases; no adjacent cue was edited.

[Local A/B](/Volumes/local/agents/changdao-multilingual-20261105/qa/de-ch01-onset-comparison-20261109-v1/index.html)
plays both highlight treatments against one audio clock. Its
`review.json` pins both cue files and the existing audio. This is
diagnostic; it does not amend the handset, private Cloudflare copy, or
release gate. Four other starts and 13 lexical differences remain
untouched. Next: use phone/ear observations to choose the accepted
corrections, then recheck all chapter cues before staging production.

## Private QA timing checkpoint — 2026-11-09

Matched all 31 German chapter 1 Reflection checkpoints to word offsets in
the exact Cloudflare-read-back QA cue file, not to a new render or an
assumed copy of the original transcript. Of these, 14 have isolated
waveform support for a later onset; four remaining start discrepancies
and 13 text/recognizer differences still require adjudication. For
example, the installed cue has `Das` at 8.62 s, with waveform bracket
8.94–8.96 s. This establishes a diagnostic timing discrepancy, not
perceptual or release approval.

The [local jump-to-time listening sheet](/Volumes/local/agents/changdao-multilingual-20261105/qa/de-ch01-in-app-listening-checkpoints-20261109-v2/index.html)
uses the identical compressed audio file already served to the QA app,
without Cloudflare credentials or a network dependency. Its companion
`checkpoints.json` pins both the audio and cue bytes. It does not update
the device, release stage, audio files, production R2 or store settings.
Next: compare the suspected early onsets with the iPhone playback and
record any additional spots or textual discrepancies separately.

## Private in-app listening build — 2026-11-09

The user chose to inspect synchronization in the app before production
acceptance. The separate Debug-only **Chang Dao QA** was signed and installed
on the connected iPhone 12 Pro as `com.rockhammerlabs.daodejing.listeningqa`
1.0.0 (5); device readback also shows the untouched store app 1.0.1 (6).
Opening the QA app via CoreDevice was refused while the device was locked.
This is not a TestFlight build and does not change the live app.

25 matched pilot readings in six locales (9 exact-text cue sets and 16
provisional sets) are available from 50 objects, 37,953,746 bytes, in
the dedicated private `changdao-narration-qa` Standard bucket. The stale
French Reflection was excluded. A read-only capability URL expires on
2026-11-16 at 18:20 UTC+8; it is not written into the release record. The
worker rejects unauthorized requests and is not a production origin.
Cloud readback matched all bytes and byte-range responses. Raw WAVs,
preview plan and the transport receipt remain on NAS at
`qa/private-listening-qa-20261109-v1`. The diagnostic cue planner uses
the current app script and observed word anchors, interpolating unmatched
intervals only for human checking. No synthetic cue is release-approved.
The dedicated simulator test passed one real Cloudflare test with zero
skips: German chapter 1 Reflection, fresh Wi-Fi consent, downloaded
bytes and cue validation, playback started, progress advanced, then stop.
Evidence: `.local/private-listening-qa-real.xcresult`. This is transport
and playback evidence, not a human synchronization judgment.

The code and Tuist manifest require both Debug and the separate bundle ID
to activate the sparse catalog. The production loader and approved-book
requirement remain unchanged. No production R2 writes, store action,
price change or English content change. The next acceptance step is to
observe actual audio/highlight timing in the QA app and capture corrections
with locale, chapter, tab and playback time.

The [chapter 1 editorial batch](changdao-editorial-batch-01.md) is awaiting
the user's separate batch confirmation. The latest same-WAV German
diagnostic follow-up at `qa/de-ch01-reflection-cue-followup-20261109-v1.json`
brackets two formerly unresolved onsets (`Das`, `Wer`) and verifies a
completed offline contrast run. One calibrated window supports
`Nichtsein`; other windows did not calibrate. No newly confirmed misread,
no TTS rerender and no production timeline approval.

## Full-release handoff is waiting on independent review — 2026-11-08

Repeated the read-only inventory against the current chapter-17 core
map. All 486 draft chapters and 972 readings are present; all six
edition gates remain unaccepted, with zero eligible renders or reuse.
No returned findings were found in the known current or prior handoff
locations or the scoped download check. Earlier turns could still
resolve editorial, audio, purchase-entry and review-copy work; none
of that supplies the missing independent source/native and voice
decisions. The immediate input is each edition's findings export
from the current NAS review bundle, or explicit direction about an
external review channel and what material may be shared.

Both identified arm64 device archives remain unsigned diagnostics and
lack the prerecorded narration catalogs. No signed full candidate
was found in the checked paths. The isolated synthesis queue is
paused with zero queued/running jobs; its disk-reserve safety latch
is set. Do not resume the queue or clear the latch because a planning
check ran. Once the first genuinely approved edition is available,
check disk/telemetry without weakening the guard, bind the decisions
to exact assets, and run the authorized local production lane.
Passing audio and highlight timelines precede R2 Standard delivery
and the signed TestFlight candidate. Full scope, English, price
sequencing and distribution intent are unchanged.

## Review route and website disclosure — 2026-11-08

Compared the existing App Review/support instructions against the
current iOS paths. They sent users to Settings to restore, but only
the free-preview and locked-chapter views contained Restore Purchases.
An isolated clean Simulator first reproduced the missing button. The
shared restore control is now also in Settings, independent of chapter
selection, allowance, and product-catalog availability. Its Settings
version reports verified access, no purchase found, or a sync failure
with six-region strings. It calls the same existing StoreKit restore
path; no checkout or entitlement implementation changed.

Verified the red-to-green Settings path without tapping Restore,
buying, selecting a chapter or spending a preview. The clean app
Simulator suite had four passes, and the ReaderFeature and six-region
copy regressions had eleven passes. Evidence: `.local/restore-entry-qa/`
red, green and reader-regressions result bundles. The temporary
simulator was removed. A real restore still needs the final signed
TestFlight candidate and verified Sandbox account.

Created `store/review-drafts/changdao-multilingual-ios.en-US.txt` and
`docs/changdao-multilingual-review-handoff.md`. The note is 2,381 UTF-8
bytes, with exact chapter-selection/consent/restore paths, no fixed
price or credentials, and no claim that the current candidate is ready.
The five free chapters are user-selected, not permanently chapters 1–5.
Signed-candidate device/OS and matching review recording remain to add.

Read-only public fetch of both support and privacy URLs returned HTTP
200 ($0 total). Support still describes the old voice path; privacy
does not describe the new prerecorded delivery. Proposed replacement
sections are local drafts; the website worktree was not edited or
deployed. The draft calls out that a file path may identify the
requested chapter. The App Store label still needs actual CDN log
retention and partner-processing evidence, independent of no-login and
no analytics SDK. No App Store Connect action, payment, R2 write or
formal content change.

## Current review candidate: chapter 17 across six editions — 2026-11-08

For the next review use NAS `qa/validation/20261108-ch17-editorial-v1/core-file-map.json`
and `review-bundles/index.html` in that directory. The preceding maps,
reviewer bundles and exact audio remain intact as historical evidence,
not the current intake target.

The fixed Chinese Text and Meaning assign affection and praise at the
second rank to the people. All six prior Meaning passages instead made
the rulers seek affection and praise, a possible motive discussed in
Reflection rather than what the verse says. The new Meaning restores
the people's actions. German, Spanish and both Portuguese Text passages
also distinguish the four ranks explicitly; their Reflection quotations
track the exact revised Text. The rest of the commentary, the six
chapter structures, the Chinese mother, and English were unchanged.
Humanizer read-back favors explicit actors and simple region-appropriate
wording without adding a motive or a textual variant.

The versioned map selects six revised manuscripts and pending reviews
plus twelve fresh app-segmenter scripts. Eight spoken hashes changed;
French and Italian Meaning-only edits left both spoken readings unchanged
even though their manuscript and script-file digests changed. Full
inventory readback verified 486 manuscripts and 972 scripts; all records
outside chapter 17 are identical. The preflight for this map reports
zero renderable/reusable, 972 blocked by missing production acceptance,
and no submitted work. Existing older audio is not relabeled.

Six new offline review ZIPs bind both forms to the new edition digests.
The prior source and both audit pins are revalidated before using its
blind labels; the 24 short takes and 23 diagnostic pilots, their audio
digests, spoken script identities and A–D order all match the prior
packets. No reviewer findings were carried over. The supported
`--prior-core-map` path preserves only labels and still checks each
pilot against the new spoken text. No external sharing, new synthesis,
R2, English, pricing or App Store action.

## Recorded narration through real HTTPS, app UI and cache — 2026-11-08

### Playback-session ownership and background follow-up

The prerecorded path activated the shared iOS audio session as soon as
the user tapped Listen, before cache validation, consent or download.
Moved activation into the native recorded player immediately before
valid decoder output. Pause, stop, natural completion and start
failure release only an audio session this player acquired; pause
retains the decoder clock and manual/system-permitted resume
reactivates audio. The English synthesis path is unchanged. This
follows [Apple's session activation guidance](https://developer.apple.com/documentation/avfoundation/configuring-your-app-for-media-playback)
and uses [notifyOthersOnDeactivation](https://developer.apple.com/documentation/avfaudio/avaudiosession/setactiveoptions/notifyothersondeactivation)
when relinquishing audio.

The new lifecycle assertions did not compile against the old player.
With the new ownership contract, the playback and session suites
reported 18 passed and one opt-in NAS specimen skipped. They cover
invalid duration, activation/decoder refusal, pause/resume, stop,
completion and the simulated interruption/route handlers.

A fresh Debug app on an isolated iPhone 16 Pro (iOS 27.0 Simulator)
passed the full HTTPS fixture UI test, including free trial, approval,
play/pause, changing tabs and offline relaunch. After offline play
started, Home put the app in running-background state, followed by a
three-second dwell; the decoder-derived readout increased from 12%
to 46% on return. The built plist included the audio background mode.
The wire log still shows one request for the first range and zero
media requests after origin shutdown. This proves that simulator's
background transition, not physical lock-screen, real call, wireless
route or other-app playback recovery.

Evidence: `.local/recorded-audio-session-green.xcresult` and
`.local/playback-https-v3-background/playback.xcresult` including its
background-progress attachment. The isolated simulator and temporary
trust were removed and the standard project graph regenerated.
No formal audio, English manuscript, R2, App Store or pricing change.

An isolated iPhone 16 Pro simulator (iOS 27.0) used a single synthetic
German chapter with two generated tone AACs and matching diagnostic
word cues. This was an unsigned-for-distribution Debug fixture without
a trusted staging receipt. Only the temporary simulator trusted its
local CA. The app used its production background HTTPS driver and
download policy; the audio server was bound to loopback and did not
access R2. The UI opened a genuine free-trial chapter in the isolated
container, accepted Wi-Fi-only consent, and displayed preparation.
No purchase, sandbox transaction or developer unlock was used.

The first UI run completed, but the HTTPS log caught wasted traffic:
after truncating the second chunk at 32 bytes, iOS requested the
remaining bytes and delivered a reassembled file with the final
suffix's Content-Range. The downloader treated that as a mismatched
response and fetched the first verified 64 KiB again.

The recorded-audio path now accepts a bounded same-end suffix only
through the existing total-size/ETag policy, with a strong ETag and
exact full-chunk size and SHA-256 in the store. A short or corrupt
body retries only that chunk. Changed/weak ETags and mismatched
metadata still fail the existing validation. The English model
transfer code was not changed. Three cases reproduced failures
before the fix; all seven parameter cases and 28 named unit tests
passed after it, including the unchanged shared HTTP policy tests.

The fresh app UI rerun passed with no skips. The log now shows one
request for the first chunk and only the missing tail retry for the
second. Four installed cache files (two AACs and two cue sheets)
matched the expected SHA-256. With the local origin disabled,
terminating and reopening the app played from cache with zero new
requests and no additional consent. In the text screenshots only the
spoken prefix changed color, the two paused frames were pixel-identical,
and the stopped frame matched the original. Switching to Reflection
stopped Text playback. This does not verify Reflection playback,
the real words/times, carrier transition, mid-transfer OS relaunch,
native listening acceptance or the final signed release.

Evidence: `.local/playback-https-v1/transfer-suite-{red,green}.xcresult`,
`.local/playback-https-v{1,2}/wire.json`,
`.local/playback-https-v2/playback.xcresult` and `evidence.json`.
The temporary simulator and its local trust were removed, fixture
products quarantined in the diagnostic directory, and the regular
project graph regenerated. No English content, formal audio, R2,
App Store or pricing change occurred.

## Six-region iOS consent and language-switch UI regression — 2026-11-08

An isolated iPhone 16 Pro simulator (iOS 27.0) used deliberately inert,
synthetic edition books and catalogs with a reserved invalid hostname.
The fixture had no trusted staging receipt and was never a candidate.
The first run reproduced two failures: selecting Deutsch dismissed
Settings, and the Brazilian Portuguese Today narration sheet did not
expose its expected localized title. The earlier English-only UI smoke
could not detect either issue.

Removed the root tab-tree identity reset on a language change so the
active Settings sheet and tab remain, while the existing repository
and audio language lifecycle still update. Passed the current app
language and formatting locale explicitly to the narration sheet.
Changed tab targets to accessible buttons with localized labels,
selected state and 44-point minimum height.

Actual simulator UI rerun: 10 passed, zero failed or skipped. The six
locale cases observed their localized consent title and Wi-Fi choice,
including distinct pt-BR and pt-PT wording, dismissed via Not now,
then reached the correct edition's Contents with selected-state
readback. Settings remained open after the English→German switch,
updated its Done text and returned to Profile when closed. The three
existing English smoke cases also passed. There were no downloaded
narration or model payload files in the isolated container. Six
diagnostic screenshots were exported; they show synthetic copy/size
and must not be used in the listing.

Evidence: `.local/staged-ui-red-v1.xcresult`,
`.local/staged-ui-green-v1.xcresult` and
`.local/staged-ui-consent-screenshots`. The fixture app was removed
from the isolated simulator, the simulator shut down, the fixture
stage removed and the normal project graph regenerated and checked.
No device install, playback/highlight timing, actual offline download,
VoiceOver focus-order test, store action, pricing or formal narration
change occurred. The six native editorial and regional listening
decisions and the final signed channel test are still required.

## Physical iPhone and read-only sandbox evidence — 2026-11-08

Current CoreDevice readback: the connected iPhone 12 Pro (iOS 26.7.1)
has `com.rockhammerlabs.daodejing` 1.0.1 (6). The app listing does not
prove installer/channel or transaction environment. No app was
installed, replaced, launched, purchased or restored on that device.
No new native editorial/voice returns were found in the known handoff
locations; there is still no signed full candidate to test.

Added a diagnostic snapshot for the eventual signed build. It is inert
without an explicit operator launch argument and disabled on simulators.
In a physical-device opted-in run it first requires a verified
`AppTransaction` for this app in `.sandbox`. It then reads only the exact
full-access SKU from current entitlements and unfinished transactions.
Mixed or unverified observations return no counts. Output includes
version/build, scoped counts and a per-run HMAC for a sole entitlement;
no raw transaction ID, receipt, Apple Account, launch key or price is
logged. Nothing is transmitted by the observer; it does not call
purchase, sync, or finish, and the existing checkout and restore code
are unchanged. A snapshot proves observed post-activation state, not
that a particular call caused it.

Future **signed full TestFlight candidate only**, with a dedicated
test account: confirm the build from the channel, then use a fresh
local operator key and the device console. Keep the key local and reuse
it only for this checkout/reinstall/restore comparison. CoreDevice
argument delivery on that signed candidate is still to be verified.

```sh
QA_KEY="$(openssl rand -hex 16)"
xcrun devicectl device process launch --device "$QA_DEVICE" \
  --terminate-existing --console com.rockhammerlabs.daodejing \
  -- "--changdao-sandbox-qa=$QA_KEY"
```

Save only the `CHANGDAO_STOREKIT_QA` JSON evidence lines. Require the
correct version/build and verified sandbox before any checkout. Check
the displayed SKU/offer and test confirmation, observe locked→unlocked
after successful purchase, return the app to foreground for a snapshot
with one entitlement and zero unfinished entries, and compare its
fingerprint after the separate reinstall/restore and a repeated restore.
If an entitlement is already visible before Restore, record that as
automatic restoration and distinguish it from the explicit Restore
action. Failure to verify sandbox or launch arguments means stop, not
try a purchase on the installed older build. Do not encode the
Simulator `Transaction.latest` workaround in production.

Device build evidence: actual unsigned arm64 iOS Release archive
`.local/ChangDaoSandboxEvidenceDiagnostic-20261108-v1.xcarchive`,
`1.1.0 (7)`. The binary contains the operator flag and snapshot marker,
and is not signed; this is still an English-only diagnostic archive,
not a candidate, and no store upload was performed. The new target's
four focused Simulator tests passed (no skips) with no checkout:
`.local/ios-storekit-20261107-v1/sandbox-evidence-observer-v2.xcresult`.
The Simulator was returned to its initial shutdown state. For this
workspace use full `tuist generate --no-open` before the app test lane:
the partial `tuist generate DaodejingReader` command left its TestAction
empty even though it built the app graph.

## Restartable R2 Standard upload, not executed — 2026-11-08

Added `scripts/narration/narration_r2_upload.py` to bridge the existing
approved offline plan to the independent R2 readbacks. It rebuilds the
plan from the mounted NAS on every invocation and requires 162 exact
approved readings (324 AAC/cue objects) per added locale. It also
requires the approved source-edition and runtime identity fields used
by resource staging. The default dry run makes no network calls and
does not load credentials. For a future authorized upload, inspect
the dry-run output and pass both `--confirm-plan-sha256` and
`--confirm-target-sha256` with `--execute` and a new NAS `--receipt`
path. The target digest binds account, bucket, jurisdiction and origin;
the separate read-only credential verifies the actual custom-domain
binding before the writer can proceed.

An authenticated prefix listing and byte reads check for old versions
or conflicting objects before the first write. Missing objects use
signed, conditional S3 PutObject with `If-None-Match: *` and explicit
`STANDARD`; a concurrent create is accepted only if its bytes match.
No overwrite, delete, bucket creation, WAV upload or catalog publication
is in the tool. A timeout stops the run; rerun the same confirmed plan
after checking the failure. Credentials stay in the release environment:
`CHANGDAO_R2_ACCESS_KEY_ID`, `CHANGDAO_R2_SECRET_ACCESS_KEY` and
`CLOUDFLARE_R2_READ_TOKEN`. Offline wire verification used boto3 and
botocore `1.43.126` in an isolated environment with a stubbed HTTP
transport, not a live account. Use the same tested SDK versions for
the first real run.

After upload the receipt is still not a publication approval. Run the
existing custom-domain hash and range readback and authenticated
storage-class readback, then resource staging. The [Cloudflare R2 S3
compatibility reference](https://developers.cloudflare.com/r2/api/s3/api/)
documents atomic conditional writes and explicit Standard; the
[R2 authentication reference](https://developers.cloudflare.com/r2/api/tokens/)
documents the supported jurisdiction-specific endpoints.

On real NAS evidence all nine diagnostic packages were refused before
any network operation because no locale had a complete approved book.
The full synthetic 324-object pass/replay, stale prefix, digest conflict,
permission failure, wrong origin and racing writer were tested offline.
No real R2 write, account query, synthesis, English or pricing change.
No new reviewer findings were present in the known handoff locations.

## Batch technical QA of current recorded readings — 2026-11-08

`scripts/narration/batch_narration_qa.py` inventories the entire required
six-edition × 81-chapter × two-reading surface. An explicit NAS request
names the six current edition digests and at most one candidate per
reading, either an existing diagnostic package or a retained WAV plus
sidecar and independent timed ASR. It refuses duplicate attempts,
superseded scripts, mismatched PCM/ASR, and English. It distinguishes
missing inputs, invalid evidence, alignment follow-up and technical
package passes; the alignment report includes suspect chunk time
ranges and both expected/recognized wording for a listener. None of
these flags establish what the voice actually said or approve a cue.

Optional `--encode-root` creates only diagnostic AAC/cue packages from
exact source matches. Each is decoded and rechecked before installing
it to an immutable source-evidence digest path. The same run then
reuses/reverifies it without re-encoding. No queue, TTS, upload,
listening decision, R2 plan or approved catalog is emitted.

Real NAS replay: `qa/technical-qa-batch-pilots-20261108-v1/follow-up.json`
contains 972 rows. Of 26 explicit attempts, nine passed technical
package validation (one pre-existing and eight locally compressed
from existing WAVs), sixteen require alignment follow-up, and one
French chapter-38 Reflection is on the older script and was rejected.
The other 946 have no candidate **in this request**, not an assertion
that no other pilot exists. Replay reused all eight new diagnostic
packages. German chapter-1 Reflection still reports 12 suspect chunks
on the repaired WAV and was not packaged. The 16 follow-up readings
were not resynthesized. All existing WAVs remain untouched on NAS.

Example on the trusted machine, using the same request and a fresh
output filename:

```sh
python3 scripts/narration/batch_narration_qa.py --mount /Volumes/local \
  --storage-root "$TASK_NAS_ROOT" --core-map "$CORE_MAP" \
  --book SharedContent/editions/chapters.zh-Hans.json \
  --request "$QA_INPUT" --output "$NEW_QA_REPORT"
```

The independent editorial and regional listening handoff still has
no returned findings in the known locations. No release build,
English, price or external state changed.

## Native-review returns and six offline handoff bundles — 2026-11-08

The first real dependency is independent prose and regional listening,
not another archive. No returned review or accepted production record
was found in the task's known handoff locations. A reviewer selection
was requested separately; nothing was externally shared or ordered.

- Regenerated six bilingual review sheets from the same pinned 486
  manuscripts. The first sheets omitted the actual Reflection
  blockquotes even though the instructions asked editors to check them.
  The new sheets show the literal, safely escaped quotes on both sides.
  All six edition manifests are unchanged. Separate source-fidelity
  and local-prose responses can now be checked together: missing axes,
  uncertainty, and disagreeing judgments remain open.
- Created six regional player forms for 24 short auditions and 23
  current-script pilots. Original A–D labels and all PCM bytes are
  unchanged. A finding carries the exact region, edition, packet and
  audio digest; revisions require a timestamp and description.
  Returned findings are checked against current inventory and the
  copied audio. A preference or self-described proficiency does not
  establish approval. Portuguese regions stay separate.
- Six independent regional ZIPs contain only that region's editorial
  sheet, listener sheet, exact WAVs and a `START.html` instruction page;
  they contain no blind source key or NAS paths. Each entry was read
  back and hashed. Internal index:
  `qa/native-review-offline-bundles-20261108-v1/index.html`.

Reviewer brief: ask a Chinese-reading bilingual reviewer to assess
semantic fidelity, and a native/equivalent regional reader to assess
prose and accent (separate people are fine). Start with chapters 1, 8
and 38 and four short takes, then review all 81 chapters. Return
the exported findings JSON, quoting the passage or giving a recording
timestamp, not a blanket approval. Long-form pilots do not prove the
selected narrator's whole-book performance. The German Reflection
targeted review remains a separate open item.

Current sheets are `qa/editorial-review-handoff-20261108-v2` and
`qa/regional-voice-review-handoff-20261108-v3/listen`; voice v2 was an
internal intermediate with broken export and is superseded. Verified
all 12 emitted scripts parse; exercised the German voice page's export,
invalid timestamp/note rejection and fresh-source CLI intake using
transient synthetic findings. No fixture results were kept as reviews.
No editorial or narrator approval, new synthesis, R2, English, price
or store mutation occurred.

## Accepted-source resource staging and archive readback — 2026-11-08

`scripts/store/stage_changdao_release.py prepare` re-inventories the
Chinese source, NAS core map, all 486 manuscripts and 972 Swift speech
exports. It requires current editorial, listening and regional-accent
acceptance for all six regions and the byte-pinned delivery approval,
plan and both readbacks per region. In each delivery approval
`sourceEditionSHA256` and `runtimeSHA256` must identify the same accepted
edition and runtime, and `sourceVoice` must identify the accepted
runtime's exact voice. The delivery approval also needs
`editorialBookSHA256` from the exact source inventory for that edition.
It hashes the canonical JSON of all 81 chapter documents in chapter order,
including titles, vernacular and notes, not just what the audio reads.
Use `speechLayoutSHA256` from the same inventory for the ordered Swift
segments of all 162 readings. The R2 planner recomputes this identity
from the cues; unchanged narration words with stale sentence grouping
are not uploadable. Use these values only after the exact edition is
accepted; inventory does not decide quality or generate approvals.

On the trusted release machine, after those records exist:

```sh
python3 scripts/store/stage_changdao_release.py prepare \
  --storage-root /Volumes/local --core-map "$CORE_MAP" \
  --acceptance "$RENDER_ACCEPTANCE" --runtime-root "$RUNTIME_ROOT" \
  --evidence-dir "$CHANGDAO_RELEASE_EVIDENCE_DIR" \
  --content-version "$CONTENT_VERSION" --output ".local/$CHANGDAO_RELEASE_STAGE"
```

The output must be a fresh directory. It contains one combined content
manifest, six chapter books, six app-root catalog JSON files and a local
receipt. No WAV, AAC, approval file or R2 access credential is bundled.
English chapters/model still use the original build inputs. Set
`CHANGDAO_RELEASE_STAGE` to just the new directory name and
`CHANGDAO_RELEASE_EVIDENCE_DIR` to the trusted receipts directory. The
Chang Dao release lane now rejects an unverified stage before signing
or Apple authentication, then checks the same 13 resource files byte for
byte in the exported IPA, the unchanged English inputs, and the prior
coverage/receipt contract. The beta lane does this too when a stage is
explicitly supplied; without one it remains diagnostic. After uploading
the complete candidate, use that same build for TestFlight/device
acceptance and App Review selection. Do not substitute an unverified
rebuild. Hosted CI still requires a trusted input handoff; no credentials
or receipt transport were added.

Verified: 39 store-tool tests; seven offline Fastlane cases. On actual
NAS input, fresh inventory found 486 manuscripts/972 readings and
staging refused the missing regional acceptances before writing
anything. Separately Tuist and Xcode built an **unsigned synthetic**
iPhone archive. Read back all six chapter books and six app-root
catalogs, the single combined manifest, original English bytes, and
all fixture receipt links; the normal English-only project graph was
then restored and the synthetic stage removed. Evidence:
`.local/changdao-stage-fixture-yhz_ex3_`. This is a packaging proof,
not a candidate or an approval. No production stage, signing, upload,
purchase, R2 or pricing mutation.

## Full Chang Dao iOS upload gate — 2026-11-08

The `DaodejingReader` Fastlane `release` lane requires a trusted receipt
directory before Apple authentication. Before calling the App Store
uploader it validates the exact exported IPA, then passes that same
path explicitly. Other schemes and the diagnostic TestFlight lane
retain their existing behavior. A diagnostic TestFlight build is not
the candidate to select for review.

The gate opens the actual app bundle and requires en-US plus de-DE,
es-ES, fr-FR, it-IT, pt-BR and pt-PT, each with 81 distinct chapter IDs
and matching content manifest digest. It checks the English on-device
delivery contract is still present and rejects an extra English recorded
catalog. For the six new editions, it checks the 972 reading identities
against the bundle's Text and Reflection speech hashes, including quote
prefixes, and cross-checks 1,944 audio/cue objects and resume ranges
against supplied approvals, plans and R2 Standard readbacks.

Operator input: on the trusted release machine set
`CHANGDAO_RELEASE_EVIDENCE_DIR` to a directory containing
`<locale>/{approval,plan,transport,storage}.json` for each of the six
added locales. Supply the existing, byte-identical decision file hashed
in its offline plan, the original plan, the custom-domain transport
report and the authenticated storage report. These are unbundled
operator inputs, not fixtures, credentials or public marketing files.
The hosted workflow does not yet stage them; it will fail closed until a
trusted handoff is configured, or the lane can be run on the trusted
machine. The gate does not authenticate a reviewer, re-query R2, or
promote a catalog. A passing offline check is not TestFlight or public
release evidence.

Verified: 37 store-tool tests; Ruby syntax and offline lane stubs for
absent receipts, coverage failure, upload path identity, the diagnostic
lane and another scheme. The real unsigned iPhone `1.1.0 (7)` archive
failed on the six missing editions. Separately read the current 486
NAS manuscript inputs against their pins and matched all 972
inventoried Swift speech hashes without staging draft text in the app.
The supplied production preflight still reports 0 renderable, 0 reusable
and 972 blocked. German chapter 1 Reflection remains diagnostic.

Next release-critical dependency: obtain evidence of editorial and
regional narrator acceptance, finish local renders and word-cue review,
then upload and read back eligible audio/cues. Only then stage the full
signed candidate for TestFlight/device verification and store submission.
No new store build, R2 object, English asset or price change this pass.

## German chapter 1 Reflection — remaining-difference recheck

Revalidated the 19 flagged v8 chunks against the exact NAS WAV, both
transcripts and the retained pre-repair PCM. All 18 flagged chunks before
45 are byte-identical to v7. The same unchanged suffix in 45 was
recognized differently; this is evidence of recognizer instability, not
evidence that the proper name is correctly pronounced. The earlier
verified `man es` repair remains intact.

Inspected localized spectrograms from the current WAV, existing Piper
controls, same-narrator occurrences and existing Ming donor; exported
six verified, sample-exact snippets for focused listening. The `Nichtsein`
donor at 20 has stronger evidence than the current take, but the
current take remains indeterminate; `Seidenhandschriften` and the
`you/yu` pair also remain open. No newly confirmed defect to resynthesize.
The queue remains idle. No approved chapter/cues, R2 write or English change.
Evidence: NAS `qa/de-automated-acceptance-v1/chapter01-reflection-acoustic-review-v9/focused/REVIEW.md`.

## German chapter 1 Reflection — sentence-only repair and full recheck

- Rechecked the 19 flagged zero-based segments against the same pinned NAS
  source and both transcripts. Do not rerender one-engine differences like
  `benennt/benannt` (9) or `Becher/Bächel` (41) on ASR alone. Pinyin and
  proper-name pronunciation are not established by a spelling alias.
- Offline CPU acoustic check `39417bf71aea` varied the clip boundaries:
  `Seidenhandschriften/Seitenhandschriften` (7) still failed both controls.
  For `Nichtsein/Nichts` (20), the existing replacement supported the
  intended term in the calibrated window (+10.27 nats), while the chapter
  take remained indeterminate (-0.08 nats); other new windows failed
  calibration. The known contrast at 40 reproduced. Neither 7 nor 20 was
  rerendered or substituted. The `you/yu` contrast (15, 25) still needs
  pinyin listening rather than German spelling-based validation.
- The confirmed contraction at 45 was fixed in a new diagnostic WAV by
  reusing only the first sentence from the already-rendered local Ming
  take `0aaed02745ab`. Joined in near silence, verified byte-for-byte that
  the preceding 45 segments and last two sentences retain the original
  PCM, and read back 479.66 seconds with no clipping. No additional
  synthesis job was admitted.
- Fresh full-chapter timed (`f91fdec7ed91`) and blind (`d94e5be87632`)
  runs both recovered `man es`. Both blind controls passed and the blind
  results for segments 0–44 were unchanged. The same unchanged PCM for
  `Laozi` was transcribed differently by the blind engine after the join
  (`laut sie` → `lacy`), showing recognizer instability, not an audio change.
  Still 27/46 exact blind segments, and the word-level cue check still
  rejects full coverage. No timeline was approved.

NAS evidence: `qa/de-automated-acceptance-v1/chapter01-ming-reflection-sentence45-v8`
contains the new WAV, sidecar, assembly manifest, exact-PCM ending preview,
and full comparison report. The original remains unchanged on NAS.
No R2 upload or English change. The queue returned to idle.

## Unsigned iPhone archive and distribution version guard — 2026-11-08

Xcode 27.1 (27A9275) archived the generic iOS device Release build with
signing disabled and explicit diagnostic version `1.1.0 (7)`. This version
was used to prove overrides and is not a reservation in App Store Connect.
Read back `com.rockhammerlabs.daodejing`, iPhone device family only,
iOS 17 minimum, and all ten binaries as device iOS arm64. The uncompressed
app file total is 50,048,552 bytes, not an App Store download measurement.
Verified four embedded privacy manifests match their sources; no model
payload, recorded narration WAV/M4A, test fixture, approved narration
catalog, provisioning profile or credential was found. The embedded
reader manifest still selects only en-US; all 81 English chapters and
the English model delivery manifest matched the current pinned files.
The Chinese editorial resource remains bundled but is not selectable.
No new language was represented as available.

The previous Fastlane path only supplied a build number and would inherit
the workspace's old marketing version. Beta/release now validate an
explicit `APP_VERSION` before any Apple connection, pass both version
and build to Xcode, and verify the **exported IPA's** main app plist
against bundle ID/version/build before upload. Workflow dispatch requires
the version and tag-triggered jobs derive it from the correct lane's tag.
The release lane supplies the same version to App Store Connect upload;
review submission remains manual. No actual lane was dispatched.

Verification: 29 store-tool tests, Ruby syntax, offline execution of the
workflow's version step for valid and invalid inputs, a stubbed Fastlane
lane refusing missing versions and wrong artifact IDs, and actual archive
identity positive/negative checks. NAS archive log and packaging evidence:
`qa/ios-unsigned-device-archive-20261108-v1`. Local archive:
`.local/ChangDaoReleaseDiagnostic-20261108-v1.xcarchive`.

This proves local device compilation/packaging, not distribution signing,
privacy compliance of every native library, a production multilingual
package or TestFlight. Independent text and narration approval, complete
delivery, an authorized version/build read-back and a signed channel
candidate are still required. No App Store, English, R2 or device state
changed.

## Authenticated R2 Standard evidence — 2026-11-08

Added `scripts/narration/narration_r2_storage_readback.py` as the second,
read-only delivery check. It rebuilds the exact approved local plan and
requires a complete public byte/range read-back for the same plan hash
and origin before issuing any authenticated read. The explicit account,
bucket and jurisdiction are operator inputs, not inherited from English
model delivery. It accepts only a new NAS evidence output.

The fixed Cloudflare HTTPS management endpoint confirms the exact public
domain is enabled with active ownership and SSL on the selected bucket.
It then enumerates only the exact immutable narration version prefix
to its terminal page. All 324 keys, lengths, media types, raw bucket
ETags vs quoted HTTP ETags, and explicit Standard classes must match.
Absent class metadata, missing or extra objects, stale public report,
wrong binding, repeated cursor and ambiguous terminal page fail closed.
ETags bind the storage observation to public transport; they do not
replace the prior independent SHA-256 digest checks.

See Cloudflare's [List Objects](https://developers.cloudflare.com/api/resources/r2/subresources/buckets/subresources/objects/methods/list/)
and [Get Custom Domain Settings](https://developers.cloudflare.com/api/resources/r2/subresources/buckets/subresources/domains/subresources/custom/methods/get/)
for the response contract. The future live invocation requires a
read-only `CLOUDFLARE_R2_READ_TOKEN` supplied by the operator's environment.
It is sent only to the fixed management origin and is never written in
evidence, arguments, repository, app or public CDN requests. Example
after all approved assets are uploaded and publicly read back:

```sh
python3 scripts/narration/narration_r2_storage_readback.py \
  --mount /Volumes/local --request /Volumes/local/.../approved-edition-request.json \
  --transport-report /Volumes/local/.../custom-domain-readback.json \
  --confirm-edition 'locale/contentVersion' --confirm-origin 'https://approved-origin.example' \
  --account "$CLOUDFLARE_ACCOUNT_ID" --bucket "$APPROVED_NARRATION_BUCKET" \
  --output /Volumes/local/.../new-r2-standard-readback.json
```

The full synthetic edition verified 324 objects across four listing
pages with a separate domain read; wrong class, missing/duplicate rows,
wrong domain, stale ETag and pagination faults were rejected.
No authenticated production request, token use, upload, catalog
activation or English change occurred. The report keeps `readyForApp`
false; real delivery, independently accepted content/voices and signed
channel/device evidence are still required.

## Narration delivery read-back — 2026-11-08

Added a read-only custom-domain verifier for an already approved recorded
edition. It reconstructs the exact 162-reading plan from the local approval
and packaged assets, checks all 324 objects before network access, and
requires explicit locale/version and custom HTTPS origin confirmation.
It does not accept a single diagnostic package in place of the book.

After the approved objects are actually present, the verifier checks HEAD,
strong ETag, media type and length, then fetches every manifest range and
verifies both the chunk SHA-256 and the full SHA-256 reconstructed from
all chunks. A second request starts inside the largest chunk to check
the resumable suffix independently. Redirects, changed validators,
transformed bodies, malformed ranges, and wrong digests fail closed.
The same scheme applies to AAC and JSON timelines. It never uploads,
writes a catalog, or promotes an edition.

```sh
python3 scripts/narration/narration_r2_readback.py \
  --mount /Volumes/local --request /Volumes/local/.../approved-edition-request.json \
  --confirm-edition 'locale/contentVersion' --confirm-origin 'https://approved-origin.example' \
  --output /Volumes/local/.../new-custom-domain-readback.json
```

Tests exercised a complete 324-object synthetic manifest (972 simulated
HEAD/range/suffix reads) and HTTP loopback rejection of incorrect
responses. No live HTTPS/R2 requests or writes were made. The report
intentionally keeps `storageClassVerified` and `readyForApp` false;
HTTP delivery cannot certify the R2 Standard class, which needs
authenticated bucket metadata. Actual R2 publication/read-back, catalog
promotion, and device acceptance still require the full approved book.
No change to English, manuscript approvals or the compute queue.

## Six-region voice review handoff — 2026-11-08

The offline listening index is
`qa/regional-voice-review-handoff-20261108-v1/listen/index.html` on the
task NAS. Each of the six regions has four same-script local Qwen short
takes with randomized A–D labels. The separate `source-key.json` binds
the labels, WAV hashes, audition metadata and current edition identities.
The short audition does not approve a voice or an accent. Portuguese
regions must be reviewed independently. No audio was sent externally.

The long-form section is deliberately separate: 23 existing diagnostic
recordings match the current spoken scripts and timed-source provenance.
Of the original 37, 13 are excluded because the spoken script differs
from the current one, and the known truncated French chapter-1 Reflection
take is excluded in favor of retaining only the later diagnostic take.
The 23 are not a four-voice long-form comparison. Eight mechanically
pass the current exact-cue check; the other 15 still have unresolved
alignment differences. No chapter-38 Reflection from that pilot set
matches the current spoken script after the approved variant note.

Verified every one of the 47 player links and all copied WAV SHA-256
digests; source bytes are unchanged. The spoken text and cue result
were independently checked against each current script. A listener should
return regional accent and pacing findings by locale, A–D label or
chapter/mode, timestamp, and heard wording; use uncertain when the
region or pinyin is outside their expertise. Existing German Reflection
segment triage is a separate packet and is not resolved by this one.

No new synthesis, narrator approval, package publication, English, R2,
price or store change. Full-scope production still needs version-bound
independent prose approval and perceptual/regional acceptance of the
chosen exact voice/runtime in every region, then complete current-script
rendering, word cues, delivery and iOS channel acceptance.

## Six-edition editorial handoff — 2026-11-08

Generated an offline, bilingual review sheet for each of de-DE, fr-FR,
es-ES, it-IT, pt-PT and pt-BR. The shared NAS entry is
`qa/editorial-review-handoff-20261108-v1/index.html`. Each sheet presents
all 81 chapter IDs, with the current Chinese source and the region's
Text, Meaning, Reflection and Notes side by side. It starts with no
findings. Suggested pilot order is 1, 8 and 38 before the full edition.
An editor can independently mark semantic fidelity and local prose, note
the exact passage, and export JSON to return or resume later. Editors
without both language competencies leave the other axis unreviewed.
No form data is transmitted or automatically saved.

The generator reuses the current full source inventory and rereads the
exact manuscript bytes, binding each form to the current Chinese book,
edition and all 81 manuscript hashes. The return checker revalidates
current sources, rejects stale or wrong-edition responses and duplicate
or missing chapter rows, and distinguishes unfinished reviews from
completed reviews with actionable findings. It never emits an
`editorial` approval or promotes audio. The independent reviewer decision
and the separate voice/locale gates remain required before rendering.

To validate a returned file from this checkpoint:

```sh
ROOT=/Volumes/local/agents/changdao-multilingual-20261105
python3 scripts/narration/editorial_review_handoff.py check \
  --book SharedContent/editions/chapters.zh-Hans.json \
  --core-map "$ROOT/qa/de-automated-acceptance-v1/core-file-map-with-source-history.json" \
  --storage-mount /Volumes/local --storage-root "$ROOT" \
  --response /absolute/path/to/returned-findings.json
```

Checked six real pages for all 486 chapter IDs, both source/local columns,
and absence of approvals. Exercised the generated script's export/resume
and rejection paths offline; a fresh-source CLI check of the untouched
German form reported 0 reviewed and all 81 chapters requiring follow-up.
All 239 narration tests passed. No test findings were kept as editorial
evidence. No manuscript, narration, English, R2, price or store state
changed. Next: collect the chapter-specific findings and German listening
decisions, revise only supported issues, and pin the independent approvals
to the exact final versions rather than the current drafts.

## StoreKitTest matched lookup control — 2026-11-08

Rebuilt the standalone Simulator-only test harness. Both matched arms use
`Product.purchase()`, require the verified `.xcode` checkout to match the
sole provider transaction, then require `Transaction.latest` to return the
same verified product, ID, original ID and purchase date. They differ only
in which value receives the single checkout `finish()`. The read-only
updates observer is unchanged. No retry or relaxed assertion was used.

| Variant | Outcome | Matching unfinished at 0 / 200 / 1,200 ms |
| --- | --- | --- |
| Reread, then finish the original purchase result | 2/2 passed, in opposite pair order | 0 / 0 / 0 |
| Reread, then finish the newly fetched value | 2/2 passed, in opposite pair order | 0 / 0 / 0 |
| No reread, then finish the original result | 0/1 eligible passed | 1 / 1 / 1 |

An additional no-reread launch stopped at the independent local routing
probe, **before checkout**. It is not a finish result. All six launches
used one ad-hoc build on the dedicated iOS 27.1 (24A94425) simulator.
The xctestrun, fixture, test and host binary hashes, and source pins were
verified unchanged. NAS evidence:
`qa/ios-storekit-20261107-v1/minimal-native-host-20261108-v3`.

Replacing the transaction value is not necessary for completion in these
runs; the additional read or its scheduling is associated with the
observed local success. The experiment does not distinguish a local
read side effect from timing, nor show a problem in the store. Preserve
the strict local diagnostic; do not add an unproven production read or
retry. The release-significant next evidence is from the actual signed
TestFlight build on physical hardware: identified sandbox SKU and
transaction, entitlement delivery, completion, and one existing
entitlement after reinstall/restore with a dedicated test account.

Production StoreModel, app source and local product fixture hashes
matched the previous app-host runs. No real account, purchase, upload,
release, English or R2 state changed.

## Standalone StoreKitTest finish control — 2026-11-08

Built [the simulator-only reproduction](../scripts/store/storekit-minimal/README.md)
with Xcode 27.1 (27A9275), ad-hoc signing, and a separate inert bundle/SKUs.
The host is a blank SwiftUI window; dependency inspection verified no Chang
Dao modules. XCTest uses an observer that drains but never finishes updates.
The only checkout finisher is the single explicit `Transaction.finish()`.
Verified local routing using a disposable `.xcode` consumable, checked the
exact local non-consumable SKU and $5.99 catalog, and matched the verified
checkout transaction to the sole provider record before finishing it.

| Transaction path | iOS 27.1 (24A94425), 2 launches per path | Matching unfinished count at 0 / 200 / 1,200 ms |
| --- | --- | --- |
| `SKTestSession.buyProduct` → verified `Transaction.latest` → finish | 2/2 passed | 0 / 0 / 0 |
| `Product.purchase` → its verified returned transaction → finish | 0/2 passed | 1 / 1 / 1 |

Reversed launch order; the result did not change. The xctestrun, host binary,
test binary, and packaged fixture hashes stayed identical. An initial
no-observer run reached the native purchase call but did not return; that run
was stopped and is not a finish result. The second build uses a read-only
observer and bounded Xcode test execution. Raw logs, xcresult summaries, and
binary pins are in NAS `qa/ios-storekit-20261107-v1/minimal-native-host-20261108-v2`.

The finish symptom reproduces without the Chang Dao binary. An injected
transaction is not a substitute for testing the actual purchase API. This
contrast changes both the purchase origin and where the transaction object
comes from, so the specific StoreKitTest cause is still open. A next local
control is `Product.purchase` with the same verified ID fetched from
`Transaction.latest` before the **only** finish, not a production retry.
The signed candidate still needs its real TestFlight sandbox checkout and
restore read-back. No production source, account, store, audio, price, or
R2 change was made.

## StoreKit direct finish with and without ReaderRoot — 2026-11-08

Ran the single direct StoreKit checkout test twice per arm, alternating normal
and isolated host on the task-only iOS 27.1 (24A94425) simulator. The ad-hoc
`com.rockhammerlabs.daodejing` 1.0.0 (5) binary/resources, tested source pins,
fixture, and invocation settings except the host isolation flag were verified
identical. The isolated logs show ReaderRoot was not mounted. Neither arm uses
StoreModel to execute checkout or finish the returned transaction.

| Arm | Runs | Result |
| --- | --- | --- |
| Normal app host | `direct-control-regular-host-ios271-v2`, `-v3` | 0/2 strict completion passes |
| ReaderRoot not mounted | `direct-control-isolated-host-ios271-v2`, `-v3` | 0/2 strict completion passes |

All four reached the assertion after proving the exact $5.99 **local** SKU,
verified `.xcode` checkout, matching provider transaction ID, and awaiting
`Transaction.finish()`. At 0, 200 and 1,200 ms each showed one unfinished
transaction, still matching the one active provider record. No checkout or
identity precondition failed. Per-arm logs, xcresult summaries and invocation
pins are retained in NAS `qa/ios-storekit-20261107-v1`.

The symptom does not require ReaderRoot's listener or StoreModel's purchase
implementation. The other app-host components and the local StoreKit fixture
still ran, so this is not proof of an OS bug or a live-store defect. The earlier
combined-suite passes remain valid observations for those runs but do not
override this result. Keep the strict assertion; do not add a production retry,
change the price, or treat unlock/restore as evidence of finish. A standalone
minimal StoreKitTest host would narrow the local cause further. Once a signed
multilingual candidate exists, verify its real TestFlight sandbox checkout,
delivery, completion, and restore separately on iPhone.

No production purchase or app source was changed, no account was used, and no
TestFlight, R2, audio, English or release action was performed.

## Full-release restart checkpoint — 2026-11-08

Scope is the complete iOS update: existing on-device English unchanged,
plus German, French, Spanish, Italian, European Portuguese and Brazilian
Portuguese, followed by Android parity. The original permanent unlock and
shared five canonical chapters remain the commercial contract.

| Release gate | Read-back and next required evidence |
| --- | --- |
| Identity and public baseline | [US App Store](https://apps.apple.com/us/app/tao-te-ching-chang-dao/id6801332005) lists English-only 1.0.1 and a $2.99 Unlock Full Book IAP. Connected physical iPhone read-back found `com.rockhammerlabs.daodejing` 1.0.1 (6); that query did not establish its installer or purchase environment. The active worktree defaults are 1.0.0 (5). Need an explicit newer version/build, signed archive identity/hash, upload processing, and installation read-back. No new archive or upload this pass. |
| Source, native prose, and narrator | Fresh NAS preflight binds the current Chinese source and all 486 manuscripts / 972 Text+Reflection scripts. Six edition approval records are absent from the supplied inputs, with 0 renderable, 0 reusable and 972 blocked; chapter 38 no longer shows a pending source choice. Need independent native/semantic prose and exact-voice regional listening evidence before production rendering. |
| Audio and highlighter | The German chapter-1 Reflection is still diagnostic. The new offline blind review contains all 19 flagged segments and 21 exact PCM clips; segments 20 and 45 have randomized A/B takes. Other locales' pilots do not constitute approved catalogs. After editorial/voice acceptance, render locally, then independently verify audio and word cues for each reading. Publish only eligible compressed/audio+cue files to R2 Standard and read back hashes and byte ranges; source WAVs remain on NAS. |
| iOS purchase, download, and accessibility | The prior normal-host StoreKit unfinished assertion remains unresolved. Reverify exact SKU, verified transactions, completion and non-duplicating restore. Then use the same signed TestFlight build on physical hardware for free/paid entitlement, restore, consent/decline, Wi-Fi/cellular resume, interrupted audio, offline reuse, word highlight, and localized accessibility. Connected hardware alone is not an acceptance result. |
| Listing and distribution | Local draft field validation passes. Eight store localizations/48 caption plans are not reviewed live metadata or final-device screenshots. Need localized copy and real captures, available name/markets (excluding mainland China), privacy/support/review notes, and confirmed build selection. Submit, verify approval and public availability separately. Apply $5.99 US reference price only after the multilingual version is publicly available; verify actual localized prices and preserve existing buyers. |
| Android | Starts after the verified iOS baseline. Needs Android feature/asset/UX parity, signed production AAB, real Play-channel billing/restore and playback acceptance, then separate review and public read-back. |

Listening packet: `qa/de-automated-acceptance-v1/chapter01-reflection-blind-review-v1/listen/index.html`
under the existing NAS root. The separately stored `source-key.json` binds
every take to the source WAV digest, exact frame bounds and PCM digest.
Use the player page without the key and return what was actually heard,
especially the German word contrasts and pinyin. This packet cannot approve
a narrator, splice a take, create a timeline or upload assets.

Verification: two red-to-green packet tests, full narration suite 236
passing, and all 21 real player references/WAV and PCM digests read back.
Fresh inventory evidence is
`qa/production-preflight-v1/readiness-goal-resumed-20261108.json`
(`c3534546d84be33c3a97303b817b956801d8b5a2daf532b9a828092e24ef634f`).
No synthesis, production queue admission, English change, R2 write,
purchase or store mutation was made.

## German Reflection difference triage — 2026-11-08

Reviewed the 19 differences from the two independent transcripts of the
479.26-second chapter-1 candidate. Segment numbers below are zero-based.
An ASR substitution, including one shared by both recognizers, is not by
itself a verified misreading.

| Segments | Evidence and disposition |
| --- | --- |
| 8, 23, 24, 33, 40 | Differences are confined to Chinese names or romanized terms. Do not rerender on spelling alone; pronunciation of the names/terms is still open. At 40, the exact PCM matches the previously calibrated `Nichtsein lesen` hyphen take (+15.09 nats), so that term is not reopened. |
| 1, 2, 6, 9, 16, 18, 19, 34, 41 | At least one ordinary German word or inflection differs, but the two engines do not agree on that change. Keep the recordings until there is independent evidence of a misreading. |
| 7 | `Seidenhandschriften` vs. `Seitenhandschriften` could change the meaning. The timed and blind engines disagree; the localized acoustic controls failed, as did the earlier whole-segment controls. No rerender. |
| 15, 25 | Both engines write the German-context pinyin `you` as `yu`. At 25 both spell the two different intended words alike. Requires pinyin-specific listening or acoustic evidence; German transcription alone cannot settle it. Segment 15 also has a one-engine disagreement around Wang Bi. |
| 20 | Both full-chapter engines transcribe `Nichts` for `Nichtsein`. The localized contrast calibrated (+1.28/-32.31 nats); the current recording is indeterminate (-0.28), not confirmed wrong. The existing v6 take supports the intended phrase (+12.11, both ASRs also agree), but has a separate blind `spätere` mismatch. No rerender or substitution. |
| 45 | Both engines hear the contraction `man's` on the current audio and the full `man es` on the existing v6 take. The localized waveform/formant comparison also supports reduction: a continuous final nasal-to-frication transition rather than the distinct voiced interval in the full-form take. This is a script/timing issue, not a change of meaning. Only this segment was rerendered. |

Timed anchor extraction from existing NAS controls completed
(`19f03c69631f`). The scoped acoustic request
`chapter01-ming-selective-contrast-v7-request.json` uses existing audio
only, adds localized positive/negative windows at 7 and 20, compares
the prior v6 take at 20, and repeats the known contrast at 40 as a
check. The original ±1 nat margin remains unchanged. The local data
volume briefly crossed the 15 GiB reserve; after verifying 22 GiB free
and healthy telemetry, resumed the same job `0b07a6b6669c`. It completed
without a duplicate or guard change.

Only segment 45 was resynthesized locally with the pinned Ming narrator,
exact original text and existing sentence grouping/name input overlay,
changing the seed from 87 to 187 (`0aaed02745ab`). Timed Whisper
(`d4d7e05aa753`) and blind Qwen (`f0a05b80f409`) now both transcribe
the full `man es`. The new take has no clipping and both blind controls
passed. The sole remaining difference is the proper name `Laozi`,
rendered `Laut sie` and `Lautzi` by the recognizers. That does not
establish a real name mispronunciation, but neither transcript meets
the full-segment gate. The diagnostic
`chapter01-ming-ch45-selective-v7-review.json` selected zero splices.

No chapter splice, approved timeline, R2 upload, or English change
was made. Original and candidate WAVs remain on NAS.

## German Reflection repair batch evaluated — 2026-11-08

- With explicit user confirmation, resumed the isolated Chang Dao queue
  with its 24 GiB memory guard unchanged. All 22 already-queued Ming
  chapter-1 Reflection render jobs completed, without duplicate admission.
  Verified that all 22 original WAVs still exist under the task NAS root.
  The worker is idle in manual mode with no active protection latch.
- Ran timed Whisper (`336ae3820ad3`) and blind Qwen ASR
  (`9c4eb25418b5`) on the same WAVs. The automatic splice gate selected
  zero-based indices 12, 14 and 44 without clipping. In the heading at
  index 12 both engines render `Nichtsein und Sein` as `Nicht sein und
  sein`; the normalized match does not establish native listening approval.
- The diagnostic assembly keeps the same script and all 46 segment
  boundaries in the same order. The PCM of the 43 untouched segments is
  byte-identical. The new WAV is 479.26 seconds, with no clipping.
- Fresh whole-chapter timed (`1ff3e073a2b2`) and blind (`4dda107d6c2c`)
  audits verified the rebuilt WAV. Both blind controls passed; exact
  blind matches rose from 24/46 to 27/46 and timed alignment failures
  fell from 13 to 12. Full timed coverage is still false. The remaining
  differences include Chinese proper names/terms and ordinary German
  words; ASR disagreement alone does not establish a mispronunciation.
- The NAS QA directory retains `chapter01-ming-broad-repair-review.json`,
  `chapter01-ming-broad-repairs-full-second-report.json` and the diagnostic
  assembly. No approved word timeline or compressed deliverable was
  produced for this chapter, no R2 upload was performed, and English
  was not changed.

## Local StoreKit host isolation checkpoint — 2026-11-08

The German repair queue remains paused with 22 queued and zero running jobs.
This parallel checkpoint used only the task-owned iOS 27.1 Simulator
`E1E6D873-89C5-4CCF-B09E-D2A9CDDB50D4`, local StoreKitTest, and the
ad-hoc-signed development 1.0.0 (5) build of
`com.rockhammerlabs.daodejing`. No queue, English delivery, R2, live price,
account, or App Store state changed.

The direct StoreKit test bypasses the test's StoreModel call path, but an
ordinary hosted test still mounts ReaderRoot and its own transaction
listener. Added a debug Simulator/XCTest-only explicit isolation flag and
recorded whether the ordinary reader root was mounted. All SKU, fixture
price, verified Xcode routing, restore-uniqueness and strict unfinished
checks remain in both arms. Re-read the signed app hashes and fixture
hashes: each comparison used identical inputs apart from host isolation.

| Pair | Isolated host | Ordinary host |
| --- | --- | --- |
| Same first build | 10 passed, purchase completion failed | 9 passed, purchase and restore-setup completion failed |
| Same second build, with read-only checkout checkpoints | 11 passed | 10 passed, restore-setup completion failed |

In both second-build runs the tested purchase had zero unfinished
transactions immediately after checkout, after a fresh StoreModel refresh,
and after reading StoreKit's latest transaction. The ordinary host still
showed a matching unfinished transaction in the separate restore setup.
One all-green isolated run is real but not reproducible evidence of a fix:
the first isolated run failed, and the normal host is still red. Neither
the additional observer reads nor host concurrency is established as the
cause. No production StoreModel workaround, timing waiver, or real purchase
was made.

Evidence: `qa/ios-storekit-20261107-v1/{isolated-host,regular-host}-ios271-v1`
and `{isolated-host,regular-host}-checkpoints-ios271-v1` under the existing
Chang Dao NAS root, with invocation hashes, xcresult summaries, and logs.
Local normal-host acceptance, TestFlight and physical-device acceptance
remain open.

## Offline R2 handoff preflight — 2026-11-08

The isolated queue still has 22 queued German repair jobs, no active job,
and is explicitly paused. No mode change or duplicate enqueue was made.

- Added `scripts/narration/narration_r2_preflight.py` as a local-only
  check for the existing recorded-edition contract. It re-reads the exact
  NAS source WAV, sidecar, independent timed transcript and Swift app
  script; rederives the UTF-16 word cues; rehashes the AAC, JSON and resume
  chunks; and checks the AAC stream and duration with ffprobe.
- Replayed the new check against the real Serena German chapter-1 Text
  package. All technical checks pass, but its package status remains
  diagnostic and `readyForApp` remains false. Passing just that package as
  a book is rejected before any object plan is emitted.
- A complete offline plan requires 81 Text and 81 Reflection readings for
  one added locale, one matching local model/narrator, and a separate
  existing content/listening decision pinned to the exact package audits.
  English is excluded. A valid plan uses content-addressed keys for
  the compressed objects and R2 Standard. It does not invent an approval,
  authenticate a reviewer, access R2, or make an approved catalog.
- The plan's catalog status is `pending-r2-readback`. A Swift contract
  test verified that even a complete catalog with that status cannot
  enable an edition. Later publication still requires actual R2 object
  existence/storage-class, digest and range readback, and an approved
  build and store gate. No cloud objects, English assets or store state
  were changed.

## German chapter repair batch queued — 2026-11-08

- Read the current assembled Ming chapter and its full blind audit. All 22
  blind-flagged chunks are in one new same-narrator batch under
  `Chang Dao DE acceptance v6 · Ming broad repair ·` (first job
  `e5d1c4e1eedd`, last `9182fe2488e4`). The guarded provider
  `changdao-de-ming-chapter-repair-24gib-v3` applies sentence grouping and,
  where exact anchors exist, orthographic render-only `Nicht-Sein` or
  `Lao-zi`/`Lao-zis` variants. Those are candidates, not accepted
  pronunciations. The manuscript, narrator, and app cue text are untouched.
- The isolated queue changed from manual to paused after admission. The
  worker is alive, the protection latch is clear, and all 22 jobs are queued
  with zero running. No new WAV was generated. The cause of the mode change
  is unverified. Do not start or change queue mode without the user's
  confirmation, and do not enqueue duplicates.
- `review_chapter_repairs.py` validates the intended chunk set, original
  script, narrator, both blind/timed audio hashes and frame ranges, control
  outcomes, and absence of clipping. It produces a diagnostic splice plan
  only for the intersection of both checks. A replay against the three
  existing chunk-40 variants produced a report with zero selections and no
  splice plan, retaining the unresolved proper name. The assembler can
  preserve original chapter indices even when the individual repair was
  generated in shorter sentences.
- After explicit queue resumption, wait for the 22 existing jobs to finish.
  Use the exact title prefix and count 22 with `prepare_audio_audit.py`,
  then submit the same NAS WAVs to the blind recognizer with its two
  controls. Review the same-source evidence with
  `review_chapter_repairs.py`. Any selected splice still requires fresh
  whole-chapter audit and the separate release/listening gates.

No new audio or cue assets were accepted, and no English, R2 or store
state was changed.

## German acoustic CTC and a verified term repair — 2026-11-08

- Downloaded the [German Wav2Vec2 CTC checkpoint](https://huggingface.co/facebook/wav2vec2-large-xlsr-53-german/tree/97e1c5b2b100529bbbd80d32c5b6862116beffab)
  into the task NAS model directory. The weight SHA-256
  `5948c2eb7b6978e2a4988039ab2e0132a23c06b4dabef890dd576d4e16cf22e7`
  and configuration/vocabulary blobs match the immutable revision. It runs
  locally on CPU with restricted weight-only loading and the existing 24 GiB
  queue guard. No audio or manuscript was included in the public metadata
  lookup. The CTC decoder uses no language model and retains word spaces.
- The three locked contrasts were repeated on the identical PCM
  (`1568610cd4b3`), with the unchanged ±1 nat gate. Chunk 7 and 20 failed
  calibration; their candidate results remain unavailable. Chunk 40
  calibrated at +11.67/-9.77 nats for the positive/negative controls. It
  supported the source `Nichtsein lesen` for Serena (+11.32), but the
  alternative `nichts einlesen` for the Ming baseline (-3.82) and the
  first Ming sentence repair (-3.06). This resolves the tested term on
  those exact recordings, not the remaining words or narration quality.
- Synthesized three scoped Ming render-input overlays at the same seed:
  hyphen, pause, and hyphen plus pause. The locked app manuscript, cue text,
  voice and default configuration were unchanged. On the identical
  controls and all three WAVs (`1f51788256c0`), hyphen scored +15.09 nats
  and hyphen plus pause +11.76; both independent ASRs also transcribed
  the intended phrase in those two variants. The pause-only variant was
  rejected by the blind/timed word evidence even though its term-only CTC
  result was positive. All judgments are bound to the precise audio bytes.
- The hyphen-only take was assembled into
  `chapter01-ming-reflection-ch40-hyphen/audio.wav` on NAS, preserving
  the other 45 chunks byte for byte. The fresh timed audit (`88e460923d97`)
  found no clipping. Chunk 40 now differs only on the proper name
  `Laozis`, and the full reading still has 13 timed coverage failures.
  The full blind audit (`7cfb8e5513c6`) completed on the new PCM, with both
  controls passing and 24/46 exact chunks. Chunk 40's only remaining blind
  difference is also the proper name. The assembled WAV is diagnostic only;
  it has not passed the full-text or publication gate. All 223 narration
  tests passed.

Serena Text remains unchanged. No R2 upload, English change, or App Store build.

## German native-voice and contrast controls — 2026-11-08

- Installed Piper 1.8.0 and Thorsten high in the ignored, task-local
  `.local/piper-de-audition` directory. The voice snapshot is
  `e7229f7d33a10e145e109b886d661984201ac3c4`. The ONNX SHA-256
  `9df1c43c61149ef9b39e618e2b861fbe41e1fcea9390b2dac62e8761573ea4f1`,
  config blob, and model card blob all match the upstream inventory.
  The [pinned model card](https://huggingface.co/rhasspy/piper-voices/blob/e7229f7d33a10e145e109b886d661984201ac3c4/de/de_DE/thorsten/high/MODEL_CARD)
  identifies German and the CC0 source dataset; the repository metadata
  declares MIT, but no root LICENSE file was found at that revision. The
  runtime is GPLv3. This is an offline audition, not a license clearance or
  an app dependency. Nothing from the app or book was sent to the web.
- The guarded CPU queue rendered six exact same-script Reflection passages
  (zero-based indices 1, 7, 10, 20, 33, 40). The timed Whisper audit
  `b002dfb03c3b` and blind Qwen audit `0b9fe92a509a` found zero clipping
  and 0/6 exact in both, with all audio hashes, frames and controls verified.
  The six WAVs and `piper-matched-double-asr-review.json` are retained on NAS.
  Do not use Piper as a chapter replacement on this evidence.
- Three same-voice negative controls deliberately substitute
  `Seidenhandschriften`, `Nichtsein`, and `Nichtsein lesen` with
  `Seitenhandschriften`, `Nichts`, and `Nichts einlesen`. The phonemizer
  emitted distinct German phone sequences in each pair. The original Piper
  recordings serve as positive controls. Queue job `6c05eee58a75` evaluated
  the same locked Whisper checkpoint on both exact competing texts using
  conditional token likelihood and a predeclared ±1 nat margin. Its first
  attempt failed before scoring because MLX padding requires an MLX array;
  the same pinned request succeeded after that code-only fix.
- **No contrasts calibrated.** The positive/negative margins were
  `-5.39/-9.10`, `-1.04/-15.91`, and `-0.15/-8.22` nats. Whisper
  ranked the source higher on positive than negative audio, but it chose
  the alternative on every positive control too. All Ming and Serena
  candidate decisions remain `uncalibrated`; do not recenter on these same
  samples or treat the rank as verified pronunciation. The next independent
  check should use German acoustic CTC without a text-generating decoder,
  on the existing controls before any production use. No new acoustic
  checkpoint was downloaded here.

All 219 local narration tests pass. Serena Text remains the technical
baseline and Ming Reflection remains unaccepted. No English change, R2
upload, cloud TTS, or App Store submission.

## German matched Ming candidate — 2026-11-08

Changing Qwen seed/grouping did not solve the remaining chapter risks, so a
different already installed engine was tested with the exact same scripts.
Ming-3.0 0.5B BF16 uses explicit German and its default synthetic narrator,
with no human or external reference. Its two local weight files matched
retained revision metadata (`283b3c342c6fb69a7a87832c97f9799567efe05d`).
The isolated provider retains the 24 GiB reserve, NAS-only output, existing
session lock, and offline model loading. It does not replace a shared default.

- Four matched passages completed (chunks 1, 7, 10, 33). Whisper
  `da73e9e1353a` and blind Qwen ASR `48df80bd4cac` agreed on the full
  wording of chunk 10, after accounting for Whisper's equivalent `5000`
  notation. The other three were not accepted. Controls and exact PCM bindings
  passed; all four recordings had zero clipped samples. Retained evidence:
  `ming-matched-double-asr-review.json`.
- The full Ming Text (`8fe6ed30d068`) is 29.76 s, and Reflection
  (`41da64524d13`) is 477.70 s. Both completed locally with zero clipped
  samples. The timed Whisper audit (`b21cc556516d`) produced a diagnostic Text
  AAC (189,951 bytes) and word cue sheet; its four native player tests passed.
  The blind Text audit (`8d6c5ae55f0f`) matched 3/4 chunks and reported
  `Nichtsein` as `Nichtssein` once. Keep Serena as the technical Text baseline.
- The full source-bound, blind comparison found 24/46 Ming Reflection chunks
  passed both recognizers (`f7a8271ffcab`), versus 16/46 for the rebuilt
  Serena WAV (`977bc6ed5a42`). Ming still has 13 timed coverage failures.
  Both recognizers independently flag `Nichtsein` as `nichts` in chunk 20
  and `Nichtsein lesen` as `nichts einlesen` in chunk 40. This is a stronger
  technical risk than a one-engine spelling difference, not a listening verdict.
  Neither Reflection candidate has a publishable cue sheet. No splicing between
  narrators or substituting editions is approved.
- The two Ming concept-word repair jobs (`d1df71fefff0`, `686c97e14e34`)
  preserve the exact manuscript and voice, changing only sentence grouping.
  Both completed and were audited (`4d7fee27ba03`, `f5cfcb338120`).
  Chunk 20 restored `Nichtsein` in both decoders, but the second decoder
  disagrees on `spätere`; chunk 40 still risks a meaning-changing boundary.
  Neither replaces the chapter audio. The retained comparison
  `ming-key-term-repair-double-asr-review.json` predates the following fix.
- The repair exposed a false positive: stripping spaces alone gave
  `Nichtsein lesen` and `nichts einlesen` identical normalized strings. The
  German cue gate and independent full-reading review now reject a token
  that starts or ends inside one word while crossing into another. A split
  within the same source word (`Nicht sein`) stays valid. The regression
  fails on the old code and passes with the fix. Rechecking the actual chunk
  40 PCM/Whisper sidecar fails the new gate, while both Text time-cue
  candidates retain coverage. The 24/46 versus 16/46 counts are unchanged.
  Independent review binds the WAV hash and exact PCM ranges without showing
  the expected script to the recognizer. All 214 Python narration tests and
  the four native Ming Text diagnostic-fixture tests passed.

All retained assets are in the existing NAS evidence directory or its adjacent
queue runs. No cloud synthesis, R2 upload, store build, or English change.

## German chapter 1 follow-through — 2026-11-08

- The four matched Ryan/MOSS auditions finished. Neither model passed both
  blind recognizers on any of those four hard excerpts. Ryan full chapter
  Text/Reflection jobs `af86e5306989` and `1dde7a9dbd99` also completed;
  Whisper run `588728633658` found no clipping. Ryan Text (39.46 s) generated
  254,738 bytes of AAC and passed four native player tests. Qwen ASR omitted
  one of the repeated “Geheimnis” tokens; do not use Ryan as the Text baseline.
  Ryan Reflection (697.58 s) still has 19/46 unmatched chunks, more than the
  initial Serena rendition's 16/46. Never splice between voices.
- The retained Serena Text passed all four exact PCM slices on the second
  recognizer in `793e86e3e57e`, including the two controls. The review verifies
  audio digest and frame range against the original Text audit, rather than
  assuming the position of the sample in a combined audit. The wrong-source
  Serena comparison rows in `37e67c74c09f` are not Text evidence. Serena Text's
  existing AAC/cue fixture remains the technical baseline, not a native accent
  or publication verdict.
- Cue alignment now recognizes bounded German thousands notation (e.g.
  `5000` / `5.000` for `fünftausend`) in a whole source word and records
  the equivalence alongside the untouched independent transcript. A changed
  number, ordinal, locale, attached expression or actual word mismatch still
  fails. This normalization did not make Ryan Reflection pass.
- Of the six same-voice Reflection repairs that passed Whisper, only chunks 11
  and 37 passed Qwen ASR on the same PCM as well (`37e67c74c09f`). A further
  thirteen same-voice/same-seed variants changed sentence grouping only and
  kept the exact manuscript. Two passed Whisper (`5b2f06ed9e4a`), but neither
  passed the second recognizer (`d060f9404c55`). These alternates do not
  replace the retained takes. Two engines disagreeing on a word is risk
  evidence, not proof of a narration error.
- Assembled the two verified repairs into a fresh 669.74-second diagnostic
  Reflection WAV on NAS at `chapter01-serena-reflection-two-repairs/audio.wav`.
  The adjacent `assembly.json` records the source hashes and precise frame
  ranges. The assembler preserves untouched PCM, rejects a different model,
  narrator or text, and requires a fresh independent audit of the assembled
  bytes. That audit (`d055383ba056`) verified all 46 chunk identities and
  found zero clipped samples. The unmatched set dropped from 16 to 14:
  `[1, 6, 7, 10, 15, 16, 19, 20, 24, 25, 26, 33, 40, 41]` (zero-based).
  It still fails the full-timeline gate; no Reflection delivery contract was
  approved. The 208 narration tests and all four native fixture tests pass.

The evidence directory is
`/Volumes/local/agents/changdao-multilingual-20261105/qa/de-automated-acceptance-v1`.
No new store build, R2 upload, cloud synthesis, or change to English occurred.

## German automated acceptance — 2026-11-07

The new release goal keeps all six added editions on local synthesis, keeps
the existing English delivery unchanged, and puts only accepted compressed
audio and cue sheets on R2 Standard. This checkpoint did not change English,
production URLs, prices, the R2 bucket, or store state.

- Verified the historical and current Chinese book bytes: only chapter 38
  differs. The new core-map overlay pins the historical NAS book and retains
  all existing manuscript/script pins. Source preflight now accepts older
  audits only when the exact audited chapter is unchanged. The regression
  reproduces the old silent handling of the alternate book-hash field;
  48 preflight, IO and executor tests pass after the fix. The real preflight
  verifies 486 manuscripts and 972 scripts without creating approval records.
- Rendered current German chapter 1 Text and Reflection with local Qwen
  Serena in the guarded queue (jobs `fdb81dacffb1` and `2ec897aa530e`).
  Original WAVs remain on NAS. The independent offline audit `a25c5cce3154`
  found no clipping in either recording. Text (40.18 s) passed exact spoken
  symbol coverage and produced 259,940 bytes of AAC plus an eight-segment,
  80-word cue sheet. The native AVAudioPlayer fixture and three playback
  behavior tests passed. This is technical acceptance, not an accent verdict.
- Reflection (669.98 s) failed exact cue coverage, with 16 of 46 source chunks
  containing differences. A single alternate-seed, same-voice rendition of
  each affected chunk completed. The separate independent ASR job
  `c2281afbaf81` completed: six candidates have exact spoken-symbol coverage
  and no clipping; ten remain unresolved. Examples span proper names,
  number typography and ordinary words, so neither accepting all as ASR
  errors nor rerendering the whole reading is justified. Keep both original
  and alternate WAVs. Next, independently recheck the ten discrepant clips
  offline before selecting replacements and rebuilding the complete cues.
  Do not edit the recognizer transcript to make coverage pass.

The second offline recognizer pass has completed. It reused the installed
Qwen3-ASR 0.6B 4-bit weights after checking their retained download manifest
and ran in the isolated queue with the unchanged 24 GiB reserve. Job
`ac888759c788` decoded 22 exact PCM slices with no transcript or hotword
prompt: the full and deliberately truncated controls both matched, and it
compared the original and alternate take for each of ten unresolved chunks.
None of those ten had an exact match on either take in the second recognizer.
Some divergences recur in both engines (including the German silk-manuscript
word and the name Xuan); this is useful risk evidence, not a native listening
verdict. The reviewer binds transcripts to original file hashes and exact
PCM frame slices and keeps timeline and publication approval false. The full
203-test narration suite passes, including omission-control and tamper checks.

Next compared inputs are the same four difficult source chunks for Qwen Ryan
and restored local MOSS, using a hashed 10.88-second German synthetic Serena
reference taken at an existing Text chunk boundary. Admission was held until
available RAM recovered from below 24 GiB to about 49 GiB. The four Ryan
clips completed (`9c44ccb3a8ff`, `8a090a5ad44e`, `554d21e32414`,
`caa49170b05e`); their offline audit is `4e0aeac2a316`. The four local
MOSS clips (`68b5591c7b47`, `37b820d4153f`, `aa8551594a15`,
`e0830ca3683f`) use the existing 24 GiB profile. The first was still live
with fresh memory samples and no swap growth; the other three were queued.
Treat the reference digest, not the old runner's generic Aiden metadata label,
as its identity. These are paired auditions, not chunks to splice across
different narrators. No change to R2, English, the manuscript or existing WAVs.

Evidence root: `/Volumes/local/agents/changdao-multilingual-20261105/qa/de-automated-acceptance-v1`.
Release matrix: iOS `com.rockhammerlabs.daodejing`; no new archive or
TestFlight build from this pass. Before release, verify accepted German
assets and immutable R2 read-back, then validate the new signed build,
TestFlight purchase/restore and download/highlight/offline behavior on device,
before App Review. No synthetic decision is a native listening or store approval.

Status: German same-script Qwen, ElevenLabs and MiniMax blind audition is ready; narrator listening acceptance remains unresolved. No store metadata or production pricing has changed.

Current compute state: the user-authorized restoration is complete. The isolated
queue is in manual mode with no safety latch. The latest MOSS Brazilian Portuguese comparison used
a 16 GiB available-memory reserve; its independent ASR retained a 24 GiB reserve.
The isolated queue's swap-growth limit is 1 GiB, with thermal protection retained.
Both jobs completed without swap growth. The failed observer controls remain
invalid evidence for approving a narrator; they were not rerun.

Current content identities are tracked by the versioned core-file map in
`/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261107-ch38-variant-choice-v1/core-file-map.json`
(SHA-256 `16bccf7d347aed42d5ae38791b343f50e12b57342775b454b3ffa9617cb29522`).
It supersedes earlier maps for live manuscript/review/script paths;
the old snapshots and diagnostic recordings retain their original identities.

## Current listening critical path — 2026-11-07

The core narration gate remains unresolved across the resumed goal turns.
Independent iOS engineering checkpoints are retained, but they do not select a
voice or approve naturalness/regional accents. The complete multilingual scope
has not been reduced to those engineering tasks.

A current, inference-free audit confirms the NAS is mounted and the task queue
has zero queued/running jobs, manual mode and no safety latch. The blocker is
not the earlier memory guard. The frozen local listening controls still fail:
the observer gave clean and deliberately distorted speech the same perfect
score, and one pairwise order preferred the noisy recording. Its raw observation
digest was reverified. No failed control was rerun or threshold relaxed.

The user has now authorized a small number of short synthetic excerpts for
external audio evaluation, with a total incremental ceiling of US$0.50. TTS
synthesis remains local, with audio stored on the NAS. No cloud synthesis,
paid key link, subscription, top-up, full manuscript or personal recording is
part of this evaluation. The earlier access audit remains historical evidence.

The treg catalog still has no matching audio-input judging route (existing
capability request 2537). Gemini web's temporary chat did process the two
12-second German control signals on the existing account, at no incremental
charge. It distinguished the noisy control in the first order, but reversing
the attachments produced inconsistent clip identities and acoustic evidence.
Two independent one-file requests removed that ambiguity. The model still
called the documented 0 dB noise only slight room reverberation. That fails
the frozen noise criterion; neither transcription nor a correct preference
alone is accepted as listening calibration.

The developer Playground exposes direct audio input and the explicit
`gemini-3.8-flash` model. Its unpaid service can use uploads to improve products,
so its controls are non-product sentences only. One neutral 6.16-second German
sentence was synthesized through the existing 24 GiB guarded local Qwen queue
and transformed into a clean and a seeded-noise control on the NAS. After the
user explicitly approved the first-media copyright acknowledgement and the two
exact diagnostic clips, the acknowledgement was accepted. The free, no-key
run submitted only the 6.16-second noisy control. AI Studio displayed an
account/project permission denial and returned no acoustic result. The clean
control was not uploaded, the request was not retried, and no API key, billing
or account setting was changed. `studio-result.json` retains the attempt and
its screenshot; the earlier pending checkpoint and budget ledger are unchanged.

The user then stopped AI Studio use and authorized the existing AvatarMontage
credentials for a limited ElevenLabs/MiniMax test. The catalog search still
found no audio-input judge for naturalness, accent or noise. Official ASR
endpoints provided an independent transcription check: ElevenLabs `scribe_v2`
and MiniMax `asr-1.0` each processed the same two pinned 6.16-second neutral
Qwen controls, without a source transcript or private text. All four calls
returned HTTP 200 and the same 16 reference words. ElevenLabs returned 16 word
timings per clip and no audio events on either; MiniMax returned one segment
per clip. The remeasured added-noise control has 0 dB SNR. Identical accurate
transcripts, and the absence of audio-event tags, do not establish acoustic
quality. This pass therefore does not satisfy the narrator listening gate.

The NAS report is `avatar-provider-stt-v1/report.json` (SHA-256
`305774ab1b71f4e850e061b6fbe86963bd8ec8cd96b5e768b56f185a679d1e86`).
The duration-based public-rate estimates are US$0.000753 and CNY 0.00856,
respectively, not settled charges. The run reserved a conservative US$0.10
allowance within the existing US$0.50 cap. No keys were printed or registered
elsewhere, no AI Studio request was made, and no cloud TTS, local synthesis,
new source upload, release or settings change was performed. Only the two
already approved neutral clips were sent, once per provider.

The user subsequently clarified that the comparison requires **synthesis**,
not another transcription check. The new authorization permits exactly one
short neutral German synthesis each from ElevenLabs and MiniMax, within the
same US$0.50 cap. The 95-character two-sentence script matches the pinned Qwen
Serena recording byte for byte. Production narration remains local. Only the
neutral text was sent; no audio, manuscript, clone or voice-library change
was involved.

Both calls succeeded on their first attempt using the existing AvatarMontage
keys: Eleven v3 / Matilda (account-provided premade voice with verified de-DE
support, not a native-accent claim) and MiniMax Speech 2.8 HD / German Sweet
Lady (system voice). The provider responses report `character-cost: 38` and
`usage_characters: 95`, respectively. Public-rate estimates for the two new
requests are US$0.0095 and CNY 0.03325, not a settled account bill. No retry or
second variant was submitted.

The complete NAS comparison is `german-tts-comparison-v1`: its frozen protocol,
two original WAVs, preserved original Qwen source, checked receipts, and
`listen/index.html` A/B/C audition. All three WAV previews decode at 24 kHz
mono and are matched to -23 LUFS within 0.01 LU using one constant gain per
clip. Frame counts are identical to the originals; no timing, pitch, silence,
or dynamics processing was applied. The report SHA-256 is
`f3852db32974c88e8196244c21ad4f2bc9fdf92eb20989122b5b7f51278b21df`.
This is a comparison of the three model-and-voice settings, not evidence of
native-accent approval, a naturalness ranking, or a production narrator change.

Evidence, inputs and the budget ledger:
`/Volumes/local/agents/changdao-multilingual-20261105/qa/cloud-listening-20261107-v1`.
The sealed `evaluation-checkpoint-awaiting-ack.json` revalidates 20 evidence
files and the neutral job's completed state. The isolated queue now has 97
completed jobs, three unchanged historical failures, no queued/running work,
and no safety latch.
Incremental spend before the provider ASR test was US$0.00; ASR settlement was
not queried. No narrator, regional accent, chapter production run, or app/store
release has been approved by these controls. A
qualified evaluator or native listener is still needed for the real auditions;
the existing content, cue, device and purchase gates remain in force.

Historical access audit: `/Volumes/local/agents/changdao-multilingual-20261105/qa/listening-access-check-20261107-v1/audit.json`
(SHA-256 `95edcdfac8b280da12e060dd13c22cf5e4c8944a59ccf721f2ef97c155e8890b`).

## Current first-party privacy packaging — 2026-11-07

The actual iOS development app now embeds privacy manifests in the three
first-party dynamic frameworks whose source uses required-reason APIs:

| Framework | Verified source use | Declared reason |
| --- | --- | --- |
| Audio | App-only voice/consent/resume defaults; cache metadata; capacity checks that visibly refuse insufficient storage; elapsed synthesis/model-load timing | CA92.1, C617.1, E174.1, 35F9.1 |
| ModelDelivery | App-only narration-preparation consent | CA92.1 |
| ReaderFeature | App-only reading/reminder preferences and shared free-chapter state | CA92.1 |

Apple's [required-reason API guidance](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)
requires the bundle of each executable/dynamic library using covered APIs to
carry its declaration. The app-root manifest did not establish that these
framework bundles were covered. The [bundle placement guidance](https://developer.apple.com/documentation/bundleresources/adding-a-privacy-manifest-to-your-app-or-third-party-sdk)
and [API reasons](https://developer.apple.com/documentation/bundleresources/app-privacy-configuration/nsprivacyaccessedapitypes/nsprivacyaccessedapitype)
were checked against the observed source use, not copied as a blanket SDK claim.

Two Audio resource tests first failed because the loaded framework had no
manifest; the app-host test then failed on the embedded ModelDelivery bundle.
After adding explicit target resources, Audio has 149 passing native tests,
including its seven HTTP faults, historical AAC decoding and two new privacy
tests. The app has six passing non-purchase unit tests and three passing UI
tests, no skips; the four payment-flow tests were explicitly excluded from
this run, not accepted as payment evidence. The app-host test reads all three
embedded framework manifests, rather than source-tree files. All declare no
tracking/collected data for these modules. No runtime collection was added.

Raw evidence:
`/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-audio-privacy-20261107-v1`.
Sealed checkpoint:
`/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261107-first-party-privacy-v1`.
This is a development Simulator packaging checkpoint, not a final archive,
third-party binary/API audit, TestFlight or store acceptance. The existing
main-thread AVAudioSession warning remains unresolved. Public-document search
cost zero; no content/audio was uploaded.

## Current local StoreKit evidence — 2026-11-07

Local purchase and repeated-Restore cases now execute, but payment acceptance
is **not complete**. An earlier eight-unit/three-UI passing run preceded the
stricter unfinished-transaction assertions and is historical evidence only.
The latest complete StoreKit-plus-UI run (`final-with-ui-diagnostic-ios271`,
before the privacy-resource change above) has seven passing unit
tests and three passing UI tests, with two failing unit tests and no skips:
both purchase paths unlock correctly, but a transaction remains in
`Transaction.unfinished` after checkout. The unresolved assertion was retained.

A separate listener-lifecycle regression first failed, then passed after
StoreModel began cancelling its owned task on release and stopped processing
updates without a live owner. All six Purchases module tests pass. This fix did
not resolve the native unfinished-transaction discrepancy. A direct StoreKit
control, bypassing StoreModel, has mixed results: standalone failures on both
installed runtime versions (27.0/24A434 and 27.1/24A94425), a later standalone
pass on 27.0, and a pass inside the latest combined 27.1 run. This does not
establish an Apple runtime defect or
an online checkout failure. No production workaround or acceptance waiver has
been introduced.

A later isolated experiment changed only the temporary configuration's UUID,
keeping the same product, price and unfinished-transaction checks. It still
had seven passing and two failing unit tests (`distinct-config`), so shared
configuration identity is not established as the cause. The experimental
source was retained with its run, then reverted byte-for-byte to the prior
source (SHA-256 `ec70192a03ae921764133610bf06ae0acf9f7fdeb128b0a596ef12b81d3361d8`).
No production purchase workaround was added.

| Dimension | Verified local value |
| --- | --- |
| App identity | `com.rockhammerlabs.daodejing`, development 1.0.0 (5); not upload-ready |
| Runtime/install | Task-owned iPhone 16 Pro iOS 27.0 and iPhone Duo iOS 27.1 Simulators, installed by Xcode tests |
| Simulator signature | Normal ad-hoc signature, matching bundle identifier and sealed resources; not distribution signing |
| Product | `com.rockhammerlabs.daodejing.fullaccess`, non-consumable, local family sharing disabled |
| Price | $5.99 in the local USA/en_US fixture only; no live price change |
| Transaction authority | Verified StoreKit `.xcode` transaction, exact SKU and routing-probe identity checked before app checkout |
| Recovery | Fresh StoreModel sees the purchase; two Restore calls retain one local transaction; transaction completion is still failing strict checks |
| Still unverified | Transaction completion plus the current candidate's TestFlight/physical-device purchase, reinstall, background and audio-route matrix |

The initial unsigned CLI test returned $2.99 despite the $5.99 fixture, then
exposed an Apple Account prompt. The app/test process was stopped; the prompt
was cancelled on this task's simulator without entering credentials or
confirming a purchase. That failed run is not local-purchase acceptance, and
its early report's `transactionEnvironment` field denotes intended rather than
verified routing. Production StoreKit behavior was not changed to satisfy it.

The passing runs restore normal Xcode simulator signing and reset the local
test session. Both changes were made, so signing alone is not established as
the unique cause. Tests now fail closed on a wrong SKU/price and require the
app to receive a verified `.xcode` routing probe before Product.purchase(). A
test-only $2.99 configuration deliberately failed all four current price
admission checks; the other five unit tests pass. A local routing probe is
verified before catalog loading, but no full-access Product.purchase call is
reached in this negative control. The original
registered $5.99 configuration remains byte-identical. A new direct StoreKit
control expands this admission matrix; it does not waive the still-failing
purchase/restore completion gate.

Raw evidence, including failed and wrong-price runs:
`/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-storekit-20261107-v1`.
There is no sealed passing StoreKit checkpoint yet.
The direct-only 27.0 report predates a harness-label correction: its one-test
`localPurchaseGatePassed: true` means the direct control passed, not that the
application's purchase/restore suite passed. The complete app suite remains red.
The diagnostic-only checkpoint (including the listener red/green evidence,
identical development app, both runtime controls and four wrong-price guards)
is `/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261107-storekit-diagnostic-v1`.

Apple's [finish() documentation](https://developer.apple.com/documentation/storekit/transaction/finish())
and [unfinished documentation](https://developer.apple.com/documentation/storekit/transaction/unfinished)
describe transaction completion separately from displaying unlocked content.
The [iOS 27 release notes](https://developer.apple.com/documentation/ios-ipados-release-notes/ios-ipados-27-release-notes)
also list a transaction-finish fix (183165269); this does not establish that
either installed runtime explains this project's mixed local results. The
public-document search cost was zero; no audio, manuscripts or account secrets
were sent to that search.
No App Store Connect setting, live price, real Apple account or inference queue
was changed. Full-book synthesis and listening acceptance remain outstanding.

## Earlier iOS simulator checkpoint — 2026-11-07

The isolated `Chang Dao Multilingual QA` simulator is an iPhone 16 Pro running
iOS 27.0 (`43BB7459-CF07-4472-9838-F7285294CF84`). Existing FindFace simulators
and the connected physical phone were not changed. Current results supersede
the historical statement below that only compilation was possible:

- Audio: 147 named tests passed, no skips. This includes all seven loopback
  HTTP fault cases and native AAC decoding of an existing NAS diagnostic
  specimen. The specimen is not an approved narration release.
- ReaderFeature: 20 named tests passed; DaodejingContent: 10 passed, including
  the chapter-38 retained-body/variant-note regression.
- App: five unit tests and three UI tests passed. Two opt-in StoreKit purchase
  flow tests were skipped, not accepted as payment evidence.
- Today Listen visibly opened the 175.4 MB English preparation consent sheet.
  Both network choices and Not now were visible. Cancelling and reopening
  worked, then chapter reading remained available. No model payload was found
  in the isolated app's data container after this flow.
- The Python narration suite now has 199 passing tests, including a new
  native-suffix retry fixture regression. The store suite has 26 passing tests.
  Both suites passed in Python 3.14.7 and the actual TTS Python 3.12.13.

The first iOS HTTP run exposed a test-fixture assumption, not a demonstrated
production downloader defect: background URLSession resumed the truncated
response internally at byte 66560 instead of immediately invoking the app's
failure callback. The fixture now gives that suffix retry a bounded HTTP 503
barrier; it still really drops the preceding connection. The new Python
regression failed before the fixture change. Production integrity and network
authorization rules were not relaxed. The iOS transport tests use the existing
production background-session configuration, but their cancellation/recreation
does not prove OS-initiated app termination or background relaunch.

An initial direct-to-NAS xcresult save failed with an SMB permission error.
Successful results were staged locally and then archived with hashes on the
NAS. A runtime warning about main-thread AVAudioSession activation was retained
for follow-up; the three UI flows passed, but this is not a latency or physical
audio-route acceptance. No R2, store metadata, live price or inference queue
was changed. Full-book synthesis and narrator approval remain gated.

Evidence root: `/Volumes/local/agents/changdao-multilingual-20261105/qa/ios-simulator-20261107-v1`.
Sealed checkpoint: `/Volumes/local/agents/changdao-multilingual-20261105/qa/validation/20261107-native-ios-v1`.

## Product contract

- iOS first, then Android parity.
- English retains on-device synthesis. Add de-DE, fr-FR, es-ES, it-IT,
  pt-PT and pt-BR with one curated prerecorded narrator per edition.
- The same permanent full-access product covers all editions. Existing buyers
  retain access without paying again. The user-confirmed new US reference price
  is $5.99 as a one-time purchase, effective only after the complete multilingual
  release is publicly available. Other storefront prices must use their local
  currency; purchase screens display StoreKit's current localized price rather
  than a hardcoded dollar amount. This decision does not itself change the live
  App Store Connect price.
- Any five chapter IDs are free; the allowance is shared across languages.
- Prepare all localized store assets first; publish them with complete content.
- Local TTS replaces the proposed paid API. Generated media and intermediate
  results belong on the mounted NAS; never silently fall back to local storage.

## Implementation ledger

- [x] Isolate development from the dirty Zhuangzi worktree.
- [x] Verify NAS mount and capacity.
- [x] Inventory existing local inference deployments and queue protections.
- [ ] Generate and assess six-locale narrator comparisons.
  - [x] Complete four-voice same-text diagnostics and full three-chapter preview synthesis.
  - [x] Complete independent source-chunk ASR for all 37 preview recordings.
  - [x] Test swapped/identical two-audio controls and retain the failed observer calibration.
  - [ ] Establish naturalness/regional-accent acceptance before narrator approval.
- [ ] Complete and review chapters 1, 8 and 38 in all new editions.
  - [x] Agent-edit the German, French, Spanish and Italian pilot manuscripts.
  - [x] Agent-edit the European Portuguese pilots separately.
  - [x] Agent-edit the Brazilian Portuguese pilots separately.
  - [x] Read back all eighteen chapter-1/8/38 candidates against the Chinese baseline and attach scoped primary-commentary audits.
  - [x] Confirm the chapter-38 lower-virtue variant/note choice: retain the Chinese Text and vernacular; add a scoped variant note to Reflection in all editions.
  - [ ] Complete independent source/native-prose checks and approved pilot narration.
- [ ] Complete and independently audit all 81 chapters per edition.
  - [x] Agent-edit all 81 chapters in all six new editions; all remain pending acceptance.
  - [x] Normalize primary Text Dao naming to each edition's chapter1 native term and retain versioned scripts.
  - [x] Context-review 216 Reflection Dao/Tao occurrences; revise 168 running-prose names and retain 48 explained expressions/titles.
  - [ ] Finish remaining contextual terminology and independent full-edition semantic/native acceptance.
- [ ] Implement locale catalog and localized iOS UI.
  - [x] Gate selectable editions on both content and complete approved audio catalogs.
  - [x] Add 127 six-locale UI entries, including purchase, preparation, storage, daily reminders, download-scope errors and audio accessibility actions.
  - [x] Refresh an already-enabled reminder after a reader-language change without opting users in.
  - [x] Improve audio controls with state-specific localized labels, scalable text, 44-point targets and contrast-checked colors.
  - [ ] Finish the accessibility audit and review all six layouts/notifications on devices.
- [ ] Implement recorded playback, precise cues, downloads and storage controls.
  - [x] Bounded SHA-256 resume chunks and trial-to-full cache reuse contracts.
  - [x] Content-addressed cache with atomic publication and reopen integrity checks.
  - [x] Continuous local-file player and decoder-clock word highlighting core.
  - [x] Durable download coordinator and explicit size/network consent.
  - [x] Reader/Today routing, word progress, foreground activation and stale-intent cancellation.
  - [x] Per-edition progress, pause/resume and storage removal controls.
  - [x] Audio interruption/headphone handling and cancelled auto-resume regression tests.
  - [x] Explicit first-download consent for the existing English voice, including previews, startup restoration and a downloader-level authorization boundary.
  - [x] Exercise the production URLSession delegate through loopback HTTP faults and fix stale transient-byte progress on retry/failure.
  - [x] Bind packaging to exact source/ASR hashes, frame ranges and app scripts; reject non-finite cue timings before encoding.
  - [x] Bind Settings plans and consent to the edition, canonical chapter set and current asynchronous request; reject stale language results.
  - [x] Require a displayed additional-byte limit at download admission and ask again when cache loss makes that estimate larger.
  - [x] Reconcile removed/corrupt cached files before showing preparation progress, retaining verified partial chunks and shared-file deduplication.
  - [x] Re-estimate lost assets after a completed background preparation rather than waiting forever or silently downloading them again.
  - [ ] Full device acceptance, including real interruptions and audio routes.
- [ ] Render, audit and package every approved narration asset on the NAS.
- [ ] Produce localized store metadata and actual-app screenshots.
  - [x] Draft eight store localizations with IAP copy and 48 localized screenshot-caption plans, isolated from the current Fastlane metadata.
  - [x] Test draft field limits, UTF-8 keyword budgets, shared purchase/trial identity and explicit non-publication flags.
  - [ ] Obtain native copy acceptance, actual final-app captures, rendered fit and store-name availability checks.
- [ ] Complete unit, integration and device/TestFlight acceptance.
  - [x] Execute Audio, ReaderFeature, content and app consent/navigation tests on an isolated native iOS simulator (earlier checkpoint: 185 named passes, two local StoreKit cases skipped; these are not payment acceptance).
  - [x] Fix and natively regression-test transaction-listener cancellation (six Purchases tests passed after a demonstrated red test).
  - [x] Add required-reason manifests to Audio, ModelDelivery and ReaderFeature and test their actual framework/app packaging (149 Audio and nine non-payment app/UI cases passed).
  - [ ] Resolve the strict local StoreKit unfinished-transaction failure and seal a current purchase/restore checkpoint.
  - [ ] Complete physical-device audio/background/radio acceptance and StoreKit/TestFlight acceptance for the multilingual release.
- [ ] Publish verified assets and submit the iOS release.
- [ ] Confirm store availability, apply the authorized price, then port Android.

## Current evidence

The public iOS version checked during planning is 1.0.1. The development
worktree starts at 6770feaa252520254f040aab359bc067731186ba; release preparation
must also retain the verified Today Listen fix that was uncommitted in the
original worktree. Original edits have not been modified.

The NAS production root and local queue/configuration paths are recorded in
ignored `.local/` configuration. The shared compute queue was manual and empty
at inspection. This task uses a separate queue state and the existing shared
inference lock, thermal protection and service-restoration protocol.

Qwen3-TTS 1.7B CustomVoice and Base are already local. Their existing general
profiles accept only previously tested zh/en. A task-specific command provider
generated 12 Ryan/Aiden samples across the six locales without changing those
shared profiles. ASR fidelity and clipping/pace diagnostics exist; these are not
a naturalness or regional-accent listening approval. Same-text Serena/Vivian
expansion adds twelve completed samples, so four candidates now exist per
locale. German Serena and Aiden for the other five locales are provisional
long-form pilot baselines, not approved production narrators.

## Verified implementation history

- The original dirty Zhuangzi checkout is untouched. The published 1.0.1 Today
  Listen behavior was compared against the release branch and retained for all
  new editions; its regression coverage was expanded to every public locale.
- Native rewriting now operates on stable passage IDs, reconstructs the Chinese
  chapter schema deterministically, and reuses identical quotations. A separate
  editor pass may not replace a string unless its quoted original matches the
  exact target path. Source identity includes both manuscript and implementation.
- Early drafts remain flagged, not bundled. The agent-edited German, French,
  Spanish, Italian, European Portuguese and Brazilian Portuguese pilots cover
  chapters 1, 8 and 38, rewritten from the
  Chinese baseline.
  Each preserves the source section/paragraph structure, stable IDs and exact
  localized quotations. Pinyin explanations distinguish Chinese wordplay and
  punctuation choices from the native prose. Humanizer editing removes literal
  syntax and formulaic rhetoric without deleting the source's philological
  discussion. Text/Reflection use the actual Swift speech segmenter: German
  8/128, 8/76 and 18/95 segments; French 9/122, 12/85 and 19/94; Spanish
  8/116, 12/80 and 18/88; Italian 8/114, 12/81 and 18/87; European Portuguese
  8/115, 12/78 and 19/89; Brazilian Portuguese 8/115, 12/80 and 18/85. These are eighteen
  editorial drafts, not independently approved editions or audio-ready releases.
  Chapter 2 has also been rewritten directly from the Chinese baseline in all
  six editions. Its paragraph structure remains 1,1,1,2,2; Text/Reflection contain
  13/78 German, 13/74 French, 13/73 Spanish, 12/72 Italian, 12/73 European
  Portuguese and 12/73 Brazilian Portuguese segments. Humanizer editing caught
  awkward German nominal wording, a loose French long/short rendering, Spanish
  staccato fragments, stiff Italian wording and an unnatural Brazilian reciprocal
  construction. Portuguese editions use independently written vocabulary and
  syntax, not only spelling substitutions.
  Chapters 3, 4 and 5 have also been rewritten from the same Chinese baseline
  in all six editions. Chapter 3 retains the public incentives and paired
  mind/body needs, with the anti-cunning reading of wuzhi/wuyu explicitly
  identified as this edition's interpretation. Chapter 4 keeps the tentative
  wording around the Dao's origin and Di, and scopes the religious framework
  to the verse rather than asserting a universal pre-Laozi belief. Chapter 5
  preserves the ritual straw dogs, the bellows, both readings of zhong and the
  non-favoritism interpretation without recommending neglect. Humanizer
  editing keeps these discussions in native prose and removes explanatory
  padding while retaining their arguments. Each has matching Text/Reflection
  exports from the app's Swift segmenter. Chapters 6 and 7 are now also present
  in all six editions. Chapter 6 retains the valley and maternal images,
  distinguishes shen from a named deity, and keeps both readings of qin.
  Chapter 7 preserves the two self-withdrawal reversals and the explicit warning
  against treating selflessness as bait for private gain. The philosophical
  argument remains distinct from a promise of personal safety or success.
  Humanizer revisions correct literal syntax, clarify the Chinese word si where
  it could be mistaken for a native conjunction, and preserve a lifelong
  activity rather than narrowing the source example to a career. The segmenter
  was freshly compiled before exporting these twelve candidates. Chapters 9,
  10 and 11 are now also present in all six editions. Chapter 9 keeps
  the overfilled cup, sharpened blade, wealth/pride distinction and withdrawal
  after completion rather than abandonment of responsibility. Chapter 10
  retains all six questions, the mirror variant, three heavenly-gate readings
  and the non-possessive hidden virtue. The infant description is framed as
  the commentary's image, not a physiological guarantee. Chapter 11 preserves
  all three objects and the mutual dependence of material support and free
  capacity. Humanizer read-back also clarified Portuguese self-attributed
  merit and German construction openings, with their exact quotations updated.
  Chapters 12, 13 and 14 are now also present in all six editions. Chapter 12
  keeps the traditional color/tone/taste series, the historical sense of shuang,
  harm to conduct, finite bodily need and the non-ascetic reading. Sensory
  blindness/deafness remains metaphorical rather than a medical claim.
  Chapter 13 preserves both ends of the dependency argument, explicitly rejects
  reading wu shen as abandoning life, and identifies equal self/world-care as
  this edition's adopted interpretation rather than scholarly consensus.
  Chapter 14 retains the varying yi/xi/wei glosses, continuity without concrete
  form, the limits of naming, primordial rather than nostalgic antiquity and
  the dao ji/net-cord image. Its modern examples do not dismiss measurement.
  Humanizer read-back removed an awkward European Portuguese formulation about
  investigating the three aspects; the corresponding quotation was updated
  before export. All eighteen new candidates preserve the complete Chinese
  paragraph structure and have freshly exported Text/Reflection scripts.
  Chapters 15, 16 and 17 are now also present in all six editions. Chapter 15
  preserves the seven comparisons, the restrained/open grouping, gradual
  settling and movement, and the edition's chosen renewal reading. A source
  audit corrected the baseline's attribution of that ending to Heshang Gong:
  the consulted Heshang Gong and Wang Bi texts have bi bu xin cheng, while the
  consulted Fu Yi text has bi er bu cheng. Chapter 16 retains the root/return/
  constant sequence, rong/gong and the comprehensive wang-or-quan reading.
  Lifelong safety remains a philosophical claim, not physical invulnerability.
  Chapter 17 keeps this edition's four-rank grouping and the xia/bu variation,
  but removes the unsupported attribution of bu to Fu Yi. The consulted Fu Yi
  text has xia and lists affection and praise separately. Its public Chinese
  Taoism transcript was frozen with a digest; failed direct Wikisource snapshot
  requests are retained as failures, not represented as captured facsimiles.
  These corrections are recorded separately without overwriting the reviewed
  Chinese source. All eighteen review records bind the source-audit digest.
  Humanizer read-back clarified a German rhythm phrase, an Italian thought
  image and an ambiguous European Portuguese subject/object construction.
  Chapters 18, 19 and 20 are now also present in all six editions. Chapter 18
  retains the contrast between ordinary virtue and conspicuous repair after
  decline, without rejecting humanity, family care or loyalty. Read-back
  clarified parental care toward children instead of elderly care, alongside
  filial respect toward parents. Chapter 19 keeps the three abandonments as
  this edition's critique of artificial governance, display and greed rather
  than learning or virtue itself. The hundredfold wording stays rhetorical;
  raw silk, raw wood, the xian/showing reading and the positive grounding remain.
  The source's repeated closing/opening line across chapters 19 and 20 is
  preserved, with alternate chapter placement explained rather than silently
  deduplicated. Chapter 20 keeps the measured distinction argument, all crowd/
  self contrasts, feast/terrace/infant images, sea/wind and both shi mu readings.
  Modern alienation is not turned into a diagnosis or proof of superiority.
  Humanizer read-back also repaired an Italian elliptical question, replaced
  archaic European Portuguese imperatives and clarified the no-blanket-ban-on-
  learning/desire wording and the Portuguese belonging phrase. Exact quotations
  were updated before the fresh Swift exports.
  Chapters 21, 22 and 23 are now also present in all six editions. Chapter 21
  retains virtue following Dao, the provisional language of things, the
  image/reality/essence sequence and xin within the philosophical account,
  without turning it into a claim of laboratory proof. The explanation of
  zhong fu names the Chinese written sign for father rather than suggesting
  a personality trait. Chapter 22 preserves all six reversals, the four
  non-self-display contrasts and the distinction between leaving the contest
  and secretly trying to win it. Chapter 23 keeps the storm/rain comparison,
  the Dao/virtue/loss orientations and reciprocal response without attributing
  every misfortune to its sufferer. The repeated closing line on trust exactly
  reuses each edition's chapter 17 wording, verified in all six editions.
  Humanizer read-back repaired literal German phrasing, a French transitive
  fragment, ambiguous father/sign wording and Portuguese harmonizing language
  that could otherwise suggest mere verbal agreement. All localized quotations
  were updated before the fresh Swift exports.
  Chapters 24, 25 and 26 are now also present in all six editions. Chapter 24
  retains the tiptoe/overstride images, four self-inflation reversals and both
  bodily-excrescence/superfluous-conduct readings of zhui xing. Chapter 25 keeps
  the undifferentiated and continuing maternal source, twice-provisional naming,
  departure/distance/return movement, four greats, model chain and ziran as
  self-so rather than the modern natural environment. A separate source audit
  removes an unsupported first-portrait claim and avoids grouping all silk
  witnesses under ren: the inspected public transcriptions are not uniform and
  a modern reconstruction disputes them. No silk facsimile was inspected. This
  edition's ren Text and the consulted Wang Bi wang variant remain, without
  overwriting the reviewed Chinese baseline. Eighteen review records bind the
  new audit digest. Chapter 26 preserves physical/moral weight, the supply
  wagons, both ruler readings and the root/guidance losses. Humanizer read-back
  clarified travel throughout a whole day instead of only after a day's travel,
  repaired European Portuguese naming syntax and replaced an ambiguous French
  vehicle term. Exact quotations were synchronized before fresh Swift exports.
  The modern return examples do not promise inevitable recovery.
  Chapters 27, 28 and 29 are now also present in all six editions. Chapter 27
  retains all five action images, hidden xi-ming with its alternative gloss,
  non-abandonment and both directions of the teacher/learning-resource relation.
  Not discarding a person does not erase the passage's distinction between good
  and mistaken conduct. Chapter 28 preserves the three parallel stanzas and
  infant/unlimited/uncarved-whole returns, the pu/qi and craft/governance links,
  and the meeting/team/family/product examples. The infant is an image, not a
  medical assertion; accepting a low place is not made an obligation to endure
  mistreatment. Wuji's occurrence in this edition was checked, but a late date
  or proven interpolation is not inferred from it. The transmission question
  remains open. Chapter 29 retains the sacred vessel, forced wei/fixed zhi,
  four varying modes, sand image, three excesses and self-limitation. Its stable/
  collapse wording explicitly adopts zai, distinguished from the cuo printed in
  the Chinese baseline. A consulted Heshang Gong transcription has zai with the
  stable/danger gloss; its page is marked not proofread and no facsimile image
  inspection is claimed. A separate audit records these choices without changing
  the Chinese source. Eighteen new review records bind that digest. Humanizer
  read-back repaired hanging opening syntax, French learning-resource wording,
  Portuguese object placement and a literal outward-edge metaphor, updating
  exact quotations before fresh Swift exports. Restraint is not presented as
  abandoning care or a promise of unattended success.
  Chapters 30, 31 and 32 are now also present in all six editions. Chapter 30
  retains returning violence, the fields/thorns/labor/sowing/famine account,
  necessary guo and all five restraints, forced strength/decline and yi as ending.
  Its bargaining and product-market examples remain possible overextension, not
  guaranteed retaliation, business failure or longevity. Commercial discounts
  are not inadvertently recast as government subsidies. Chapter 31 keeps the
  selected Text, passage-scoped left/right ritual image, restrained tian dan,
  refusal to beautify victory, the assent/territory distinction and mourning
  enemy lives. Calm is not rendered as indifference to the dead. Modern conflict,
  dismissal and relationship examples transfer an attitude without equating
  their harms to battlefield deaths. Chapter 32 preserves namelessness, pu,
  shou/zi-bin, sweet dew as an image, useful names/roles with zhi-zhi limits and
  the edition's adopted great-rivers/seas reading. Pu wording was checked against
  chapter 28 in all six editions. A local-source boundary audit uses the already
  frozen Fu Yi transcript; no external retrieval was needed this turn. Eighteen
  new review records bind its digest. Humanizer read-back repaired stiff military
  and governance wording, ambiguous French guest vocabulary and unnecessarily
  technical caveats, leaving the reading boundaries clear in the prose. Exact
  quotations were updated before the fresh Swift exports.
  Chapters 33, 34 and 35 are now also present in all six editions. Chapter 33
  keeps the outward/inward contrasts, zhi/ming, ordinary self-government without
  self-hatred, inner enoughness and determined effort, rooted suo and both wang
  readings. This edition's adopted way-endures reading is explicit, not a promise
  of bodily immortality or a clinical claim. Chapter 34 retains water-like fan,
  indiscriminate nurture without ownership, small/great as perspectives of the
  same non-mastery, and contribution without guaranteed recognition. The
  consulted public Heshang Gong and Wang Bi transcriptions and frozen Fu Yi
  transcript all have wu yu here. The unlocated wu ming variant is not given an
  invented attribution. Chapter 35 keeps the great-image/elephant distinction,
  voluntary coming, non-harm, the music/food contrast and inexhaustible use.
  Its Chinese vernacular's see/hear-not-enough ambiguity is corrected in the
  new drafts against the original and Reflection, without changing the reviewed
  Chinese file. Entertainment is not dismissed wholesale and trust does not
  guarantee that everyone stays. A separate source audit records the textual
  observations and binds all eighteen new review records. Public-source search
  used a zero-dollar treg route cap; its receipt records zero charged micro-USD.
  Humanizer read-back repaired stiff greatness/peace phrasing, French enoughness,
  a Spanish relative pronoun, Italian grounding and Portuguese reciprocal syntax.
  Exact quotations were updated before the fresh Swift exports.
  Chapters 36, 37 and 39 are now also present in all six editions, closing the
  gap around the existing chapter 38 pilot. Chapter 36 keeps all four literal
  want-to/first pairs and both gu glosses, while identifying natural reversal
  and restraint as this edition's emphasis. Han Feizi's Yu Lao and the consulted
  Wang Bi commentary confirm political/strategic reception; it is not erased
  or misrepresented as this edition's exclusive authorial intention. Soft/hard
  comparisons remain images, and the fish/depth and state-means alternatives
  stay distinct. Chapter 37 preserves the repeated nameless-pu clauses,
  zi-hua/zi-zheng, the adopted settling zhen and zheng ending without promising
  that every task resolves unattended. Pu wording was checked across chapters
  28, 32 and 37 in all six editions; the consulted Wang Bi ding ending is
  distinguished without replacing this edition's Text. Chapter 39 retains all
  six positive and six warning members, One/Dao and zhen grounding, the
  root-of-rank ruler reading and the three self-lowering names. Praise-yu and
  preferring plain stone remain explicit choices. Wang Bi's consulted final
  comment treats both jade and stone as limited by form; it is not cited as
  proving that stone must be chosen. Low social rank is not equated with lower
  human worth, and modern support/recognition examples do not recommend staged
  self-abasement. A separate source audit binds eighteen new review records,
  retaining bounded primary observations and zero-cost-cap treg receipts.
  The reviewed Chinese file remains unchanged. Humanizer read-back repaired
  German imperative order and nominal wording, a French non-forcing calque,
  Italian article syntax and all six awkward pinyin-in-a-native-verb-slot
  constructions. Exact quotations were synchronized before fresh Swift exports.
  Chapters 40, 41 and 42 are now also present in all six editions. Chapter 40
  keeps both fan readings, ruo growth room, sun/moon and water/shoot comparisons,
  you/wu and the empty-room image. A low point is not recast as a guaranteed
  recovery or investment rule, and wu is not a modern physical-vacuum theory.
  Chapter 41 preserves the three learner receptions, all eight apparent
  reversals, ruo as seems rather than is, and all four great images. Ridicule
  and consensus are not truth tests. The chosen late-completion wan Text is
  distinguished from mian in the inspected public Silk B transcription, without
  asserting uniformity across silk witnesses, a sole meaning or facsimile
  inspection. Great sound is not turned into an ultrasound claim; slow work
  is not automatically great. Craft, child-raising and sustained creative work
  remain concrete examples. Chapter 42 keeps the one/two/three interpretation
  explicit rather than presenting number-physics or medical claims, and retains
  the yin/yang, dynamic chong and inner-qi readings. The consulted Heshang Gong
  commentary places primordial qi within things; the short chong/zhong gloss
  observed in Qushan Ji is not falsely attributed as his verbatim sentence.
  The three ruler names exactly reuse chapter 39 in all six editions. Huo
  remains sometimes in both loss/gain directions, fu is a teaching foundation,
  and the severe anti-violence warning cannot be inverted into blame for victims.
  A separate source audit binds eighteen new review records and zero-cost-cap
  treg receipts; the reviewed Chinese remains unchanged. Humanizer read-back
  repaired German case and intransitive succeed wording, French smooth-road
  wording and repeated titles, a Spanish causal title, natural chapter-42
  headings and Portuguese completion/required-preposition constructions. Exact
  quotations were synchronized before the fresh Swift exports.
  Chapters 43, 44 and 45 are now also present in all six editions. Chapter 43
  preserves the soft/hard and formless/no-gap images but corrects the Chinese
  commentary's false claim that wind penetrates an airtight place. Water and
  air remain philosophical comparisons, not universal material permeability.
  Wordless example and non-forcing do not ban necessary explanation or promise
  obedience. Chapter 44 keeps reputation, embodied life and goods distinct,
  duo as weight/value and bing as harm. Excessive grasping is not ordinary love;
  endless accumulation is not reasonable provision. Enough and stopping remain
  strong maxims without blaming people for others' mistreatment or guaranteeing
  safety, wealth or longevity. Chapter 45 keeps all five seeming reversals and
  useful reserve, not praise for defective work or a diagnosis from speaking
  speed. The selected movement/cold and stillness/heat sequence remains. The
  alternate ordering is identified as a later editorial proposal, not an
  inspected ancient witness. An indexed critical note reports a governance
  variant, but direct ctext retrieval returned 403 and no facsimile was examined.
  That limitation remains explicit. The temperature comparison is not treatment
  advice, and quiet government is not neglect. A separate source audit binds
  eighteen review records. Two treg receipts show zero charge under explicit
  zero-cost caps; a catalog-search TLS failure and later successful catalog get
  are retained in their actual order. The reviewed Chinese remains unchanged.
  Humanizer read-back repaired repetitive German/French usefulness wording and
  aligned European Portuguese spelling with the prior edition without flattening
  its regional syntax into Brazilian Portuguese. Exact quotations were updated
  before the fresh Swift exports.
  Chapters 46, 47 and 48 are now also present in all six editions. Chapter 46
  keeps the farming/war-horse and frontier-birth contrast, with pregnant mares
  identified as the edition's reading of the image rather than an invented
  historical event. Insatiability remains a source of conflict, not a complete
  causal account of every war. Satisfaction from recognizing enough differs
  from repeated acquisition, without dismissing real deprivation or promising
  a permanently happy mood. Chapter 47 preserves the door/window and farther/
  less reversals, naming and non-forcing accomplishment. Common-pattern insight
  is the edition's reading, not distant factual omniscience or a ban on travel,
  observation and missing-evidence checks. Phone/news/opinions and ten-more-
  articles remain examples, without claiming the ancient verse was written for
  digital life. Chapter 48 keeps daily learning's addition and repeated Dao
  subtraction, qualified as removing calculating desire and compulsive control
  rather than skills or necessary care. Its strong completion paradox is not a
  universal success formula or anxiety treatment. Qu tian xia retains the sense
  of acquiring/winning in Text; taking responsibility and governing remain this
  edition's emphasis rather than the sole lexical meaning. The consulted Wang
  Bi commentary contrasts action with conditions and self-originated projects;
  an authored modern discussion distinguishes acquiring from ordinary governing.
  Its wider theory is not adopted as consensus. A separate source audit binds
  eighteen new review records and a zero-charge, zero-cost-cap treg receipt.
  The reviewed Chinese remains unchanged. Humanizer read-back repaired literal
  falling-away constructions in five locales, German resistance wording and
  Italian enough/contentment phrasing, with exact quotations synchronized before
  the fresh Swift exports. The Portuguese editions keep regional syntax and
  vocabulary, including telemóvel/celular and factos/fatos.
  Chapters 49, 50 and 51 are now also present in all six editions. Chapter 49
  keeps the receptive heart, both good/not-good and reliable/unreliable pairs,
  and the virtue/obtaining readings of de. Goodwill and the possibility of
  change do not require unsafe trust, certify unknown facts, guarantee reform
  or make someone responsible for another's misconduct. Xi xi/hun and the
  people looking/listening remain the edition's chosen reading, not unanimous
  exegesis. The child-care image retains its older setting without becoming a
  license to infantilize adults or remove boundaries. Chapter 50 retains the
  parallel three-in-ten scheme and the genuine Han Feizi thirteen alternative,
  not measured mortality, birth-fixed lifespan or an invented fourth group.
  The new native Text chooses not being harmed by weapons rather than advising
  entry into danger without armor. Horn, claws, blade and no-place-of-death
  remain strong images, with the present edition's nonliteral interpretation
  explicit rather than imposed as every ancient reader's intention. Ordinary
  protection, medical assessment and necessary care remain; neither injury nor
  early death proves misconduct, and caution cannot prevent every accident.
  Chapter 51 preserves Dao/De/material/circumstance as a philosophical account,
  virtue terms from chapter 38, self-so ziran and the located Fu Yi rank reading.
  Ting/du are contextual adopted glosses, not claims of unanimous lexical
  agreement; du is not poisoning. The selected nurturing/sheltering pair stays.
  All six hidden-virtue closing tails exactly reuse chapter 10. Parenting and
  management do not turn nonpossessive care into guaranteed loyalty or a covert
  retention technique. A separate source audit binds eighteen new review records
  and a zero-charge, zero-cost-cap treg receipt. The reviewed Chinese remains
  unchanged. Humanizer read-back corrected an ambiguous French heart beneficiary,
  possible nested proportions in German/French/Spanish, Italian blade wording
  and stiff European Portuguese effort/pronoun phrases. Quotations were updated
  before fresh Swift exports. That turn completed chapters 46-51 across six
  locales, with two immutable NAS checkpoints and no new heavy inference run.
  Chapters 52, 53 and 54 are now also present in all six editions. Chapter 52
  keeps the mother/children return, desire-channel restraint, small signs and
  softness. Lifetime safety is not bodily immunity, closing openings is not
  sensory damage or refusal of necessary action, and no-rescue is not a verdict
  that an exhausted person cannot recover. Outward light/inward clarity remains
  this edition's reading; the located Fu Yi inherit/follow spelling is recorded.
  Chapter 53 distinguishes the adopted deviation reading of shi from Wang Bi's
  action emphasis. Robber luxury and the located Han Feizi leading-instrument
  alternative remain, without asserting an unverified kua-to-she identity.
  Court display, neglected fields, empty granaries, clothing, weapons and surfeit
  stay together. Modern cost questions do not establish guilt from appearance.
  Chapter 54 preserves all five cultivation/observation scales, the historical
  ancestor-rite setting and existing virtue terminology. The actual Daxue
  parallel does not prove borrowing; comparison from personal experience is
  not omniscience or permission to ignore differences. A new source audit binds
  eighteen reviews and three zero-charge treg receipts. Failed direct critical-
  text retrievals remain failures, not claimed witness inspections. Humanizer
  read-back removed ambiguous yi homophones, improved patterned-clothing wording,
  German grammar and Italian title syntax, and corrected a missing space in a
  Portuguese quotation before fresh Swift exports.
  Chapters 55, 56 and 57 are now also present in all six editions. Chapter 55
  keeps the three infant images and harmony/constancy sequence, but separates
  ancient imagery from physiology. It does not assert immunity, superior infant
  grip, harmless endless crying, measured jing/he, guaranteed longevity or blame
  for injury and illness. The adopted anatomical jun reading is located in the
  frozen Fu Yi text and distinguished from Wang Bi's quan/intact-growth gloss.
  Rest/performance/supplement examples do not become instructions to reject care.
  Chapter 56 keeps all six actions and three relational pairs. Its opening/door
  clause exactly reuses chapter 52 in each locale; chapter 4's image vocabulary
  also remains. Knowing/not speaking is not a silence test; deep connection is
  not conformity, coldness or lost boundaries. Inner independence does not make
  violence harmless or guarantee public acclaim. Chapter 57 acknowledges Wang
  Bi's critical zheng reading alongside the edition's chosen opening. All four
  reversals and first-person/zi outcomes remain, as do broad li qi alternatives
  and pu terminology. The chapter does not prove that all law or technique
  harms, that non-intervention guarantees wealth, or that child protection and
  accountability can be abandoned. A new source audit binds eighteen reviews.
  Its zero-cost-cap search returned ten rows despite a requested four; the raw
  provider body and limitation remain captured without inventing an absent
  outer call ID. Humanizer read-back repaired a German comparison, a French
  phrase that could suggest a secret community, French rectitude wording,
  a Spanish imperative and a literal Portuguese circumvention expression.
  An overbroad placeholder probe mistook ordinary Spanish todo for TODO; the
  probe was corrected without deleting legitimate prose. That turn completed
  chapters 52-57 across six locales, with 36 manuscripts, 72 fresh Swift scripts
  and two immutable NAS checkpoints, without a new heavy inference run.
  Chapters 58, 59 and 60 are now also present in all six editions. Chapter 58
  retains the two governance contrasts, entangled fortune/misfortune and all
  four non-injury limits. Neither trust nor later compensation is guaranteed;
  the uncertain fixed-reference reading does not erase ethical distinctions.
  The selected edge gloss of lian is distinguished from Wang Bi's probity.
  Chapter 59 retains the complete se/zao fu/accumulated virtue/capacity/country/
  mother/endurance chain. Prudent use is not withholding necessary help, stored
  grain is an explanatory image rather than an asserted etymology, and the
  adopted early-following gloss is distinguished from Wang Bi's farmer and
  constancy emphases. The root/base image does not become a botanical taxonomy,
  and nothing-insurmountable/long-life formulas do not guarantee victory or
  clinical longevity. Chapter 60 retains the small-fish image and both successive
  clarifications about spirits and sages not harming people. Ancient religious
  language neither proves spirits nor dismisses belief; a fear/order reading is
  explicitly a contemporary access, not exhaustive ancient intention. Established
  virtue terms remain alongside the adopted people-centered beneficial reading.
  Restraint is not neglect of care, protection or a needed correction. Chapter
  58's stable note index 1 now anchors an exact localized Text clause, and chapter
  60's note index 0 retains its exact cooking clause in every locale. A separate
  audit binds eighteen reviews and two zero-charge, zero-cost-cap treg receipts.
  Humanizer read-back repaired literal problem-help wording and foreign se
  sentence openings that could be misread as native reflexive/conditional forms.
  That turn completed eighteen manuscripts and thirty-six fresh Swift scripts.
  Chapters 61, 62 and 63 are now also present in all six editions. Chapter 61
  preserves downstream/meeting/female-male images and both qu outcomes, with
  the historical unequal provision/service relation explicit. The stronger
  side's responsibility does not become a mandate for weak people to submit,
  a biological gender rule, covert possession tactic or guaranteed cooperation.
  Chapter 62 retains ao as inner refuge, with the southwest-room sense located
  in the MOE lexical source and Wang Bi's shelter gloss distinguished. The
  selected beautiful-words/actions grouping differs from Wang Bi and the frozen
  Fu Yi wording. The two-hand jade/four-horse offering stays, without unsupported
  superlative ceremony or universal sitting protocol. Non-abandonment and return
  after fault preserve accountability, restitution, victims' choices and needed
  distance rather than promising impunity or every wish's fulfillment. Chapter
  63 retains the three non-forcing/non-disturbance/plain-taste formulas and the
  two compressed size/quantity readings without an unverified majority claim.
  Virtue-response is the edition's choice; Wang Bi's punitive alternative is
  located rather than hidden. The actual Analects question is compared without
  inventing a personal exchange or treating a recently edited main line as
  unanimous tradition. Both early beginnings, careful promises and the book/
  paragraph/accounts example remain, with no victim blame, measured effort
  multiplier or guarantee of obstacle-free success. Note index 1 anchors the
  exact chapter-63 Text clause in every locale. A new audit binds eighteen
  reviews and three zero-charge, zero-cost-cap treg receipts. Humanizer read-back
  repaired ambiguous conquest wording, German reliability phrasing, French
  transitivity, a Portuguese pair-of-four-horses contradiction and passive
  accounts examples. That turn completed eighteen manuscripts and thirty-six
  fresh Swift scripts, reaching 378 agent-edited chapter candidates across
  chapters 1 through 63, not independently approved chapters.
  Chapters 64-66 now preserve early attention, small beginnings, non-forcing,
  careful completion, hidden virtue and low-place political leadership. The
  chapter-64 heaped-earth reading is distinguished from its basket illustration;
  the directly consulted MOE dictionary places the accumulation example under
  third-tone lei, so the Chinese baseline's combined second-tone/gloss remains
  an independently reviewable issue rather than being copied as settled fact.
  The approved Chinese itself is unchanged. Chapter 65 keeps the unsettling
  making-simple/ignorant language and the ruler/people asymmetry. Anti-guile is
  this edition's chosen reading, not proof that every ignorance interpretation
  is wrong: Wang Bi's actual restriction of knowledge/desire is also named.
  Modern education/information/choice limits are editorial boundaries, not a
  claim that the ancient commentary proposes a modern emancipatory program.
  Hidden virtue matches chapters 10 and 51; reversal and return are retained
  without promising automatic harmony. Chapter 66 retains rank, burden, harm
  and willing support, not a modern election mechanism or guaranteed victory
  through performed humility. All three keep the baseline's concrete examples
  without blaming every loss on neglect. A new audit binds eighteen reviews
  and two zero-charge, zero-cost-cap treg receipts. A reporting assertion also
  exposed that two older group audits record selected corrections only; their
  digest links remain verified, but are not relabeled as per-chapter source
  approval. Humanizer read-back repaired German calculation wording, an Italian
  literal metaphor, Portuguese concord phrasing and Brazilian referents. That
  turn completed eighteen manuscripts and thirty-six fresh Swift scripts,
  reaching 396 agent-edited candidates across chapters 1 through 66. Independent
  native/source/audio acceptance stayed pending, with 15 chapters per locale
  still to complete at that point.
  Chapters 67-69 now preserve the three treasures, their courage/breadth/leader
  connections, the four capable military actors and the final grieving-combat
  image. The mother, team, parenting, resources, project, credit and relationship
  examples remain without making care a gender duty, a claim on others'
  self-sacrifice or a guarantee of leadership. The death/battle/Heaven formulas
  keep their ancient force and cosmic language; they are not recast as modern
  natural law or reliable victory forecasts. Wang Bi's actual taking gloss for
  qie, commander/non-contention explanations and mutual-concern reading of ai
  are distinguished from this edition's modern applications. Fu Yi's selected
  my-greatness, battle/array, no-enemy, image-order and matched-army variants are
  recorded rather than harmonized. The appended Lu Deming pronunciation layer
  is not attributed to Wang Bi. Cun/chi are retained without exact modern
  conversion, the sleeve/arm detail has located MOE lexical support, and equality
  of forces is an adopted scene rather than a necessary reading of xiang jia.
  Chapter 69's treasures match chapter 67, and its seriousness toward loss
  connects to chapter 31. No defeated party is judged less compassionate.
  Collective work does not give the leader all credit; restraint neither
  forbids legitimate anger nor requires accepting abuse. Humanizer read-back
  corrected literal unworthy-person wording, a French collective-success
  subject, an Italian retreat verb and Portuguese accord/referent phrasing.
  A reporting check that misplaced Heaven terminology in chapter 69 was
  corrected to chapters 67 and 68 without altering manuscripts to fit it.
  A new audit binds eighteen reviews and three zero-charge, zero-cost-cap treg
  receipts. That turn completed eighteen manuscripts and thirty-six fresh Swift
  scripts, reaching 414 agent-edited candidates across chapters 1 through 69.
  Independent native/source/audio acceptance stayed pending, with 12 chapters
  per locale still to complete at that point.
  Chapters 70-72 now preserve the easy-to-practise paradox, hidden jade,
  knowledge-limit reversal and threat/power warning in all six editions.
  Chapter 70's model-followers reading is identified alongside the actual Fu Yi
  and Wang Bi alternatives; no unlocated Heshang Gong lexical gloss is invented.
  Coarse cloth is not fixed exclusively to hemp, literary loneliness is not
  treated as established biography, and being misunderstood is not evidence of
  truth or an exemption from criticism. Chapter 71 corrects the baseline's
  mistaken four-character count without overwriting the approved Chinese file:
  the two formulas have three characters each. Its fault/illness wordplay and
  Heshang Gong's knowing-without-display reading remain visible, without false
  consensus, medical claims, infallibility or guaranteed permanent correction.
  Chapter 72 chooses the baseline's political dwelling/livelihood reading while
  distinguishing Wang Bi's quiet/restraint and Heaven-punishment glosses from
  Heshang Gong's heart/spirit interpretation. The university parallel page is
  verse evidence, not substituted for the separately read actual commentary.
  No universal pronunciation rule, duty to endure coercion, guaranteed loyalty
  or accountability exemption is inferred. Its self-knowledge link to chapter
  33 and modern workplace examples remain. Humanizer read-back made nineteen
  concrete wording changes across twelve files, including French conduct and
  non-practice wording, a synchronized French verse/quotation and more natural
  contrasts between alternate readings. Portuguese regional syntax and terms
  remain separately written. A consistency assertion also exposed a display-term
  distinction: chapter 1 explains lowercase dao as Caminho, while later chapters
  use Dao. The conceptual mapping is located, but final display-term uniformity
  remains pending; a case-sensitive check is not presented as native approval.
  Eighteen new pending reviews bind one audit and
  three zero-charge, zero-cost-cap treg receipts. All 306 review-to-audit links
  verify; 288 have explicit chapter findings and eighteen retain their older
  selected-issue group scope rather than being relabeled as full approval.
  That turn added eighteen manuscripts and thirty-six fresh Swift scripts,
  reaching 432 candidates across chapters 1 through 72, with nine chapters per
  locale remaining at that point. No new synthesis or heavy inference ran. The already
  completed authorized MOSS comparison checkpoint was hash-verified again;
  its unapproved status and unchanged 24 GiB reserve remain in force.
  Chapters 73-75 now retain both forms of courage, all four Heaven formulas,
  the wide-mesh net, the complete conditional execution passage and the three
  repeated political accusations. The sage's difficulty is not replaced by an
  infallible rule of safety. Wang Bi's attentive planning and the actual
  Heshang Gong moral-retribution reading are distinguished from a physical law
  or a guarantee that every injustice receives observable punishment. The
  frozen Fu Yi silent wording differs from the selected relaxed wording;
  its own displayed net line is not used to guess an unrendered glyph on the
  separate university verse page. Chapter 73's note keeps index 2 and an exact
  native Text anchor in every locale. Chapter 74 preserves the frightening
  hypothetical instead of deleting it or treating it as an independent call
  to kill. Heshang Gong's Heaven/seasons and Wang Bi's hatred-of-inhumanity
  commentary are actually located; professional-executioner consensus is not
  invented. The master woodworker warns of harm without guaranteeing every
  tyrant's visible punishment. Rules and procedures remain modern applications,
  not a fabricated ancient legal code or a reason to defer protection.
  Chapter 75 keeps the selected upper-lavish-living wording found in the
  consulted Wang Bi text. Heshang Gong's no-upper wording and people's own
  pursuit interpretation, and Fu Yi's doubled sheng/final-gui variants, are
  recorded rather than harmonized. No single-cause famine model, universal
  anti-rule doctrine, invented consensus about other thinkers, or neglect of
  legitimate needs and health care is adopted. Humanizer read-back makes
  twenty-eight wording replacements across eleven files, including a German
  double negative, French courage wording, Spanish disregard-of-death phrasing,
  tax-consumption clarity and Portuguese regional language. Two reporting
  assertions were narrowed to allow actual German inflection and a proper-name
  compound, without changing manuscripts just to satisfy the checks. The new
  source audit binds eighteen reviews and three zero-charge, zero-cost-cap
  treg receipts. All 324 review-to-audit links verify: 306 match explicit
  chapter findings, and eighteen retain historical selected-issue group scope.
  That turn added eighteen manuscripts and thirty-six fresh Swift scripts,
  reaching 450 candidates across chapters 1 through 75. Six chapters per locale
  remained then, along with independent source/native/audio and device acceptance.
  No new audio synthesis, heavy inference, cloud audio upload or release mutation
  occurred; the queue stays empty and the 24 GiB provider reserve unchanged.
  Chapters 76-78 now preserve the body/plant life-death comparison, selected
  military/tree formulation, bow adjustments and redistribution contrast, water
  image, knowing/practising gap, shame/calamity titles and reverse-sounding words.
  Chapter 76's selected perishing/breaking wording is distinguished from the
  actually read Wang Bi not-victorious/wood-bing and Heshang Gong/Fu Yi wood-gong
  variants. No newly inspected silk facsimile supports the older attribution,
  so it is not repeated as established. The literal root/branch and large/small
  arrangements remain alongside the edition's further flexibility/trend reading;
  upper/lower is not restricted to a single abstract interpretation. Bodily
  metaphors are not medical tests, disability judgments or guaranteed outcomes.
  Chapter 77 keeps all four bow adjustments and the sharp political contrast.
  Heshang Gong's usable adjustment and poor/weak versus rich/strong reading,
  and Wang Bi's filling-lack/preserving-emptiness gloss, are located. No certain-
  hit archery mechanics or automatic social redistribution is asserted.
  Non-appropriated merit connects to chapters 10 and 51, without excluding honest
  documentation, visible responsibility or others' credit. Chapter 78 retains
  the water image without universal dam-collapse or winning guarantees. Its
  ruler titles receive bounded lexical context from the MOE state-name entry,
  not an imported dictionary article. Heshang Gong's fault/calamity reading is
  distinguished from literal causation of every disaster or innocent guilt.
  Team and child-care examples keep protection, correction and fair responsibility;
  trust is not owed in exchange. Contrary-sounding words are not a truth test.
  The stable note index 2 exactly anchors each native closing sentence.
  Humanizer read-back makes twenty-one wording replacements across fifteen files,
  simplifying repeated caveats and bow explanations, repairing German success/
  water syntax and an Italian negation, and removing formulaic suffering-payment
  closers. Portuguese regional usage remains separately written. The new source
  audit binds eighteen reviews and three zero-charge, zero-cost-cap treg receipts.
  All 342 review-to-audit links verify: 324 match explicit chapter findings and
  eighteen retain historical selected-issue group scope. That phase added eighteen
  manuscripts and thirty-six fresh Swift scripts, reaching 468 candidates across
  chapters 1 through 78. Three chapters per locale remained then. Full-edition term
  uniformity, independent source/native approval, audio and device acceptance
  remain pending. No new synthesis, heavy inference or production mutation ran.
  Chapters 79-81 now complete the six-locale candidate coverage. Chapter 79 keeps
  residual resentment, the left-contract image and both virtue clauses. The
  creditor-left reading is not made a universal historical rule. The MOE's old
  tax sense is distinguished from Wang Bi's fault-inspection and Heshang Gong's
  contractual-fidelity comments; no consensus is invented. Mediation, protection
  and legitimate rights remain, without guaranteed reward or blame for suffering.
  Chapter 80 retains all nonuse pairs, knot cords, four ordinary satisfactions
  and neighboring non-visits. Heshang Gong's group segmentation and agricultural
  tools are not misreported as a weapons-only gloss. Today's voluntary simplicity
  is distinguished from the ancient ruler-directed return and restriction, not
  used to require deprivation, forced immobility or rejection of useful technology.
  Chapter 81 preserves all three opening contrasts and both doing/giving-more
  clauses. Displayed erudition and inner fullness remain adopted readings, not
  undisputed lexical facts or unanimity among the old commentators. The source's
  erroneous six-character claim is corrected in the audit; internal correction
  prose is removed from the reader-facing ending. No exact whole-book length,
  authenticated final words, automatic repayment or physical no-harm law is claimed.
  All six note index2 anchors exactly match Text. Humanizer read-back makes
  twenty-two replacements across thirteen files, including two French meaning
  errors, German closing scaffolding and literal Portuguese metaphor/verb choices.
  The separate source audit binds eighteen reviews. Five zero-cost-cap treg
  receipts retain three ten-row results, one capped miss with a null envelope
  and two irrelevant dictionary rows; the latter are not supporting evidence.
  A sanitized quality report was received as feedback7808, without manuscripts.
  This final phase adds eighteen manuscripts and thirty-six fresh Swift exports;
  together with chapters76-78, this goal turn adds thirty-six and seventy-two.
  Coverage reaches 486 candidates and 972 scripts across all 81 chapters in each
  of six locales. All 360 review-to-audit hashes verify: 342 explicit chapter
  findings and eighteen historical selected-issue group links. Complete coverage
  does not establish full-edition term consistency, independent native/source
  approval, narrator approval or device acceptance. No new audio synthesis, heavy
  inference, cloud audio upload or store/price/R2 mutation occurred in that turn.
  A full primary-reading surface audit subsequently found 114 Dao-name
  occurrences drifting from the chapter1 native name across 56 manuscripts:
  five Spanish, five Italian and twenty-three in each Portuguese edition.
  Text now consistently uses Camino, Via and Caminho in those passages. German
  Weg and French Voie required no corresponding correction. Explicit discussion
  of the Chinese word dao remains in Reflection, including chapter1's explanation;
  a primary-Text check is not misrepresented as a ban on philological vocabulary.
  Humanizer read-back keeps the native phrasing and Italian article/gender changes;
  178 strings include the matching quotations and six chapter25/40 note anchors.
  All 56 reviews bind their previous manuscript/review hashes and the new term
  policy. One hundred twelve fresh Swift script revisions use separate v2-native-
  terms directories, leaving all older exports and the sealed manuscripts intact.
  The before/after inventory changes from 114 to zero competing reading-name
  tokens across 486 chapters. It neither approves semantic equivalence nor claims
  that all contextual Reflection terms have been reviewed.
  Fourteen new tests cover scoped aliases, Unicode offsets, whole-word boundaries,
  partial coverage, refusal of approval and read-only behavior. Two failing cache
  identity regressions also showed that imported term guidance/policy was missing
  from the generated-content identity. The identity now binds the loaded policy,
  actual edition guidance and terminology implementation; pipeline v6 prevents
  reuse of the older generation identity. The original red logs are retained.
  An intermediate zero-context review patch malformed sixteen metadata files.
  The checker rejected them before any acceptance; exact whole-file patches
  restored all 56 reviews to their hash-pinned proposals. The failed checker log
  and repair diagnostic remain. The final complete checker again passes all
  486 manuscripts and 972 current scripts. No new speech synthesis or heavy
  inference ran, no voice was approved, and no production/store/price state changed.
  Their NAS review records retain source/chapter/script hashes and explicitly
  set humanApproval and readyForApp to false. Cross-pilot read-back also caught
  a case mismatch in German chapter 1's note anchor. It now matches the exact
  Text substring. The old manuscript and audio-package provenance remain intact;
  a v2 script export updates the source hash without changing spoken text.
- A read-only editorial pilot checker now verifies exact quotation/note anchors,
  Chinese-source and manuscript digests, app reading order, complete segment
  coverage and recomputed script hashes. It rejects stale/replayed exports and
  refuses to interpret pending checks as release approval. Nine new tests passed
  after a failing initial run; all 486 manuscripts and 972 Swift
  script exports pass the mechanical checker. These are 486/486 agent-edited
  chapter candidates for the six new editions, with none release-approved.
- One hundred fifty-one Python pipeline tests pass, including eight MOSS restoration/runtime
  guard tests and a separate regression excluding English control prose from
  MOSS generation options. Both additions first failed before implementation.
  Twenty additional tests cover configurable same-text auditions, metadata-pinned
  audit selection, rejection of inconsistent comparison diagnostics, and complete
  pending-pilot script preparation, plus the observed early-EOS rate diagnostic
  and shorter text chunks. Each group first failed before implementation.
  Nine further tests cover exact source-frame ranges, ASR-only timestamp offsetting,
  preservation of recognition gaps/errors, no expected-text prompts, NAS-only
  sources and real-number timestamp subtypes. The initial real segmented run
  rejected NumPy float64 timestamps because of an overly narrow type check; a
  failing regression preceded a numeric-type fix. Time bounds stayed unchanged,
  and the failed attempt/raw transcripts remain intact. Its pinned v5 replacement
  completed both initial long recordings and all six full pilot audit groups.
  Fifteen pairwise-listening tests cover region/voice-label blinding, structured
  observations, both source orders, identical-audio ties, source/PCM digests,
  bounded NAS-only WAV input and rejection of answer-bearing requests. An
  initial red test run preceded the implementation. Fourteen further terminology
  and cache-identity tests have a retained missing-module red run and two later
  failing cache-identity regressions before implementation. Fourteen speech-signal
  control tests also have a retained red run before implementation. Seven loopback
  fixture tests have a separate retained red run. Nine packaging-provenance and
  finite-timestamp regressions retain their failing initial run. Ten Reflection-context
  inventory/decision tests and a strengthened generation-guidance regression also
  retain failing initial runs. All 151 tests pass under
  both the system Python and the actual observer's Python 3.12 environment.
  An earlier portable Swift run reported 53 narration cases: 52 passed and the
  external NAS-specimen fixture was explicitly skipped without its environment
  setting. The current configured macOS run enables both the real HTTP fixture
  and an existing NAS AAC specimen. The latest full run has 62 narration, six
  localization and five design-token tests passing with no skips. Three localization
  tests each run six parameterized locale cases. Separate specimen checks decode real NAS AAC files with
  AVAudioPlayer; injected-device tests exercise the reader facade and clock-
  driven highlighting. These checks do not establish naturalness or accent.
- The complete iOS app and its test targets compile for arm64 simulator, as do
  the Audio and ReaderFeature test targets. No simulator runtime is installed,
  so this is not execution of the complete app/UI test suite on iOS. The local
  development artifact is still 1.0.0 (5), not a release candidate.
- Downloads require consent before network work, preserve verified chunks and
  their network choice across relaunch, reuse trial assets after unlock, and
  reject late callbacks from replaced transfers. Both cancellation and late
  HTTP completion regressions were reproduced with failing tests before fixes.
- The same explicit preparation boundary now covers the existing English voice.
  Fresh launch/prefetch starts no network work. Size/version-scoped Wi-Fi or
  cellular consent survives relaunch; existing local installations and completed
  verified chunks recover without another download. Denial cancels pending
  reading/preview intent. Retry and late chunk callbacks cannot bypass the
  underlying authorization gate. Reader/Settings prompts and their late dismiss
  callbacks are bound to the originating purpose and consent ID. Actual modal,
  background URLSession and radio-switch behavior still require device checks.
- Recorded playback uses the exact Swift reader segments and rejects stale
  scripts instead of falling back to English. Preparation completed while
  inactive waits for foreground; stopping or changing editions cancels the
  old play intent without cancelling an approved background download.
- Interruptions pause playback and preserve its clock/highlight. Automatic
  resume requires both a previously playing intent and the OS recommendation.
  User pause, stop, edition changes and headphone disconnects cancel that intent.
  Duplicate events, interrupted preparation and stopped-player resume are
  covered for both English and prerecorded paths. These are injected-device
  regressions, not physical phone/Bluetooth acceptance.
- UI copy now covers the main navigation, chapter labels, payment feedback and
  narration controls in all six new locales. Humanizer editing keeps the copy
  plain and removes internal model terminology. This is agent-edited copy,
  still awaiting native-language and small-screen review. A missing purchase
  product is no longer presented as proof of an unsupported account region.
- A diagnostic AAC + word-cue + resume-chunk specimen was generated entirely on
  the NAS: 25.84 seconds, 167,953 encoded bytes. It passed decoding, source-text,
  duration and file-digest checks. It is explicitly not approved for publication.
- The manually edited German chapter 1 Text now has an additional real synthesis
  specimen: 37.3 seconds, 243,016 AAC bytes, 0% independent ASR word error and no
  measured clipping. Its nine exact Swift speech segments and word cues passed
  the native decoder/contract suite. This remains an editorial preview, not an
  approved narrator or publication asset.
- All seven draft store localizations pass title/subtitle/keyword size checks.
  Public Apple API snapshots are only competition observations, not keyword
  search-volume or conversion evidence. Screenshots remain unfinished.

## Compute safety and remaining gates

The user-authorized queue restoration has been performed without reducing any
resource safeguards. The Omni observer now disables its unused talker through
the supported model API, clears its temporary cache and chunks prefill to 256
tokens. The guarded calibration completed with a minimum of 38.49 GiB available
memory and no swap growth; its 24 GiB execution reserve remains unchanged. The
isolated queue is manual with no safety latch. Subsequent local ASR and technical
quality jobs also completed. That checkpoint contained 20 completed jobs and the original
memory-guard failure retained. A quality-runner queue-envelope bug was reproduced,
fixed with a regression test, and retried in a new attempt; failed logs remain.

The initial chat-control-token outputs remain invalid. More importantly, the
memory-safe observer transcribed control speech but assigned identical perfect
quality scores even to a deliberately distorted/noisy recording. Both the tempo
and known-distortion calibration reports are retained as failures. These scores
must never approve a narrator. A separate offline UTMOSv2 predictor now runs with
pinned MIT-licensed weights, a clean reviewed source revision, an isolated NAS
runtime, weights-only deserialization and a strict complete checkpoint load.
It scored the untouched control 3.21 and the distorted control 1.52. Thus it
distinguished gross distortion, but the configured composite gate still failed
because the untouched synthetic control was below 3.5. The full 12-voice-sample
screen returned approximately 2.91–3.34. These are exploratory single-fold scores,
not human MOS or validated regional-language judgments; no narrator is approved.
The independent ASR, pace and full quality reports are retained together on NAS.
NISQA-TTS was not selected because the official weights carry a noncommercial
license. No audio has been uploaded to a cloud evaluator, and an automated
naturalness prediction must not be described as human listening or proof of a
native regional accent.

After the user's fresh memory/run instruction on 2026-11-06, two European
Portuguese chapter 1 Text auditions completed through new task-scoped providers
with a 24 GiB reserve. Ryan produced 39.62 seconds and Aiden 34.90 seconds.
The minimum available memory across synthesis was 42.56 GiB, with no swap growth
and no clipping measured in either file. The independent offline ASR audit also
completed with a 24 GiB reserve. Both transcripts substitute a for the source's
à at one of 89 word positions, producing 1.12% WER. This accent-mark difference
alone does not prove or disprove an audible pronunciation error. ASR word gaps
peak at 1.14 seconds for Ryan and 0.56 seconds for Aiden. These observations do
not establish naturalness or the requested regional accent, and no strict cue
package is promoted by ignoring the discrepancy.

The user then explicitly authorized restoring MOSS-TTS 8B and its tokenizer for
a same-text comparison. All 29 archived files (17,585,185,236 bytes) passed their
manifest SHA-256 checks, along with 24 recorded symlinks. Both original model
paths and both Hugging Face registration paths now point to the verified NAS
archive. No existing local path was overwritten and no large model was copied
to the local disk; historical archive notes and default profiles are unchanged.
The task-scoped MOSS runner checks the restored roots, dependency size/mtime,
companion link, mounted NAS, managed session and bounded non-silent reference
before loading models. Its provider pins the full verification report and
implementation and keeps the 24 GiB reserve. The first same-text comparison
(aa3699020226) completed without a protection stop: 59.14 seconds of audio,
minimum 27.32 GiB available memory and no swap growth. It nevertheless failed
content acceptance. Independent ASR found a repeated phrase and English style
control prose, with 24.72% WER. That original audio, request and report remain.

A regression reproduced the unsafe control-prose input. A new pinned provider
omits style prose and uses only the synthetic reference and language condition;
it reran the same complete text, not a shortened passage. Job 8467465c3a21
produced 33.94 seconds in 11.52 seconds including model/reference setup, with
minimum 30.51 GiB available and no swap growth. The initial run included cold NAS
loading and took 233.81 seconds; these timings are not an isolated model-speed
benchmark. Its full ASR has no English insertion or repeated sentence, but
recognizes Chamamu for Chamamos and a for à (2.25% WER). These discrepancies
remain unresolved rather than being filtered out or treated as acceptance.
Regional accent and naturalness are still unproven.

Same-text Ryan, Aiden and corrected MOSS diagnostic previews were linearly
gain-matched to approximately -23 LUFS without changing duration or words.
Sample-count equality and PCM16 residuals below half a quantization step verify
the gain-only processing. Offline single-fold predicted scores were 3.12 for
Ryan, 3.38 for Aiden and 3.18 for corrected MOSS. The control scores repeat
3.21/1.52, so the configured composite calibration still fails. No threshold was
relaxed. Candidate uncertainty overlaps, and these numbers do not establish a
native accent or a perceptual winner. Qwen Aiden remains the provisional
further-pilot baseline because the current full-text ASR has fewer unresolved
differences, not because a narrator has been approved. Neither these previews
nor a predictor score is a publishable narration pack.

The six-locale audition expansion completed another twelve Qwen recordings
through the unchanged 24 GiB provider. The copied NAS text snapshot is byte-
identical to the old male auditions. Independent offline ASR is exact for all
new candidates except German Vivian, which retains two word differences.
Italian Serena is faster (188 words/minute) and Spanish Vivian slower (99) than
the exploratory 100–180 band. These are diagnostic observations, not a universal
speaking-rate standard or subjective ranking. German Serena has exact ASR at
135 words/minute; Aiden remains content-complete on the other five short texts
at roughly 135–143. A source/hash/duration-checked four-voice report retains every
transcript difference and explicitly refuses narrator or regional-accent approval.

A new pending-pilot preparer verifies all eighteen manuscripts and real Swift
script exports before admitting thirty-six full Text/Reflection preview jobs.
Each pins its manuscript, pending review, app script and provisional narrator
selection. They cover chapters 1, 8 and 38 only (21,440 words in total), run
serially under the same 24 GiB guard, and do not change a default TTS profile.
The six German recordings completed first. Independent full ASR is exact for
chapter 1 and 8 Text; chapter 38 Text and the three Reflections retain differences,
including names/pinyin and ordinary words. These are not silently normalized
away for word cues. Only the two exact Text readings pass the strict cue preflight;
their AAC/cue/resume-contract outputs remain diagnostic specimens. Other locale
pilot jobs are now complete, but no complete narration catalog is approved.

The six French recordings also completed full ASR. Chapter 8 Text passes exact
cue coverage. The other readings retain differences, many involving French
homophones, silent plural endings or pinyin, which ASR alone cannot resolve.
Chapter 1 Reflection also has a much more serious completeness issue: its
88-word chunk at 292.4–302.8 seconds produced only 10.4 seconds of audio, and ASR
stops after its opening clauses before the next chunk starts. About fifty words
of that chunk are absent from the transcript. This is not treated as a harmless
spelling discrepancy or normalized away.

A separately pinned short-passage candidate provider targets 45-word chunks and
rejects a long passage whose expected word count/duration exceeds a conservative
270 words/minute. The observed 88-word/10.4-second case fails that regression.
This guard is only an early-EOS diagnostic, not proof of full spoken coverage;
complete ASR and listening acceptance remain required. It keeps the same 24 GiB
reserve, model, voice, generation controls and full source text. A new French
chapter 1 Reflection trial completed through this provider: 607.46 seconds of
audio in 108.28 seconds, 48 chunks, no clipping, and no chunk exceeding 181
expected words/minute. Its same complete source text is unchanged. The original
recording, metadata, full transcript and the unchanged original queued provider
remain intact for comparison. No global model/profile switch was performed.

The new French full ASR recognizes the formerly truncated passage, but skips a
different 18.88-second quote. Spanish chapter 1 full ASR also skips most of one
88-word chunk, even though its waveform is 39.28 seconds long. Lossless PCM
frame slices of those two exact chunks were rechecked independently, without
expected-text prompts. Both isolated transcripts recover the missing content;
remaining differences are names/transliteration and orthographic homophones.
Thus these two later gaps are long-recording ASR losses, not established TTS
omissions. Their source/frame/hash provenance and both kinds of transcripts
are retained. A separately pinned source-chunk auditor now decodes each bounded
TTS chunk and merges timestamps with checked exact frame offsets. Expected text
is never provided to the recognizer; gaps and mismatches remain in the report.
It writes raw and merged transcripts into a new attempt, leaving the original
full-recording ASR untouched. The original French
10.4-second premature-EOS failure is a separate issue and remains preserved.
Strict cues and release approval are still withheld where differences remain.

All thirty-six original preview recordings plus the French short-passage
revision have now completed the source-chunk audit. For the initial long-recording
comparison, Spanish chapter 1 Reflection WER changes from 6.50% to 2.02%, and
corrected French from 6.18% to 4.65%, on identical audio. The recovered passages
confirm the full-recording recognizer's omissions, not an improvement in speech
from re-transcription. Remaining differences include names/pinyin, number forms,
homophones and ordinary words; no alias list or accent-stripping rule hides them.
Ten recordings pass the strict character/coverage/timestamp cue preflight and
have diagnostic AAC/cue/resume-contract packages (2,724,776 audio bytes across
423.66 seconds). All ten pass full ffmpeg decoding and prepare in AVAudioPlayer
with the expected duration. These are format/clock checks, not subjective listening
or physical iPhone acceptance, and their publication flags remain false.

The current assistant tool interface cannot consume audio directly, and the
existing local perceptual scorers have not passed their complete calibration
gates. No direct auditory verdict or native-accent approval is claimed. A
nonblocking user question requests permission for a few non-personal cloud-audio
quality checks, capped at US$0.50, without cloud synthesis or full-book uploads.
No audio has been uploaded. treg catalog discovery found synthesis tools but no
appropriate audio-understanding endpoint; generic capability request 2537 is
registered without project files. Content/engineering work continues while that
additional quality-check authority remains unconfirmed.

A separate local two-audio control trial has now completed through the shared
queue, without changing any existing provider or default model. The installed
processor declares multiple-audio support; the trial checks this explicitly,
disables the unused talker and keeps the 256-token prefill and 24 GiB reserve.
Its four blinded cases contain clean/degraded, degraded/clean and each identical
pair. The model receives no control answers, model/voice labels or regional
target. The source WAV bytes and their PCM hashes are pinned independently.
The compute job completed, but the separate calibration failed: only three of
four cases passed. Both identical pairs were ties and the reversed pair favored
the clean recording. In the other order, the model called the injected noise
flowing water and preferred it for thematic coherence with the spoken passage.
This semantic preference cannot establish a quality advantage. The raw answers
and failed result remain intact; no scoring threshold was relaxed and no
narrator was approved. The actual run lasted 211.61 seconds including cold
model loading, with a minimum of 30.71 GiB available and no swap growth. It is
not a TTS-generation speed benchmark. The queue returned to empty with no
safety latch. No cloud audio upload or full-book production synthesis occurred.

If a new safety latch occurs, honor it. The earlier restore authorization does
not authorize lowering thresholds or bypassing a new trip through another
queue, process or API. All heavy work, including CPU neural quality screening,
continues through the shared exclusive inference session.

A separate speech-signal-only protocol now distinguishes unwanted noise,
clipping and broken timing from thematic atmosphere. Its prompt and control
files were frozen before inference. Three existing chapter1 Text recordings
in German, French and European Portuguese have their original queue-output
digests reverified. Twelve-second excerpts produce three clean controls and
three independently documented perturbations: zero-dB added-noise SNR, more
than 25% hard-clipped samples before gain matching, and inserted silent gaps
without deleting the retained excerpt frames. Both orders and both identical
pairs for each group make twelve cases. Expected text, clean/degraded labels,
voice names and regional targets remain outside the observer request.

Job 3cf6f80ed6a6 ran once through the new task-scoped 24 GiB provider. The worker
had already started the enqueued job before an explicit-start precondition was
checked; no duplicate start or retry occurred. Initial relative-path CLI
registration/enqueue errors were corrected with absolute paths, and their
diagnostics remain. The actual inference attempt lasted 255.50 seconds before
the guard stopped it for insufficient available memory. Eight observations were
written; four are absent. The result reports no swap growth and a recorded
minimum available-memory field of 24.203 GiB. The guard's low-memory reason is
retained independently rather than using that sampled statistic to claim a
completed safe run. Its owned process group is gone, the job is terminal failed,
the task queue has a safety latch, and it has not been restarted.

All eight observed preferences were ties. Three non-identical pairs already
have the wrong preference, so the frozen all-required-cases gate cannot pass
even if the missing four were correct. This is a partial rejection, not a
completed twelve-case calibration. The real calibrator refuses the incomplete
input and writes no acceptance report. No prompt or acceptance criterion was
changed after observing these results, and no remaining case was regenerated.

A non-neural CPU-only probe checks the installed input assembly without loading
model weights or clearing the latch. All three pairs have two distinct log-mel
feature rows and two correctly sized audio-token spans. Reversing the paths
reverses the feature hashes. The token spans are 156/156 for the German and
French pairs and 156/243 for the Portuguese timing pair. This rules out simple
second-input loss at the processor boundary; it does not prove neural encoder
or attention behavior. The current local comparison stack remains unfit to
approve naturalness, regional accents or a narrator. The original failed
thematic-preference trial and all raw new observations are retained unchanged.

A fresh capability-only treg catalog search returned five voice-generation
tools, not tools accepting recordings for quality assessment, despite a strong
match label. The existing audio-understanding request2537 is not duplicated.
Sanitized quality feedback7822 reports the matching issue without project files,
manuscripts or audio. No provider evaluation/generation was called, no audio was
uploaded, and cloud quality-check authority remains pending. The new fourteen
control tests pass under both Python environments; portable Swift still has
52 named narration passes, one explicit skip and three localization passes.

The subsequent delivery check does not use neural inference. Seven macOS-only
integration cases run the actual BackgroundRemoteModelTransferDriver and the
real recorded-download coordinator/cache against a loopback HTTP server. A
test-only adapter rewrites logical HTTPS destinations to 127.0.0.1; production
manifest HTTPS validation and the production driver remain unchanged. Wire
logs cover bounded Range headers, a deliberately truncated connection, HTTP200
full-object fallback, malformed Content-Range, a changed ETag, corrupt payload
bytes, transient503 and terminal404 responses. These are deterministic binary
transport fixtures, not playable narration or a production language catalog.

The first real connection-drop case reproduced stale total progress: 65,536
verified bytes plus 1,024 discarded network bytes still appeared as 66,560 while
waiting for retry. The data itself resumed correctly. Two new unit regressions
reproduce the same stale count after a lost connection and a failed chunk hash;
the existing404 regression was strengthened to cover an error response body.
All three first fail before the fix. Retrying and terminal failure now refresh
the durable/in-flight totals before publishing their waiting/failed state.
No retry limits, chunk hashes, consent checks or response validation were relaxed.

All seven wire cases then pass, and each passes another three independent
loopback runs. The full configured Swift run also enables the real NAS AAC
decoder fixture: 65 named passes, comprising 62 narration and three localization
tests, with zero skips. These are unique-test counts; the additional 21 repeated
wire executions are not counted as new tests. The fixture server has seven
Python tests, bringing both Python environments to 132 passes. An arm64 iOS
Simulator build-for-testing of DaodejingReader and its test targets succeeds
with signing disabled. No simulator runtime is installed, so the iOS tests were
compiled rather than executed. Real iPhone background relaunch, TLS/R2 access,
Wi-Fi/cellular changes and interruption acceptance remain open. The local
compute latch remains intact; this turn performs no neural inference, no new
TTS synthesis, no cloud audio upload and no store/price/R2 publication change.

The subsequent audio-UI accessibility pass follows Apple's
[button target guidance](https://developer.apple.com/design/human-interface-guidelines/buttons),
[Dynamic Type guidance](https://developer.apple.com/design/human-interface-guidelines/typography)
and [contrast guidance](https://developer.apple.com/design/human-interface-guidelines/dark-mode).
Both recorded and English on-device bars now expose the action a tap will take:
cancel preparation, start prepared narration, pause, resume or stop. Seven added
six-locale copy rows also cover playback progress, voice selection and the narrator
fallback. Progress is a localized bounded percentage, including invalid-value guards.
Three new copy/behavior tests have a retained missing-implementation red run.

Icon labels contain 44-by-44-point hit regions without enlarging their circular
artwork. The bars place status/progress above controls at accessibility text sizes;
status labels scale and wrap rather than shrink. Download consent text scales,
large accessibility sizes use the scrollable large sheet, and the storage control
row falls back to a vertical layout when its translated labels do not fit.
Decorative imagery is excluded from VoiceOver and the two download headings are
marked as headings. These are implementation changes, not a completed device audit.

Declared sRGB checks exposed low small-text contrast in the old gray labels and
ornamental gold on light cards. These four audio views now use existing body ink
and a separate readable gold token, leaving the global ornamental palette intact.
The new gold reaches about 5.06:1 on the declared light card and 7.35:1 on the dark
card; body ink is over 7:1. A new native color-resolution test checks both real
AppKit appearances, including alpha-composited card colors and preparation-button
foreground/background. Its UIKit branch compiles in the iOS test target but has
not run on iOS. An initial expanded-harness compile failed because it omitted the
existing DesignSystem namespace source; adding the actual source, not a stub,
resolves that harness error. The failed log is retained separately.

The final configured macOS run has 73 named passes: 62 narration, six localization
and five design-token tests, with no skips. Four tests are newly authored; the four
older design-token tests are newly included in this portable harness, not new
product tests. DaodejingReader and DesignSystem iOS build-for-testing both succeed
for arm64 with signing disabled. No iOS runtime is installed, so no rendered
six-language layout, VoiceOver focus order, actual touch target or notification
acceptance is claimed. Two official-document searches cost zero and uploaded no
project files or recordings. No inference or TTS synthesis ran; the existing
memory latch and all release gates remain intact.

The next packaging pass tightens input identity rather than weakening exact
transcript coverage. Its initial regressions show that NaN/infinite, boolean and
string timing values could enter the old cue builder; invalid source timing could
also be hidden when the app's segment list replaced the original chunk ranges.
The command did not previously bind its ASR file to the input WAV/metadata hashes.
Nine new tests first fail, then pass after these checks are implemented.

New packaging requires the actual Swift app-script export and NAS-resident
inputs. Independent chunk-ASR must identify the exact audio and metadata hashes,
declare no expected-text prompt, identify the matching language, and carry the
same source-frame ranges and per-chunk timestamp offsets. WAV sample rate and
frame-derived duration are checked again. Every ASR segment/word must have finite
numeric timestamps within its pinned chunk. All four input identities are checked
again after AAC encoding, before a reading contract is written; the audit records
the source transcript and script file digests. Output JSON refuses NaN values.

The stricter preflight is rerun on all 37 original pilot recordings, without
loading an inference framework. Every source identity and current pilot script
matches. The same ten readings pass exact cues and the same 27 retain text
differences. A NAS review index locates 236 affected synthesis chunks and 570
word-difference operations with source-frame/time ranges and original/recognized
context. These are ASR review differences, not 570 established TTS defects or
permission to substitute different words. No accents, names or omitted passages
are normalized away to obtain a passing cue sheet.

Ten fresh diagnostic packages produced by the hardened command are byte-identical
in audio, cues and reading contracts to the earlier ten packages. They remain on
NAS and explicitly unapproved. Four real CLI fault injections (wrong audio hash,
wrong metadata hash, NaN word time and prompted ASR) all fail before creating an
output package directory. Both Python 3.14.7 and the actual TTS/observer Python
3.12.13 pass 141 tests. The complete configured Swift run still passes 73 named
tests with no skips, now using the newly packaged longer Italian chapter38 AAC
specimen. Source/hash/cue/native-decode checks are also repeated against all ten
packages; these are fixture executions of one existing test, not ten new tests.
No new TTS synthesis, neural inference, narrator approval, full-book publication
or store/price/R2 change is made.

The following content pass reviews all 216 Reflection Dao/Tao occurrences across
486 manuscripts. Forty-eight remain because they explicitly name Chinese words,
expressions, textual variants or the Dao Jing part-title. In particular, dao kua
and dao yu in chapter53 name expressions about robbers, not a competing name for
the Way. The other 168 running-prose uses now follow each edition's native Text
name. This revises 142 strings in 56 manuscripts: five Spanish, five Italian and
twenty-three in each Portuguese edition. German and French prose is unchanged.

Humanizer read-back preserves the arguments and quoted Text. Italian changes
include the articles, feminine agreement and pronouns required by Via. Both
Portuguese chapter48 introductions now say that practicing the Way reduces
excess, rather than suggesting that the Dao itself becomes smaller. The approved
Chinese chapter48 overview and its first explanatory paragraph supply that
distinction; no new source fact or general promise of success is added. All
primary Text, paired passages, note anchors and the Chinese mother manuscript
remain unchanged.

A separate read-only inventory binds every editorial decision to the exact
chapter and Unicode paragraph, including offsets that are not audio cues. It
rejects missing, repeated or stale decisions and refuses semantic/native/release
approval. The frozen before inventory has 216 explicit decisions (168 revisions,
48 retentions). The after inventory has 48 retained occurrences, rebound to the
current manuscript identities. This completes the scoped Dao-name context pass,
not every philosophical term or an independent native-language audit.

The generation guidance now also uses the native name in ordinary Reflection
prose while preserving explained Chinese expressions, homophones and book titles.
The existing policy/guidance-aware cache identity changes accordingly. Before
the review metadata is updated, the mechanical checker correctly rejects the
revised chapter as stale. One hundred twelve new exports from the actual Swift
segmenter use separate v3-reflection-terms directories. All 56 primary Text
script digests are unchanged; every Reflection digest changes. Prior exports
and manuscript/review snapshots remain available. All 486 candidates and 972
current scripts pass the final mechanical checker; none is release-approved.
Both Python environments pass 151 tests, and the configured native/HTTP/AAC Swift
run passes 73 named tests with no skips. No new speech synthesis is part of this
editorial pass.

After fresh memory authority, one new MOSS French chapter1 Text comparison and
its independent source-chunk ASR complete in the isolated queue. Synthesis takes
181.46 seconds including model loading for 36.58 seconds of audio. Its minimum
available memory is 30.63 GiB, and measured swap growth is zero. The separate
ASR job takes 4.51 seconds, reaches a 43.80 GiB minimum available-memory reading
and also has zero swap growth. All generated media remains on the NAS.

The candidate uses the same current French Text as the Qwen Aiden baseline and
a source-pinned synthetic Aiden reference, not a native French human recording.
Independent ASR reports 2.22% word error versus the earlier baseline's 4.44%; the
new differences are two mystère/mystères spellings. These are text diagnostics,
not evidence of a perceptual or accent winner. Exact word-cue coverage still
fails, so no cue sheet or app package is promoted. Gain-matched previews preserve
the original frames, timing and speed. The user-authorized lower memory reserve
does not change the default model, narrator approval, cloud-upload permission or
release gates.

The next ASO pass adds an isolated, unpublished metadata bundle for English US,
English UK, German, French, Spanish Spain, Italian and both Portuguese locales.
It contains names, subtitles, promotional text, descriptions, release notes,
keywords, localized permanent-IAP text and six caption plans per store locale.
The Italian store identifier is it, while the reader edition remains it-IT.
English UK metadata points to the existing English reader. Seven reader editions
are six languages, not seven; Portuguese Portugal/Brazil remain separate editions.
These drafts describe the complete target release, not the currently public app.

The proposed German/French names use Tao Te King before the retained Chang Dao
brand. Other titles retain Tao Te Ching. The earlier public Apple search snapshot
supports those observed spellings only, not keyword volume or expected conversion.
Irrelevant search results do not count as competitors. Names are proposals until
App Store availability and native copy checks pass.

Current official references specify 30-character names/subtitles, 170-character
promotional text and 4000-character plain-text descriptions. Apple's
[Connect field reference](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information)
specifies 100 bytes for keywords, although its product-page overview says 100
characters. The draft uses the stricter UTF-8 byte budget. IAP names/descriptions
are bounded to 30/45 characters. All planned keyword lists are at most 71 bytes.
The linter uses conservative UTF-16 lengths, NFC and visible plain text, and
rejects hidden controls, placeholders, embedded prices and duplicate name terms.

Humanizer read-back removes vague promotional language and literal constructions,
keeps the Portuguese regional wording distinct, and does not assert human voices,
native accent acceptance or medical benefits. Public text explains download
consent, offline listening only after preparation, shared five-chapter choices
and the existing permanent purchase. No fixed regional price is embedded.
Forty-eight caption plans are not captures: no device image, playback state or
rendered text fit has been manufactured or accepted.

Twenty-six new tests have retained missing-implementation and numeric-boolean
red runs. The implementation accepts only draft status and leaves uploadAllowed
false even when its mechanical checks pass. Python 3.14.7 and the actual TTS
Python 3.12.13 each pass 177 tests: the earlier 151 narration tests plus 26 store
draft tests. Native app sources did not change, so no new iOS build, simulator
execution or device acceptance is claimed. The failed local listening controls
remain unusable for approving a narrator. One zero-cost routed reference search
retains its receipt; only a public documentation query was sent, without audio
or manuscripts. Fastlane metadata, live store fields, R2 and pricing are unchanged.

The following Settings/download pass finds a source-level edition-switch defect:
the view's task identity included chapter grants but not the language. Switching
between recorded editions with the same five chosen chapter IDs could leave the
previous edition's plan and size on screen. The old confirmation sheet also read
live view state instead of retaining the language/chapters/size that it presented.
This is an unreleased multilingual-flow defect, not a new report about the public
English-only app.

Settings now uses an edition-and-chapter selection with unique plan generations.
It ignores late results, including an old result after switching away and back.
An open consent retains an immutable language, chapter set and byte estimate;
changing edition or grants dismisses it rather than expanding its authorization.
The app checks that identity again before accepting. Hidden or cancelled Settings
scans cannot revive an invalidated plan. The six-edition scope test uses chapters
7, 24, 42, 69 and 81, including distinct Portugal/Brazil consent scopes.

Every prerecorded-download caller must now supply its approved additional-byte
estimate. The downloader rescans the cache and rejects a larger estimate before
changing the ownership journal or starting a network transfer. A cancelled caller
also fails before admission. This is a check of estimated missing asset bytes at
admission, not a lifetime network-usage cap or a claim that retries cost no data.
If playback loses a previously cached file while its consent is open, the session
shows a fresh estimate and asks again without starting the larger request first.
Settings has a new six-locale message for the same situation. Previously accepted
background downloads retain their normal durable resume behavior.

Thirteen new runtime tests accompany the change. Thirty older direct-request
fixture calls now pass explicit test consent; the upgrade/reuse test uses the
actual six-byte remaining plan rather than an unbounded fixture allowance.
The configured macOS run passes 86 named tests, with no skips: 75 narration,
six copy and five design-token tests. It includes native loopback transfer faults
and the real NAS AAC decoder fixture, not iPhone network or listening acceptance.
Both Python environments still pass 177 tests. Tuist regenerates the actual app
project, and arm64 iOS build-for-testing succeeds for DaodejingReader and Audio,
including the new AudioTests source. Signing is disabled. No simulator runtime
is installed, so the iOS tests compile but do not execute and no rendered Settings
sheet or physical-device result is claimed. No speech synthesis, cloud upload,
store change, R2 publication or price change occurs in this pass.

A chapter-1 read-back compares all six complete candidates against the fixed
Chinese manuscript. Both the nameless/named and wu/you divisions remain visible
in Reflection, as do the desire-based and intentional-view alternatives. Only
the German Text's third passage and its matching quote change: Darum and stets
restore the causal and sustained wording, and suchen ... zu erkennen retains
the chosen intentional reading. The other five manuscripts, all six plain
meaning sections and note references remain byte-identical to the retained
pre-edit copies. The Humanizer pass preserves the philological discussion and
does not manufacture edits to otherwise acceptable prose.

Sima Guang's chapter-1 gloss and the Wang Anshi passage transmitted in Liu
Weiyong's collected commentary support retaining those named attributions.
The same collection supports the alternative Heshang Gong desire reading and
Wang Bi's warning against fixing xuan as a definitive name. Modern punctuation
on a transcription site is not evidence of ancient punctuation. The short
Wang Linchuan ji essay titled Laozi is a different work and is not used to prove
the quoted chapter-1 gloss. The chang/heng naming-taboo account remains a
qualified traditional explanation, not a newly established critical collation.
The source audit retains precise URLs, scope limits and pending approval flags.
Two primary-text HTTP captures include visible target passages; three routed
discovery searches cost zero and upload no audio or manuscript. A sanitized
catalog TLS failure report is acknowledged as feedback 7929.

The freshly compiled app segmenter exports a new German script version with
8 Text and 128 Reflection segments. Historical German audio is not rebound to
the new script hashes. A focused check fails on the old wording and passes on
the scoped correction. All 486 pending manuscripts, 486 review records and 972
Swift script exports pass identity, layout and exact-reference checks. Python
3.14.7 and the actual TTS Python 3.12.13 each pass the same 177 tests. This is
agent/source and mechanical evidence, not native-human, accent or naturalness
acceptance. App sources are unchanged; no new app build or device result is
claimed. The queue remains empty with 94 completed jobs, and no new inference,
cloud audio upload, full-book synthesis, store, R2 or pricing change occurs.

A cache-repair regression pass reproduces two unreleased flow defects. An
already owned file could disappear or fail its digest check while the in-memory
verified-byte count still treated it as complete. Re-preparation then displayed
100 percent until each missing file reached the transfer queue. Separately, a
play intent whose accepted download finished in the background could keep
waiting indefinitely if an asset was lost before foreground activation.

Cache inspection now reconciles selected files' installed and partial byte
counts. It updates observed progress but neither grants ownership nor persists
or starts a repair request. It preserves a newer transfer/removal observation
made while the cache actor is being queried. A missing file cannot retain a
ready status, and shared content hashes count once across chapters/editions.
The playback session checks pending files for the exact chapter and mode, not
the whole edition. If its accepted work is complete but no longer usable, it
shows a fresh size/network consent instead of waiting or spending data again.
Existing pending, failed and paused transfers retain their retry/resume behavior.

Four new named Swift tests cover removed and same-size-corrupt files, preserved
partial chunks, planning without network or repair-journal admission, shared
progress across all six editions, and the background-completion/cache-loss
play intent. Existing unlock/reuse coverage now also distinguishes one reading
from another pending chapter. The first complete run catches a duplicate-key
trap in the new bookkeeping when readings share an installed timeline; the
implementation uses content-hash assignment before the final full-suite runs.
No release artifact or checkpoint treats that interrupted test run as a pass.

The final configured macOS suite passes 90 named tests twice, with no skips:
79 narration tests, six localized-copy tests and five design-token tests. The
runs include the real loopback URLSession faults and a NAS AAC decoder fixture.
Both Python environments retain 177 passing tests. Final unsigned arm64 iOS
build-for-testing succeeds for DaodejingReader and Audio. The added AudioTests
sources compile in the initial test build and remain unchanged for the final
build. No iOS simulator runtime is installed, so no iOS test execution, visual
layout, physical background survival or listening acceptance is claimed.
No new neural task, narrator approval, full-book synthesis, cloud audio upload,
store change, R2 publication or production price change occurs in this pass.

The chapter-8/chapter-38 pass reads all twelve complete candidates against the
fixed Chinese manuscript, supplementing the earlier six chapter-1 read-backs.
It retains the chapter-8 distinction between water and the Way, all seven
practices, the yu/zheng explanations and the return to non-contention. It keeps
chapter 38's inner de, the ren/yi/li progression, the coercive pulling image,
the sequence of compensating losses and the flower/fruit conclusion. The
practical reflections remain qualified rather than promising career success,
immunity from criticism or a universal rejection of rules.

Seven manuscripts receive seventeen scoped string edits. Spanish, Italian and
Portuguese phrasing no longer inflates qian shi into knowing everything in
advance. The six versions still identify this edition's interpretation, and
their discussion does not condemn every useful attempt to plan. French and
Spanish idioms are smoothed where the read-back found awkward wording. The
Humanizer loop does not remove the source's arguments or impose edits on the
five unchanged manuscripts. Twelve review records link to the new source audit;
all human/native/audio and ready-for-app approval flags remain false.

The fixed Chinese lower-virtue line reads wu wei, while the inspected Wang Bi
and Sima Guang transcriptions read wei zhi. This is a base-text boundary, not a
reason to silently change the approved Chinese file or pretend the readings
are identical. The user has been asked whether to retain the text with a
localized variant explanation or reopen that line's review. No answer has yet
been recorded, so chapter 38 remains gated before final narration. The audit
is not a critical facsimile collation and does not declare one received reading
universally correct.

The actual app segmenter is freshly compiled for fourteen versioned exports.
Nine spoken-script hashes change and five remain unchanged; every export pins
its new manuscript identity. Older scripts and recordings remain in place.
Both Python environments pass 177 tests, and all 486 pending manuscripts/reviews
and 972 script exports pass the mechanical identity/layout/reference checks.
No app source changes in this pass, so the previous 90-test macOS runs and iOS
compile receipts remain historical evidence rather than new executions.
Three public routed searches cost zero, with no audio or manuscript uploaded.
The two new primary HTTP captures are decoded from their retained bytes: one
declares GB2312 but needs the GB18030 superset; the other uses UTF-8. Initial
capture/normalization diagnostics remain recorded, with no discarded bytes or
paid repeat requests. The earlier version-pinned Sima Guang capture is reused.
No neural job, full-book synthesis, live store, R2 or pricing change occurs.

A CPU-only production preflight now verifies the current 1,944-file core map,
including its retained snapshots, all 486 pending manuscripts/review records and
972 complete Swift exports. Its stable edition identity binds the Chinese
source, each current manuscript/review/script and any referenced source audit.
An omitted early review scriptsDirectory uses only the already validated default
directory; it cannot redirect the core map or weaken path/hash checks. Explicit
unresolved source choices propagate to the edition gate. All six editions carry
the still-unanswered chapter-38 choice rather than treating an agent's generic
pending flags as a human decision.

The preflight requires externally supplied editorial, listening and region-exact
accent evidence for the exact edition/runtime. There is no default narrator.
An automated listening decision without a passed calibration is rejected, and
Portuguese-region acceptance cannot cross between pt-PT and pt-BR. Provider,
declared dependency, voice and NAS reference-asset pins affect the render key.
The utility validates supplied decision identities; it cannot authenticate a
reviewer, prove a calibration result or itself establish naturalness. No actual
acceptance record is created in this pass. Model-weight closure and runtime-pin
revalidation at inference entry remain work for the future execution adapter.

Raw-render receipts are reusable only when source/script/runtime/job identities,
NAS file hashes, mono PCM16 waveform length, complete chunk text, sample rate and
bounded timing agree. Partial, rejected, truncated, changed or differently voiced
outputs require a new attempt without overwriting the old files. A reused raw
render still needs independent ASR, cue and perceptual acceptance. This pass
implements inventory/preflight and reuse decisions, not the production render
runner, receipt writer, queue adapter or publication pipeline. Its report always
keeps queueBatch null, queueSubmitted false and readyForApp false.

The first captured test import fails before implementation. A first real-map
run identifies the legitimate omitted-directory format, which is covered by a
new regression test before the complete run. Twenty new named synthetic tests
exercise the gates and resume decisions without inference or real approvals.
Python 3.14.7 and the actual TTS Python 3.12.13 each pass 197 tests: 171 narration
and 26 store tests. The actual preflight inventories all 972 readings but admits
none for rendering because real narrator/editorial acceptance is still absent.
The queue remains empty at 94 completed and three failed historical jobs; its
counts do not change. The previously authorized task-scoped 16 GiB MOSS profile
remains available, while thermal/swap protections and other profiles are not
lowered. No app sources, device/build results, manuscripts, neural jobs, cloud
audio uploads, full-book synthesis, live store, R2 or pricing change in this pass.

The production execution adapter is now implemented, superseding the earlier
preflight-only limitation. Planning produces data-only requests and versioned
wrapper manifests, splits at the queue's 500-job/4-MiB limits, and never registers,
enqueues or starts them. A request cannot replace the approved script, voice,
executable, model or memory reserve. At GPU entry and completion it revalidates
the current book/core files, acceptance evidence, runtime dependencies and whole
declared model/tokenizer trees. Only top-level .cache bookkeeping is excluded.
Missing/extra shards, changed bytes and undeclared links fail closed. The lexical
virtualenv Python path is preserved, and pyvenv.cfg must be pinned when present;
resolving the executable alone must not silently discard the virtualenv.

Complete raw renders receive new, append-only attempt receipts on NAS. The
lookup accepts the earlier single-file format but can discover a later valid
attempt without replacing a corrupt or rejected older receipt. Reuse copies and
checks the intact raw audio/metadata into a new attempt; it never grants ASR,
cue, content or listening approval. Failed subprocesses, changed inputs during
generation and invalid metadata retain their diagnostic files but publish no
successful catalog receipt. No background service or detached inference is used.

The first NAS regression finds a real SMB classification difference: os.walk
puts the restored MOSS audio_tokenizer directory link in filenames even though
Path.is_dir and its resolved target correctly identify a directory. The failed
implementation, logs and actual restored-model observation are retained. The
fix classifies the resolved object before enforcing the same exact cross-bundle
link allowlist. It does not permit file symlinks, arbitrary targets or archive
changes. A new injected-classification regression supplements the real NAS test.
An earlier synthetic /var versus /private/var assertion is also retained as a
fixture-only correction, not misreported as a model defect.

Nineteen new named tests bring each Python environment to 216 passing tests:
190 narration and 26 store tests. Four selected tests pass on NAS, including
receipt preservation, reuse, both MOSS bundles/reference and interrupted-output
handling. The actual installed queue CommandProvider.normalize accepts Qwen and
MOSS wrapper requests in isolated temporary state, followed by synthetic PCM
execution checks. This opens no queue database, registers no real provider and
starts no worker or neural model. These are protocol/file-boundary tests, not
new listening or actual-model synthesis evidence.

The actual 486-manuscript/972-reading plan emits zero production jobs and no
provider manifests because real acceptance remains absent. A single pending
CLI pass takes 15.889 seconds, and the four NAS fixture tests take 190.456 seconds;
these include file creation/validation and are not a production throughput
benchmark. Whole-book revalidation plus actual model hashing needs measurement
and optimization before a long batch, without weakening source binding. Accepted
model-closure manifests, reviewed provider registration and an actual-model
adapter smoke run also remain pending source/narrator decisions. The dedicated
changdao-narration-pipeline graph now indexes these scripts for future discovery.
Chinese/manuscript/script core files, app sources, live store, R2 and pricing are
not changed by this pass. No audio/manuscript goes to a cloud reviewer, no real
acceptance record is manufactured and no full-book synthesis begins.

An inventory IO pass removes repeated reading without introducing a persistent
or metadata-only cache. The baseline opens 12,426 files for one full inventory:
11,937 NAS reads, 489 reads of the fixed Chinese book and 11,178 reads covering
3,888 distinct current/snapshot core paths. A test first reproduces up to six
reads of the same core fixture path. After the refactor, each distinct core path
is still read in full, hashed and strictly parsed, but only once per invocation.
Different paths claiming identical bytes are still independently read and hashed.
The Chinese book and core map retain fresh end-of-inventory hashes. End checks
also reject ordinary file metadata changes and symlink-selector retargeting.

The pending-draft validator now has a shared document-level check used by both
the original path-based entry and the verified inventory reader. Exact source,
layout, quotes, notes, app speech order, complete segments and script hashes keep
the same meaning. Han-character detection examines decoded JSON, including
escaped characters. There is no canonical content rewrite or script re-export.
Read/hash/parse now describe the same bytes instead of separate file reads.
All local controller/validation modules and the terminology policy are explicit
accepted-runtime dependencies, preventing an unpinned extracted validator from
silently changing execution admission. This is not a complete Python-environment
sandbox or an authentication system for editorial evidence.

The complete inventory before/after objects compare equal, including every
edition identity, file pin, line, script hash and unresolved source choice.
Its canonical inventory hash stays ecb1b1dff957297d94e693fb2cfbc40fef97debf02ba675e7f53a287ff0ec793.
NAS read opens fall from 11,937 to 3,912, about 67 percent; total opens fall to
3,914 and Chinese-book reads to two. A single unprofiled sample falls from
15.588001 to 8.867713 seconds. Those are separate-process, not cold-cache-controlled
samples, so they are not a guaranteed speedup or a real-model throughput result.
Actual weight hashing and long-batch synthesis performance remain unmeasured.

Eight new named tests bring Python 3.14.7 and the TTS Python 3.12.13 to 224 passing
tests each: 198 narration and 26 store tests. Nine checks pass on NAS, with an
explicit NAS fixture-root assertion for the IO suite, covering same-size changes,
read-time mutation, stale pins, duplicate/nonfinite JSON, symlink retargeting,
the shared semantic validator, raw receipt completion and both MOSS bundles.
The cache is recreated for every invocation, including separate execution-entry
and completion checks. It never approves a voice or skips hashes for later jobs.
The queue remains empty with 94 completed and three failed historical jobs.
No new neural work, real acceptance record, cloud audio upload, app build,
canonical manuscript edit, R2 publication, store or pricing change occurs.

Both existing candidate deployments now have real byte-pinned model closures,
not just deployment filenames. The Qwen CustomVoice bundle contains 16 files,
3,080,145,862 bytes. MOSS and its separately linked audio tokenizer contain
27 files, 17,585,185,156 bytes. All 43 files are streamed and SHA-256 hashed, then
the production model-closure validator independently rereads the complete trees.
The total distinct input size is 20,665,331,018 bytes; no weights are copied,
restored, overwritten, loaded into a neural model or moved onto the local disk.

All six safetensors weight files match the LFS SHA-256 values in the retained,
revision-pinned source metadata. Present non-LFS source files match their retained
Git blob identities; local deployment/source-metadata files receive SHA-256 pins
as well. The two MOSS bundles also match every one of the 27 files in the earlier
verified archive inventory. The only absent source-repository files allowed are
the already missing .gitattributes files in the two archived bundles. These are
recorded as non-runtime Git metadata, not replaced by empty files or downloaded.
No runtime/config/weight source file may be missing. This is comparison to retained
download/archive evidence, not fresh network authentication or a license review.

The standalone generator follows a failing-import test-first observation with
ten passing synthetic tests in Python 3.14.7 and TTS Python 3.12.13. They cover
streamed and Git-object hashes, corrupt weights, wrong revisions, missing files,
archive mismatches, linked bundles, file-link rejection, changed configuration,
mount/output bounds, existing-output preservation and no false narrator approval.
Those ten are separate from the prior 224 production tests, whose source files
are unchanged in this pass and are rechecked against the predecessor snapshot.

The first Qwen capture takes 1.200344 seconds and its full validator reread
1.073337 seconds. MOSS takes 162.578628 seconds followed by a 6.032654-second
reread. The cache effect is substantial: these are single sequential file-read
samples with uncontrolled OS/NAS caches, not synthesis or model-loading benchmarks.
Every later production execution still verifies its complete declared model bytes;
these candidate records do not introduce a cross-job size/mtime-only shortcut.

Candidate closure JSON and verification reports are stored only on NAS. Both
keep narratorApproved and readyForApp false. No voice selection, real acceptance
record, production profile registration, queue job, neural inference, cloud audio
upload, canonical content edit, app build, R2/store or pricing change occurs. Real
perceptual/regional-accent acceptance, source choice and actual-model adapter
synthesis remain outstanding; byte integrity cannot establish sound quality.

The user's explicit permission to break the old 24 GiB reserve is applied only
within the already registered MOSS audition configuration: 16 GiB remains
reserved. No global safety settings, ASR reserve, thermal limit, swap-growth
limit or queue lock protocol are changed. At entry the task queue is empty,
manual and unlatched; its telemetry is fresh. Existing pt-PT MOSS and Qwen
recordings are reused rather than regenerated.

The missing pt-BR chapter 1 Text comparison is now generated on NAS. Its MOSS
reference is a 7.84-second, source-chunk-boundary crop of the existing synthetic
pt-BR Qwen Aiden recording, not a human or accent-approved reference. Both MOSS
model bundles receive a fresh full-byte verification before this audition.
MOSS produces 33.94 seconds in an 18.650047-second guarded run, with 30.180328 GiB
minimum available memory and zero observed swap growth. This is one warm/cache-
affected sample, not a guaranteed throughput or naturalness result.

Independent chunk ASR receives no expected-text hint. Existing Qwen is an exact
word match; MOSS differs only on written a versus à (1/90 diagnostic tokens),
which alone cannot establish a pronunciation or content defect. Strict word-cue
construction remains blocked for MOSS. Linear -23 LUFS previews preserve frame
counts, speed and timing; no limiter or source-recording overwrite is used.
The two related nine-test runner suites pass. Comparison evidence and previews
are in qa/moss-pt-BR-comparison-v1 on NAS. Two successful jobs bring the queue to
96 completed and three unchanged historical failures, with no active/queued
work or safety latch. No cloud listening upload, narrator approval, app build,
canonical content change, R2 publication, store or pricing change occurs.

Chapter 2 receives a complete Chinese-baseline and six-locale read-back. Nine
string fields in five manuscripts are refined: German avoids the awkward
nominal Nichtgute; French drops a redundant judgment metaphor and clarifies
its referent; French, Italian and both Portuguese variants express the modern
comparison example naturally instead of translating the short-side phrase
literally. The pt-PT title becomes Um termo precisa do outro. Spanish remains
byte-identical. Humanizer's draft/audit/final loop is applied without treating
the original's six reciprocal pairs or legitimate contrasts as AI artifacts.
No factual claim, example, philosophical step or paragraph is added or removed.

The retained, revision-pinned Sima Guang chapter-2 transcription supports the
meaning read-back; it is not a critical facsimile collation. The source audit
records its raw-HTML identity and a derived chapter excerpt. The fixed Chinese
mother and the still-unconfirmed chapter-38 source choice remain untouched.
All six chapter-2 reviews point to the audit and keep their approval flags false.

Ten new Swift exports bind the five changed manuscripts: six spoken hashes
change and four readings retain their spoken text with a new manuscript pin.
An observed failing scope assertion precedes the edits; its green counterpart
checks the exact final changes, three Text/meaning paragraphs, five reflective
sections, paragraph counts 1/1/1/2/2, exact quotes and unchanged notes. All 486
pending manuscript/review records and 972 exports pass the shared mechanical
validator. Python 3.14.7 and TTS Python 3.12.13 each pass all 224 production tests.
The current core map is updated with 21 scoped file changes, retaining immutable
previous snapshots. These checks do not establish native-speaker acceptance.

No new neural work, app build or physical-device test occurs in this prose pass.
The prior turn's real pt-BR MOSS/ASR comparison remains pinned separately; its
two successful jobs leave 96 completed and three historical failed jobs, with
no active/queued work or safety latch. Cloud listening remains unapproved.

Candidate license evidence is now tied to the installed Qwen CustomVoice, MOSS
and MOSS Audio Tokenizer revisions. Fresh public revision metadata and all three
fixed remote READMEs match the local cards and declare Apache-2.0. The current
official upstream cards declare the same license. Their captured upstream
revisions are not asserted to be the original conversion input checkpoints.
The three model repositories list no standalone LICENSE or NOTICE in the
captured file inventories; no files are injected into the pinned model trees.

Fifteen small public source captures and 21 available installed-package license
copies are retained on NAS. The active editable MLX-Audio import is checked
against its actual source checkout, whose MIT LICENSE matches the recorded
Git commit. Six direct package inventories retain their own metadata rather
than collapsing mixed bundled-component licenses into one label. This is not
a complete transitive-dependency legal audit or an assertion of a pristine
runtime checkout.

The release handling and scope limits are documented in
docs/changdao-narration-licenses.md. Apache redistribution notices, synthetic
reference provenance, output/voice rights, text rights, and quality acceptance
remain distinct. The checked declarations do not reveal a noncommercial-only
restriction, but do not certify every generated recording's rights or approve
a narrator. Both Treg public discovery calls cost zero; no audio or private
manuscripts are uploaded. No weights, runtime packages, canonical content,
production code, app build, queue jobs, R2 objects, store entries or prices are
changed in this license-evidence pass.

The user explicitly resolves chapter 38's source choice: retain the body and
add a variant explanation. A short paragraph is appended to the upper/lower
virtue Reflection section in Chinese, existing English and all six new locales.
It identifies the checked Wang Bi and Sima Guang wei zhi reading without calling
it the only valid text. The English note also explains that its existing Text
already follows that alternative. Humanizer-zh and Humanizer keep the note
direct and distinguish deliberate restraint from deliberate action.

Every Original and plain-meaning paragraph in both bundled books and the six
localized chapter-38 manuscripts remains identical. The other 80 chapters in
each bundled book are unchanged. Only this explicitly authorized commentary
addition advances the Chinese baseline from 13fbfd3776f6a7bf0e2c374fe9ed0ae281ee111dd4cdaa79fd1f01350e6b24eb
to 9fbaca2be8c76550bcefe389a16ac55d87964a371d33dbed125b12446fb7e3f7.
All 486 pending review records record that revision bridge; only chapter 38's
source meaning changes. This mechanical rebase is not a fresh native-language
approval. The original source audit is preserved unchanged; a new user-choice
record supersedes only its previously pending chapter-38 decision.

Twelve Swift exports bind the six revised candidates. All six Text spoken
hashes stay the same; all six Reflection readings now include the note. Old
recordings keep their old hashes and do not acquire the new paragraph by
relabeling. The English content manifest's hash and private content version
are updated for its changed commentary, without altering its Text or voices.

The observed content-scope assertion fails before the edits and passes after
them. All 486 pending reviews and 972 exports pass the mechanical validator.
Both Python environments pass 224 production tests each. The content module's
ten macOS tests pass, including a new bundled-data regression that checks the
preserved Text readings and the note's single occurrence in Reflection speech.
This is not an iPhone/device or perceptual listening test. No audio generation,
cloud upload, store, pricing or R2 mutation occurs. The source-choice gate is
resolved; narrator, language and full audio/device acceptance gates remain.

No full-book synthesis has started. Do not promote the six new languages until
all 81 chapters per locale, complete narration catalogs, consent/resume behavior,
reader integration, localized UI, screenshots and device acceptance are verified.
Release preparation must use a new version/build above published 1.0.1 (6), not
the old base checkout's 1.0.0 (5). No store mutation or production price change
has been performed.

Remaining engineering checks include accessibility copy, real network/R2
read-back, physical consent/modal/radio-switch/interruption/notification checks,
and complete device/TestFlight acceptance. No unfinished edition is
selectable in the current app, and no narrator/full-book audio has been approved.
