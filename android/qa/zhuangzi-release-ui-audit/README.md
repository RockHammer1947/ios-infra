# Zhuangzi installed-release UI audit

Platform-only Java instrumentation for the **owned API37 emulator**, with no app-class, Kotlin, Compose, AndroidX or JUnit dependencies. Debug AndroidJUnitRunner assumes unobfuscated Kotlin classes and must not be attached to an R8 target as proof of an app crash. This helper never rebuilds or uploads the target app.

Build with the installed JDK21 and SDK (`JAVA_HOME`/`PATH` must select it):

```sh
sh android/qa/zhuangzi-release-ui-audit/build.sh
```

It writes `/tmp/zhuangzi-release-ui-audit/audit.apk`, signed only with the standard Android debug key. The candidate APK must be derived from the exact signed AAB using bundletool and **verification-only debug re-signing**, retaining R8 and resources. This is not Play signing or channel payment QA. Never overwrite a person's installed app; this run used only the new `Zhuangzi_API37_16K` at `emulator-5582`.

Every call must select the owned serial explicitly:

```sh
adb -s emulator-5582 install -r /tmp/zhuangzi-release-ui-audit/audit.apk
adb -s emulator-5582 shell am instrument -w -r \
  -e localEmulatorAudit true -e phase resume \
  com.rockhammerlabs.zhuangzi.localaudit/.ReleaseUiAudit
```

The helper additionally requires ranchu/goldfish hardware, exact target package and explicit opt-in. No app data, entitlements, prices or ready markers are seeded. Standard Android accessibility actions are preferred; large Compose items may require cache refresh/touch scrolling. Gestures refuse a window outside the target package.

Phases:

- `prepare`: **fresh data on this owned emulator only**, choose chapter1, decline then accept real voice consent, verify the first 8 MiB public model chunk SHA and stop at an incomplete checkpoint. Host may now force-stop **only this emulator's Zhuangzi**. Do not treat the checkpoint as completed playback.
- `resume`: prior chosen chapter, interrupted or ready model; verify that the persisted first chunk matches, complete preparation if necessary, exercise playback, pause/resume, layer cancellation, story/wisdom, bookmark, four real previews (AudioManager), long notices; capture screenshots.
- `offline`: existing chosen chapter/model, host has disabled only the owned emulator's Wi-Fi/mobile data. App explicitly waits for no active default network before playback. Host must restore original network settings in `finally`.
- `full`: clean install, consent and uninterrupted download plus reading flow. Not used for the final4 results; the recorded first-use/interruption scenario is candidate3, final4 uses the retained unmodified model.

Do not silently retry by clearing storage or redownloading. Preserve checkpoints, read the actual instrumentation result (`am instrument` exit0 does not imply tests passed), and separate earlier failed helper assertions from the final passing run. `prepare` and `resume` have separate success labels. Screenshots are written under the target's external files `local-release-audit/`; pull explicit filenames to avoid `adb pull` nesting an existing directory and accidentally selecting stale captures.

Evidence, hashes, limitations and final screenshots: `docs/content/zhuangzi-android-local-qa-2026-11-07.md`.
