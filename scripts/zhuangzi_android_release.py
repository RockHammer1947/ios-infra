#!/usr/bin/env python3
"""Invoke Gradle with the approved, product-scoped local upload identity.

No key generation, credential printing, or release-gate bypass. The password is
read from macOS Keychain into this child process's environment only.
"""
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    keystore = Path.home() / ".local/share/rockhammerlabs/signing/zhuangzi-upload/upload.p12"
    if not keystore.is_file():
        raise SystemExit("Zhuangzi upload keystore is missing; do not substitute another product's key.")
    secret = subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-a", "zhuangzi-upload", "-s",
         "com.rockhammerlabs.zhuangzi.android-upload", "-w"],
        capture_output=True, text=True,
    )
    if secret.returncode or not secret.stdout.strip():
        raise SystemExit("Unable to read the Zhuangzi upload password from macOS Keychain.")
    env = dict(os.environ)
    env.update({
        "ZHUANGZI_ANDROID_KEYSTORE_PATH": str(keystore),
        "ZHUANGZI_ANDROID_KEYSTORE_PASSWORD": secret.stdout.rstrip("\r\n"),
        "ZHUANGZI_ANDROID_KEY_ALIAS": "zhuangzi-upload",
        "ZHUANGZI_ANDROID_KEY_PASSWORD": secret.stdout.rstrip("\r\n"),
    })
    tasks = sys.argv[1:] or [":apps:zhuangzi:validateZhuangziReleaseSigning"]
    return subprocess.run([str(root / "android/gradlew"), *tasks, "--no-configuration-cache"],
                          cwd=root / "android", env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
