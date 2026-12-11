#!/usr/bin/env python3
"""Build a Zhuangzi-only AAR; leave the shared upstream/Chang Dao AAR intact.

Generated dependency sources and build outputs live outside the worktree. The
fixed patch, shared stubs and original upstream Java API are reproducible inputs.
This does not upload, install on a phone, or claim runtime/whole-app legal QA.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

ABIS = ("arm64-v8a", "armeabi-v7a", "x86", "x86_64")
SHERPA_COMMIT = "142807252687d81b40d6315f23470a1512a00de3"
UPSTREAM_SHA = "03f9c4df965f21c71269365a7951a7f23b5696fddd093fa318c80d65550ab780"
ORT_SHA = "a78f303a26b5e75c84c8b2a97fa2ddb400b2d1b5e069bec19aa229ccd3597fdb"
VERSION = "1.13.4-noespeak1"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(args, **kwargs):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def output(args, **kwargs):
    return subprocess.check_output(list(map(str, args)), text=True, **kwargs)


def validate_symbols(text):
    if not text.strip() or "Java_com_k2fsa_sherpa_onnx_OfflineTts_generateImpl" not in text:
        raise ValueError("Unstripped symbol evidence with the TTS JNI API is required")
    if re.search(r"(?:^|\s)_?espeak(?:_ng)?_[A-Za-z0-9_]+(?:\s|$)", text, re.MULTILINE):
        raise ValueError("Defined espeak implementation remains in the native build")


def validate_native_markers(data):
    for marker in (b"ESPEAK_DATA_PATH", b"Wrong version of espeak-ng-data", b"Failed to initialize espeak-ng"):
        if marker in data:
            raise ValueError("Unexpected upstream espeak implementation marker: " + marker.decode())


def validate_load_alignment(text):
    loads = [line for line in text.splitlines() if re.match(r"\s*LOAD\s", line)]
    if not loads or any(int(line.split()[-1], 16) < 16384 for line in loads):
        raise ValueError("Every ELF LOAD segment must have at least 16 KB alignment")


def validate_tts_mapping(text):
    """JNI resolves these types/fields by string, outside R8's call graph."""
    prefix = "com.k2fsa.sherpa.onnx."
    required = {"OfflineTtsConfig", "OfflineTtsModelConfig", "OfflineTtsVitsModelConfig", "GeneratedAudio"}
    fields, current = {}, None
    for line in text.splitlines():
        header = re.fullmatch(r"(\S+) -> (\S+):", line)
        if header:
            original, renamed = header.groups()
            name = original.removeprefix(prefix)
            relevant = original.startswith(prefix) and (
                name.startswith("OfflineTts") or name.startswith("GeneratedAudio")
            ) and "$$ExternalSynthetic" not in name
            current = name if relevant else None
            if relevant:
                if original != renamed:
                    raise ValueError("TTS JNI class was renamed: " + original)
                fields[current] = set()
            continue
        field = re.fullmatch(r"    [\w.$\[\]]+ ([\w$]+) -> ([\w$]+)", line)
        if current and field:
            original, renamed = field.groups()
            if original != renamed:
                raise ValueError("TTS JNI field was renamed: " + current + "." + original)
            fields[current].add(original)
    # R8 omits identity field mappings. Their absence does NOT prove deletion
    # or retention. Reject renamed fields above and missing/renamed types here;
    # the final installed release still has to initialize/generate via JNI.
    for name in required:
        if name not in fields:
            raise ValueError("TTS JNI type is missing from the final R8 mapping: " + name)


def verify_aar(path, recorded):
    if sha(path) != recorded["aarSHA256"]:
        raise ValueError("Native AAR differs from the recorded, inspected artifact; rebuild and re-audit first")
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        report = json.loads(archive.read("META-INF/zhuangzi-native-build.json"))
        if len(names) != len(set(names)) or report["sourceCommit"] != SHERPA_COMMIT or report["version"] != VERSION:
            raise ValueError("Unexpected or ambiguous native provenance")
        if set(report["abis"]) != set(ABIS):
            raise ValueError("The four existing Android ABIs must remain available")
        expected = set()
        for abi in ABIS:
            evidence = report["abis"][abi]
            if (evidence["definedEspeakSymbols"] != 0 or not evidence["ttsJNI"] or
                    not evidence["meloFrontend"] or evidence["loadAlignmentBytes"] < 16384):
                raise ValueError("Native build evidence is incomplete")
            for name, digest in evidence["libraries"].items():
                entry = "jni/" + abi + "/" + name
                expected.add(entry)
                data = archive.read(entry)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ValueError("Native library does not match its inspected hash: " + entry)
                validate_native_markers(data)
        if {n for n in names if n.endswith(".so")} != expected or len(expected) != 8:
            raise ValueError("Unexpected extra/missing native library")
        if hashlib.sha256(archive.read("classes.jar")).hexdigest() != report["javaAPISHA256"]:
            raise ValueError("Java/JNI API payload changed")
    return report


