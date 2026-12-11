# Chang Dao 1.0.1 — App Store privacy correction draft

Scope: the shipping iOS English download only, not the private narration QA
build, future multilingual delivery, or Android. Do not publish this draft.

## What was verified on 2026-11-09

- App Store Connect → App Privacy → Product Page Preview displayed
  `未收集数据`. The [public US listing](https://apps.apple.com/us/app/tao-te-ching-chang-dao/id6801332005)
  independently shows version 1.0.1 and `Data Not Collected`.
- The [live privacy page](https://rockhammerlabs.com/daodejing/privacy/)
  still says the app does not collect personal information. The separate
  [website patch](changdao-live-ios-privacy.astro.patch) is local only.
- Cloudflare's authenticated HTTP request dataset returned records for the
  exact shipping English model host and path prefix. The records exposed
  source IP, request time and file path. The initial observation was about
  20 hours after a request; the follow-up below establishes a longer lower bound.
- Rockhammer Labs confirmed its actual use: English voice download logs
  are used only for download delivery, security and troubleshooting,
  not for analytics, advertising or user identification. This confirms
  the app operator's purpose, not Cloudflare's independent uses, actual
  linkability, or the configured retention period.

## Follow-up on 2026-11-10

In the authenticated `rockhammerlabs.com` zone, the HTTP requests view
showed 50 visible matching rows after filtering for the exact English
download host and path in the October 12–25 window (China time). These
records were **at least 15 days old** when inspected. The view exposes
Source IP and Country columns. A country column is not proof of precise
location, storage of a separate location field, or operator use of location.
The [redacted readback](changdao-download-log-readback-20261110.json)
contains only the query window, counts and configuration observations.
The host and path match the shipping iOS configuration; the observation
does not attribute individual requests to a platform, version or reader.

The zone shows the Free plan, the dataset picker offers HTTP requests but
no enabled Log Explorer controls, and the zone's Logpush screen offers a
subscription. Cloudflare documents both
[sampled HTTP request data and paid Log Explorer datasets](https://developers.cloudflare.com/observability/logs/datasets/)
in that interface. The observations are consistent with the sampled view,
but do not prove the backend or the absence of other exports. Do not use
either published default as this account's deletion period. For the
sampled dataset, the read-only [GraphQL settings node](https://developers.cloudflare.com/analytics/graphql-api/features/discovery/settings/)
can provide the zone's queryable age using `httpRequestsAdaptive.notOlderThan`
without querying event rows; that value is a query limit, not a promise of
provider deletion or of downstream retention. If needed, use an existing
zone-scoped Analytics Read credential; do not subscribe or change settings
merely to obtain this evidence.

The [public US listing](https://apps.apple.com/us/app/tao-te-ching-chang-dao/id6801332005)
still reports no collection. The download-log observation supports changing
that answer independently of the multilingual update. No store answer,
website or Cloudflare configuration was changed.

## Form decisions

| App Store Connect question | Draft answer and evidence boundary |
| --- | --- |
| Is data collected? | **Yes, in the draft.** The download request data remains readable after the request is served. It is not a discretionary feedback form, and the fact that speech is synthesized on the phone does not change the download path. |
| Which data types? | Other Diagnostic Data is the proposed category for the IP, asset path and time **to the extent** they are kept for troubleshooting. Confirm the complete type mapping for delivery/security and partner processing before publishing. Review Coarse Location if the partner retains/uses the derived country as location data; the visible Country column alone does not establish that use. An English voice model path is not a reading history, and an IP address is not automatically a Device ID. |
| Which purposes? | **App Functionality** is the draft purpose for Rockhammer Labs' confirmed delivery, security and troubleshooting use. No Analytics or Advertising purpose based on the operator's confirmed use. Verify relevant provider processing separately before publication. |
| Linked to the user? | Not finalized. Verify what raw identifiers remain and whether the records can be associated with an account, device or another dataset. No app login does not settle this question. |
| Used to track? | Not finalized. Check the actual flow for advertising-related combination with third-party data or data-broker sharing. Readable logs alone prove neither tracking nor its absence. |

Source for the definitions and the use-based treatment of IP:
[Apple App Privacy Details](https://developer.apple.com/app-store/app-privacy-details/).
Cloudflare's [privacy policy](https://www.cloudflare.com/privacypolicy/)
distinguishes Customer Logs visible to customers from provider-derived
Network Data; it is not evidence of this zone's actual retention or the
absence of identity linkage, exports, or other uses.

## Publication order once the facts are confirmed

1. Preserve the confirmed operator purpose above; verify derived data,
   linkability, any onward use, the retention policy for the actual dataset,
   and whether there is a downstream destination. Keep the iOS correction separate
   from any Android or future multilingual assertions.
2. Finalize the website copy for the same existing URL and date it when
   deployed. Include a deletion-request route without promising per-request
   removal the operator cannot perform. Apple [review guideline 5.1.1](https://developer.apple.com/app-store/review/guidelines/#data-collection-and-storage)
   addresses retention, deletion and how users can make requests.
   Independently finalize the current iOS form and compare its
   Product Page Preview with that copy. Do not add future narration to the
   current-version form as if it already shipped.
3. With authorization, publish the label and read it back in the public
   store. [Apple's form instructions](https://developer.apple.com/help/app-store-connect/manage-app-information/manage-app-privacy)
   distinguish publishing privacy answers from changing the policy URL;
   label answers can be corrected without a new binary.
