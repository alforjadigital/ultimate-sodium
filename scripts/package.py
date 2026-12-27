#!/usr/bin/env python3
"""Packs build/lib into build/dist: an AAR for Android and a JAR for tests on the JVM (Linux x86-64), with their SHA-256.

The same libraries always give the same files: fixed dates, order and permissions.
"""
import hashlib
import io
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB, DIST = ROOT / "build/lib", ROOT / "build/dist"
ABIS = ("arm64-v8a", "armeabi-v7a", "x86", "x86_64")
settings = dict(re.findall(r"^(\w+)=(\S+)$", (ROOT / "version.conf").read_text(), flags=re.M))
VERSION = f"{settings['SODIUM_VERSION']}-{settings['REVISION']}"
LICENSE = (ROOT / "build/src/LICENSE").read_bytes()
MANIFEST = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.qtekfun.sodium">
    <uses-sdk android:minSdkVersion="{settings['MIN_SDK']}" />
</manifest>
"""


def pack(files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, content in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, content)
    return data.getvalue()


def main():
    jar_manifest = b"Manifest-Version: 1.0\r\n\r\n"
    aar = {
        "AndroidManifest.xml": MANIFEST.encode(),
        "R.txt": b"",
        "classes.jar": pack({"META-INF/MANIFEST.MF": jar_manifest}),
        "LICENSE": LICENSE,
        **{f"jni/{abi}/libsodium.so": (LIB / abi / "libsodium.so").read_bytes() for abi in ABIS},
    }
    # JNA looks for the library in this folder of the classpath.
    jar = {
        "META-INF/MANIFEST.MF": jar_manifest,
        "META-INF/LICENSE.libsodium": LICENSE,
        "linux-x86-64/libsodium.so": (LIB / "linux-x86-64/libsodium.so").read_bytes(),
    }
    DIST.mkdir(parents=True, exist_ok=True)
    for name, files in ((f"sodium-android-{VERSION}.aar", aar), (f"sodium-jvm-{VERSION}.jar", jar)):
        data = pack(files)
        digest = hashlib.sha256(data).hexdigest()
        (DIST / name).write_bytes(data)
        (DIST / f"{name}.sha256").write_text(f"{digest}  {name}\n")
        print(digest, name, len(data))


if __name__ == "__main__":
    main()
