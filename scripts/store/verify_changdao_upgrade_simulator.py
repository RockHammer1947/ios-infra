"""Run two opt-in reading-state UI phases on a fresh, task-owned simulator."""

import argparse
from contextlib import closing
from pathlib import Path
import json
import plistlib
import re
import sqlite3
import subprocess
from time import monotonic, sleep


APP_ID = "com.rockhammerlabs.daodejing"
SIM_NAME = "Chang Dao 1.0.1 Upgrade QA"


def run(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def sim(*args, **kwargs):
    return run("xcrun", "simctl", *args, **kwargs)


def capture(*args):
    return sim(*args, text=True, capture_output=True).stdout.strip()


def installed_plist(app):
    plist = plistlib.loads((app/"Info.plist").read_bytes())
    return tuple(plist[key] for key in ("CFBundleIdentifier", "CFBundleShortVersionString", "CFBundleVersion"))


def require_simulator(device, *, fresh):
    rows = json.loads(capture("list", "devices", "--json"))["devices"]
    matches = [row for group in rows.values() for row in group if row["udid"] == device]
    if len(matches) != 1 or matches[0]["name"] != SIM_NAME:
        raise ValueError("Use a fresh task-owned Chang Dao upgrade simulator")
    sim("bootstatus", device, "-b")
    apps = capture("listapps", device)
    if fresh and re.search(r'(?m)^\s*"?'+re.escape(APP_ID)+r'"?\s*=', apps):
        raise ValueError("Refusing to overwrite existing Chang Dao data on the supplied simulator")


def phase_runfile(source, target, phase, app):
    data = plistlib.loads(source.read_bytes())
    if "TestConfigurations" in data:
        targets = [target for config in data["TestConfigurations"] for target in config["TestTargets"]
                   if target["BlueprintName"] == "DaodejingReaderUITests"]
    else:
        targets = [data["DaodejingReaderUITests"]]
    test, = targets
    old_path = test["UITargetAppPath"]
    if not old_path.endswith("/DaodejingReader.app"):
        raise ValueError("Unexpected UI target in the test runner")
    test["UITargetAppPath"] = str(app)
    test["DependentProductPaths"] = [
        str(app) if value == old_path or value.endswith("/DaodejingReader.app") else value
        for value in test["DependentProductPaths"]
    ]
    # The shared runner is built with the update. Never inject its
    # framework search paths into the old UI target: a different
    # ReaderFeature ABI can make a previously shipped app crash on start.
    target_environment = test.get("UITargetAppEnvironmentVariables", {})
    for key in ("DYLD_FRAMEWORK_PATH", "DYLD_LIBRARY_PATH",
                "__XPC_DYLD_FRAMEWORK_PATH", "__XPC_DYLD_LIBRARY_PATH"):
        target_environment.pop(key, None)
    test.setdefault("EnvironmentVariables", {})["CHANGDAO_UPGRADE_UI_PHASE"] = phase
    with target.open("xb") as stream:
        plistlib.dump(data, stream)


def require_passed_phase(result, phase):
    summary = json.loads(run("xcrun", "xcresulttool", "get", "test-results", "summary",
                             "--path", result, "--format", "json", capture_output=True).stdout)
    if summary["passedTests"] != 1 or summary["skippedTests"] or summary["failedTests"]:
        raise ValueError(f"The {phase} reading state test did not run and pass")


def read_state(device, expected_id, language):
    installed = Path(capture("get_app_container", device, APP_ID, "app"))
    if installed_plist(installed) != expected_id:
        raise ValueError(f"The simulator does not hold the expected {expected_id[1]} build")
    container = Path(capture("get_app_container", device, APP_ID, "data"))
    defaults = plistlib.loads((container/"Library/Preferences"/f"{APP_ID}.plist").read_bytes())
    if defaults.get("trial.unlockedChapters") != [1] or defaults.get("contentLanguage") != language:
        raise ValueError(f"The {expected_id[1]} defaults do not match the observed UI state")
    db = container/"Library/Application Support/default.store"
    until = monotonic() + 8
    while True:
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as store:
            bookmark = store.execute(
                "SELECT COUNT(*) FROM ZMARK WHERE ZCHAPTERNUMBER = 1 AND ZKINDRAW = 'bookmark'"
            ).fetchone()[0]
            completed = store.execute(
                "SELECT COUNT(*) FROM ZCHAPTERPROGRESS WHERE ZCHAPTERNUMBER = 1 AND ZFRACTION >= 0.95"
            ).fetchone()[0]
        if (bookmark, completed) == (1, 1):
            break
        if monotonic() >= until:
            raise ValueError(f"The {expected_id[1]} bookmark and progress were not both durable on disk")
        sleep(.25)
    return container


def verify(old, new, xctestrun, device, output, *, resume_legacy=False):
    old_id = (APP_ID, "1.0.1", "6")
    new_id = (APP_ID, "1.1.0", "7")
    if installed_plist(old) != old_id or installed_plist(new) != new_id:
        raise ValueError("Expected separate 1.0.1 (6) and 1.1.0 (7) simulator builds")
    require_simulator(device, fresh=not resume_legacy)
    container_before = None
    cases = (("legacy", old, old_id, "testCreateLegacyReadingState"),
             ("updated", new, new_id, "testPreserveReadingStateAcrossUpdateAndEditionSwitch"))
    if resume_legacy:
        require_passed_phase(output/"legacy.xcresult", "legacy")
        container_before = read_state(device, old_id, "en")
        cases = cases[1:]
    else:
        output.mkdir()
    runners = {}
    for phase, app, _, _ in cases:
        suffix = "-resume" if resume_legacy else ""
        runner = xctestrun.with_name(f"ChangDao-{output.name}-{phase}{suffix}.xctestrun")
        phase_runfile(xctestrun, runner, phase, app)
        runners[phase] = runner
    for phase, app, expected_id, test in cases:
        sim("install", device, app)
        installed = Path(capture("get_app_container", device, APP_ID, "app"))
        if installed_plist(installed) != expected_id:
            raise ValueError(f"Installed artifact is not the {phase} build")
        if phase == "updated":
            # simctl/XCTest may relocate the data container during install.
            # Check the persisted state before the new app is launched.
            container_after = read_state(device, new_id, "en")
            print(f"In-place data preflight passed; container path unchanged: {container_after == container_before}",
                  flush=True)
        result = output/f"{phase}.xcresult"
        with (output/f"{phase}.log").open("xb") as log:
            run("xcodebuild", "test-without-building", "-xctestrun", runners[phase], "-destination", f"id={device}",
                "-parallel-testing-enabled", "NO", "-collect-test-diagnostics", "never",
                "-resultBundlePath", result, f"-only-testing:DaodejingReaderUITests/UpgradeStateUITests/{test}",
                stdout=log, stderr=subprocess.STDOUT)
        require_passed_phase(result, phase)
        container = read_state(device, expected_id, "en" if phase == "legacy" else "de-DE")
        if phase == "legacy":
            container_before = container
        print(f"{phase} {expected_id[1]} ({expected_id[2]}): UI and persisted defaults verified", flush=True)
    print("In-place simulator update preserved data; no purchase or StoreKit sandbox was used.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("old", "new", "xctestrun", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    parser.add_argument("--device", required=True)
    parser.add_argument("--resume-legacy", action="store_true",
                        help="Use an existing passing legacy result and its still-installed fixture")
    args = parser.parse_args()
    verify(args.old.resolve(strict=True), args.new.resolve(strict=True), args.xctestrun.resolve(strict=True),
           args.device, args.output.resolve(), resume_legacy=args.resume_legacy)


if __name__ == "__main__":
    main()
