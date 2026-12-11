"""Check the actual IPA (or local device archive) before using a release version."""

import argparse
import json
from pathlib import Path
import plistlib
import re
from zipfile import ZipFile


VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
MAX_PLIST = 1024 * 1024


def release_version(value, tag=False, beta=False):
    if tag:
        match = re.fullmatch(f"v({VERSION})" + ("-beta" if beta else ""), value)
        if not match:
            raise ValueError("Tag must be vX.Y.Z (or vX.Y.Z-beta for TestFlight)")
        value = match[1]
    if len(value) > 24 or not re.fullmatch(VERSION, value):
        raise ValueError("An explicit X.Y.Z version is required")
    return value


def read_app_plist(artifact):
    if artifact.is_dir() and artifact.suffix == ".xcarchive":
        root = artifact / "Products" / "Applications"
        candidates = [x / "Info.plist" for x in root.glob("*.app") if x.is_dir()]
        if len(candidates) != 1 or candidates[0].stat().st_size > MAX_PLIST:
            raise ValueError("Expected exactly one bounded main app Info.plist")
        return plistlib.loads(candidates[0].read_bytes())
    with ZipFile(artifact) as ipa:
        candidates = [row for row in ipa.infolist()
                      if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", row.filename)]
        if len(candidates) != 1 or candidates[0].file_size > MAX_PLIST:
            raise ValueError("Expected exactly one bounded main app Info.plist")
        return plistlib.loads(ipa.read(candidates[0]))


def check_artifact(artifact, bundle_id, version, build):
    version = release_version(version)
    if not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", bundle_id) \
            or not re.fullmatch(r"[1-9][0-9]{0,11}", build):
        raise ValueError("Explicit app bundle ID and positive numeric build are required")
    plist = read_app_plist(artifact)
    expected = {"CFBundleIdentifier": bundle_id, "CFBundleShortVersionString": version, "CFBundleVersion": build}
    actual = {key: plist.get(key) for key in expected}
    if actual != expected:
        raise ValueError(f"Artifact identity mismatch: expected {expected}, found {actual}")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    version = sub.add_parser("version")
    version.add_argument("value")
    version.add_argument("--tag", action="store_true")
    version.add_argument("--beta", action="store_true")
    check = sub.add_parser("check")
    check.add_argument("artifact", type=Path)
    for name in ("bundle-id", "version", "build"):
        check.add_argument("--" + name, required=True)
    args = parser.parse_args()
    if args.action == "version":
        print(release_version(args.value, args.tag, args.beta))
    else:
        print(json.dumps(check_artifact(args.artifact, args.bundle_id, args.version, args.build)))


if __name__ == "__main__":
    main()