def build(args):
    root = Path(__file__).resolve().parents[2]
    here = Path(__file__).resolve().parent
    source, work, ndk, ort_zip = map(lambda p: Path(p).resolve(),
                                     (args.source, args.work, args.ndk, args.ort_zip))
    upstream = root / "android/local-maven/com/k2fsa/sherpa-onnx/1.13.4/sherpa-onnx-1.13.4.aar"
    if sha(upstream) != UPSTREAM_SHA or sha(ort_zip) != ORT_SHA:
        raise ValueError("An upstream binary input differs from its fixed official digest")
    if output(["git", "-C", source, "rev-parse", "HEAD"]).strip() != SHERPA_COMMIT:
        raise ValueError("Unexpected source commit; never substitute a floating tag silently")
    patch = here / "android-cmake.patch"
    already_patched = subprocess.run(["git", "-C", str(source), "apply", "--reverse", "--check", str(patch)],
                                     capture_output=True).returncode == 0
    if not already_patched:
        run(["git", "-C", source, "apply", "--check", patch])
        run(["git", "-C", source, "apply", patch])
    for name in ("piper-phonemize-lexicon.cc", "matcha-tts-lexicon.cc", "kokoro-multi-lang-lexicon.cc"):
        shutil.copyfile(here / name, source / "sherpa-onnx/csrc" / name)
    shutil.copyfile(here / "android-asset-stubs.cc", source / "sherpa-onnx/csrc/zhuangzi-android-asset-stubs.cc")
    work.mkdir(parents=True, exist_ok=True)
    ort = work / "ort-1.27.0"
    if not (ort / "headers/onnxruntime_cxx_api.h").is_file():
        with zipfile.ZipFile(ort_zip) as archive:
            archive.extractall(ort)
    host = ndk / "toolchains/llvm/prebuilt/darwin-x86_64/bin"
    readelf, nm, strip = (host / name for name in ("llvm-readelf", "llvm-nm", "llvm-strip"))
    report = {"schemaVersion": 1, "product": "zhuangzi", "version": VERSION,
              "sourceCommit": SHERPA_COMMIT, "upstreamAARSHA256": UPSTREAM_SHA,
              "onnxRuntimeZIP_SHA256": ORT_SHA, "patchSHA256": sha(patch),
              "ndkRevision": (ndk / "source.properties").read_text(), "abis": {}}
    for abi in ABIS:
        build_dir = work / ("build-" + abi)
        env = dict(os.environ, SHERPA_ONNXRUNTIME_INCLUDE_DIR=str(ort / "headers"),
                   SHERPA_ONNXRUNTIME_LIB_DIR=str(ort / "jni" / abi))
        run(["cmake", "-S", source, "-B", build_dir, "-G", "Ninja",
             "-DCMAKE_TOOLCHAIN_FILE=" + str(ndk / "build/cmake/android.toolchain.cmake"),
             "-DANDROID_ABI=" + abi, "-DANDROID_PLATFORM=android-26", "-DANDROID_STL=c++_static",
             "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_SHARED_LIBS=ON",
             "-DCMAKE_SHARED_LINKER_FLAGS=-Wl,-z,max-page-size=16384", "-DCMAKE_POLICY_VERSION_MINIMUM=3.10",
             "-DSHERPA_ONNX_ENABLE_TTS=ON", "-DSHERPA_ONNX_ENABLE_JNI=ON",
             "-DSHERPA_ONNX_ENABLE_C_API=OFF", "-DSHERPA_ONNX_ENABLE_BINARY=OFF",
             "-DSHERPA_ONNX_ENABLE_PORTAUDIO=OFF", "-DSHERPA_ONNX_ENABLE_PYTHON=OFF",
             "-DSHERPA_ONNX_ENABLE_WEBSOCKET=OFF", "-DSHERPA_ONNX_ENABLE_TESTS=OFF",
             "-DSHERPA_ONNX_ENABLE_SPEAKER_DIARIZATION=OFF"], env=env)
        run(["cmake", "--build", build_dir, "--target", "sherpa-onnx-jni", "-j", str(args.jobs)])
        lib = build_dir / "lib/libsherpa-onnx-jni.so"
        if not lib.is_file():
            lib = build_dir / "sherpa-onnx/jni/libsherpa-onnx-jni.so"
        symbols = output([nm, "--defined-only", "--demangle", lib])
        validate_symbols(symbols)
        if "MeloTtsLexicon::ConvertTextToTokenIds" not in symbols:
            raise ValueError("The actual Melo frontend is missing")
        (work / (abi + "-symbols.txt")).write_text(symbols)
        validate_native_markers(lib.read_bytes())
        staging = work / "aar/jni" / abi
        staging.mkdir(parents=True, exist_ok=True)
        rebuilt = staging / lib.name
        shutil.copyfile(lib, rebuilt)
        run([strip, "--strip-unneeded", rebuilt])
        ort_lib = staging / "libonnxruntime.so"
        shutil.copyfile(ort / "jni" / abi / ort_lib.name, ort_lib)
        hashes = {}
        for binary in (rebuilt, ort_lib):
            validate_load_alignment(output([readelf, "--program-headers", "--wide", binary]))
            validate_native_markers(binary.read_bytes())
            hashes[binary.name] = sha(binary)
        report["abis"][abi] = {"libraries": hashes, "definedEspeakSymbols": 0,
                               "ttsJNI": True, "meloFrontend": True, "loadAlignmentBytes": 16384}
    dest = root / "android/local-maven/com/rockhammerlabs/native/sherpa-onnx-zhuangzi" / VERSION
    dest.mkdir(parents=True, exist_ok=True)
    aar = dest / ("sherpa-onnx-zhuangzi-" + VERSION + ".aar")
    with zipfile.ZipFile(upstream) as original, zipfile.ZipFile(aar, "w", zipfile.ZIP_DEFLATED) as result:
        for name in ("AndroidManifest.xml", "classes.jar", "R.txt", "proguard.txt", "META-INF/com/android/build/gradle/aar-metadata.properties"):
            result.writestr(name, original.read(name))
        report["javaAPISHA256"] = hashlib.sha256(original.read("classes.jar")).hexdigest()
        for lib in sorted((work / "aar/jni").glob("*/*.so")):
            result.write(lib, lib.relative_to(work / "aar"))
        result.writestr("META-INF/zhuangzi-native-build.json", json.dumps(report, indent=2))
    report["aarSHA256"] = sha(aar)
    (dest / "build-report.json").write_text(json.dumps(report, indent=2) + "\n")
    shutil.copyfile(here / "sherpa-onnx-zhuangzi.pom", aar.with_suffix(".pom"))
    print(json.dumps({"artifact": str(aar), "sha256": report["aarSHA256"], "abiCount": len(report["abis"])}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", help="Clean upstream checkout at the fixed commit (or its already-applied patch)")
    parser.add_argument("--work", help="Dedicated generated build directory")
    parser.add_argument("--ndk")
    parser.add_argument("--ort-zip")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--verify-aar", type=Path)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--verify-mapping", type=Path)
    args = parser.parse_args()
    if args.verify_mapping:
        validate_tts_mapping(args.verify_mapping.read_text())
        print("Verified final R8 TTS JNI type and field names; runtime synthesis still requires testing.")
    elif args.verify_aar:
        if not args.record:
            parser.error("--verify-aar requires --record")
        verify_aar(args.verify_aar, json.loads(args.record.read_text()))
        print("Verified the recorded Zhuangzi native AAR: 4 ABIs, 8 native libraries, original Java API.")
    else:
        if not all((args.source, args.work, args.ndk, args.ort_zip)):
            parser.error("build requires --source, --work, --ndk and --ort-zip")
        build(args)
