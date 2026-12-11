# Google Play Console submission values

This is the exact answer sheet for the first Android release. Use it alongside
`android-play-release.md`; recheck any question whose wording changes in Play
Console before submitting.

## App creation

- App name: `Tao Te Ching: Chang Dao`
- Default language: English (United States) — `en-US`
- App or game: App
- Free or paid: Free
- Monetization: one optional, permanent in-app purchase; no subscription
- Package name: `com.rockhammerlabs.changdao`
- Category: Books & Reference
- Tags: Books & reference, Philosophy, Education, Audio

The Play listing itself is free because chapters 1–5 are available without a
purchase. Full Access is the separate USD 2.99 one-time product.

## Store contact and URLs

- Developer name: Rockhammer Labs LLC
- Legal contact name when a private/legal form requires it: LI JIN
- Public support email: `hello@rockhammerlabs.com`
- Developer-account email, only where Play explicitly asks for the account
  owner: `skankproxies@gmail.com`
- Phone: `+1 307 381 8193`
- Website / marketing URL: `https://rockhammerlabs.com/daodejing/`
- Support URL: `https://rockhammerlabs.com/daodejing/support/`
- Privacy policy URL: `https://rockhammerlabs.com/daodejing/privacy/`

The privacy and support URLs are live and cover iPhone, iPad, and Android. The
Android app also links to both pages from Settings.

## Main store listing

Canonical text files:

- Title: `android/play/listings/en-US/title.txt`
- Short description: `android/play/listings/en-US/short-description.txt`
- Full description: `android/play/listings/en-US/full-description.txt`
- Version 1 release notes: `android/play/listings/en-US/release-notes/1.txt`

Canonical graphics:

- 512 × 512 icon: `android/play/assets/icon-512.png`
- 1024 × 500 feature graphic:
  `android/play/assets/feature-graphic-1024x500.png`
- Phone screenshots: `android/play/assets/screenshots/phone/01-home.png` through
  `04-settings.png`

## One-time product

- Product ID: `full_access`
- Product type: one-time product / non-consumable permanent entitlement
- Name: Full Access
- Description: Unlock chapters 6–81, commentary, bookmarks, and offline audio.
- Buy option: active
- Base price: USD 2.99
- Availability: all intended app countries except China mainland

Use Play's localized price conversion unless a market requires a deliberate
manual tier. The app displays Play's returned localized price; `$2.99` is only
the pre-connection fallback.

## App content declarations

- Ads: No
- App access: No account or login is required, but chapters 6–81 are normally
  restricted by the one-time purchase. Provide Play review with the hidden
  full-access path: open Settings, tap the version label seven times, enter the
  reviewer code, and tap Unlock. Retrieve the code from the local Keychain
  service `com.rockhammerlabs.changdao.review-access`; do not commit it.
- News app: No
- Government app: No
- Financial features: No
- Health features: No
- User-generated content or social interaction: No
- Advertising ID: Not used
- Account creation: No account system exists
- Account deletion URL: Not applicable

### Target audience

Recommended for this general-audience philosophy reader: ages 13–15, 16–17,
and 18+. It is not primarily designed for children and the store graphics do
not use child-directed characters or language. Because the selection includes
minors, answer the Families follow-up accurately: no ads, tracking, user data,
social features, or unapproved child-directed SDKs are present.

This audience choice affects distribution and policy scope. Confirm it in the
final Play form rather than selecting 18+ merely to bypass Families questions.

### Content rating questionnaire

Expected answers based on the bundled release: no violence, sexual content,
profanity, controlled substances, gambling, fear/horror, user communication,
location sharing, or user-generated content. Declare the optional digital
purchase when the questionnaire asks. Accept the IARC result generated from the
actual answers; do not manually assert a rating.

## Data safety

Repository-backed draft answer: the app does not collect or share required user
data. Reading state and preferences remain on device; narration is generated on
device; there is no developer backend, analytics, advertising, login, or crash
reporting service.

Google Play Billing processes payment directly. The app never accesses card or
bank information and does not transmit purchase tokens or purchase history to a
Rockhammer Labs server. Reconfirm the payment-provider exemption in the current
form and audit the exact uploaded AAB before submitting this answer.

## Countries and regions

- Make the app available globally.
- Explicitly exclude China mainland for version one.
- Apply the same availability to `full_access` so users never see an app whose
  permanent unlock product is unavailable in their country.

## App signing and first release

- Enroll in Play App Signing.
- Sign the upload bundle with the private upload key created outside Git.
- Upload version code `3`, version name `1.0.0`, to Internal testing first.
- Add license testers before testing the purchase.
- Keep the production rollout unpublished until purchase, restore, refund,
  offline entitlement, TalkBack, rotation/tablet, and physical-device playback
  checks pass.

Internal-test purchase scenarios:

1. Fresh install: chapters 1–5 work and chapter 6 is locked.
2. Purchase `full_access`: unlock immediately and show Play's localized price.
3. Cancel purchase: remain locked with no stale loading state.
4. Pending payment: remain locked and show a neutral pending message.
5. Reinstall with the same Google account: restore Full Access.
6. Refund/revoke: remove access after the next successful Play sync.
7. Start offline after a previously verified purchase: cached access remains
   usable until Play can be reached again.
