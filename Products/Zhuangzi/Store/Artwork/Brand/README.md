# Zhuangzi — Kun/Peng transformation icon

**Current selection: publisher explicitly chose B「鲲鹏化境」.** Runtime exports now use `Concepts/b-kun-peng.png`. The previous butterfly design was rejected; `butterfly-source.png` and concept A remain historical exploration only. The publisher's selection supersedes the earlier recommendation of A. No new creative generation was performed when exporting B. iOS Build9 has now been archived and uploaded normally to App Store Connect; the upload record was read back as processing, not yet a completed TestFlight build or review submission.

The butterfly dream is prominent in [Stanford's Zhuangzi entry](https://plato.stanford.edu/entries/zhuangzi/) and [UCSD teaching material](https://pages.ucsd.edu/~dkjordan/chin/LaoJuang/ButterflyDream-e.html). Those sources establish an anglophone teaching association, not general-market logo recognition. Choosing Daoist visual cues is a design hypothesis, not a claimed market-survey result. Yin-yang is not exclusive to Zhuangzi or Daoism; see [Rubin Museum](https://rubinmuseum.org/projecthimalayanart/glossary/yin-yang-symbol/).

One shared black-and-gold flowing bird/fish image for iOS and Android, visually related to Chang Dao's actual black/gold icon without duplicating its Taiji. Android previously omitted launcher icon attributes entirely; both icon attributes now point to this family. No text or baked-in rounded rectangle.

## Source and reproducible exports

- `Concepts/b-kun-peng.png`: approved source, generated with built-in imagegen using the actual Chang Dao icon as the style reference. Full generation prompts are preserved in `Concepts/prompts.txt`.
- `icon-1024.png`: opaque iOS/store master, identical to the app's `icon_1024.png`.
- `../icon-512.png`: Google Play listing icon. Uploaded to the Zhuangzi resource library and visually verified in its default-listing form. Save-as-draft was attempted, but another session changed the active Chrome window before final saved-state readback. Do not report the draft as verified saved yet.
- `icon-preview.png`: square, actual adaptive circular viewport and 120/64/48/32px optical checks; a design preview, not a device screenshot.

Regenerate the mechanical exports on macOS:

```sh
swift scripts/prepare_zhuangzi_icons.swift "$PWD"
python3 -m unittest scripts.tests.test_zhuangzi_icons
```

The exporter preserves the selected full-square artwork for iOS/Play. Android uses the same image fitted to a black background: visible gold above luminance 0.035 fits inside a centered 60dp circle on the 108dp canvas, within Android's 66dp safe zone. Extremely faint glow is not considered essential content. Its monochrome layer is derived mechanically from luminance, not an opaque square or a newly drawn bird. Five density sets, API26 adaptive and API33 themed resources are included. iOS uses an opaque 1024px PNG without baked-in rounded corners.

References: [Apple app icons](https://developer.apple.com/design/human-interface-guidelines/app-icons), [Android adaptive icons](https://developer.android.com/develop/ui/compose/system/icon_design_adaptive).

## Validation and delivery boundary

Eight icon/backup policy checks passed for B. Android build log: `/tmp/zhuangzi-kunpeng-android-build.log`; iOS asset compilation: `/tmp/zhuangzi-kunpeng-icon-validation`. Full iOS Build9 archive/upload succeeded (`/tmp/zhuangzi-appstore-9-{archive,upload}.log`); its actual archived 120px icon was decoded and visually verified as B. The subsequent Android signed AAB2 also contains B (actual 192px icon extracted and visually checked), with the isolated native rebuild; 35 release checks and four story-data checks passed. See `docs/content/zhuangzi-native-license-audit-2026-11-07.md` for its artifact identity and the runtime QA still pending. No new Play upload, phone installation, public-store release or website deployment was performed. Keep the installed Play versionCode1 intact for later channel purchase testing; it retains its earlier artwork.

iOS Build10 was subsequently archived and distribution-signed **locally only**, with the per-framework privacy manifests and complete native notices. Its exported icon bytes match the visually verified Build9 icon. It has not been uploaded or installed; App Store Connect's last observed upload remains Build9. The later current Android candidate is **4**, retaining B; 2 reproduced an R8/JNI crash during the now-authorized dedicated-emulator QA and must not be uploaded. Candidate4 local reading/narration and seven Android screenshots are complete, not channel payment QA. See `docs/content/zhuangzi-android-local-qa-2026-11-07.md`.
