#!/usr/bin/env python3
"""Packs build/lib into build/dist: an AAR for Android and a JAR for tests on the JVM (Linux x86-64), each with its
POM (what it is and its licence, for the tools that ask), and the SHA-256 of all.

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
POM = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.qtekfun.sodium</groupId>
  <artifactId>{name}</artifactId>
  <version>{version}</version>
  <packaging>{packaging}</packaging>
  <name>{name}</name>
  <description>The official libsodium, built from its signed source</description>
  <url>https://github.com/qtekfun/ultimate-sodium</url>
  <licenses>
    <license>
      <name>ISC</name>
      <url>https://opensource.org/licenses/ISC</url>
    </license>
  </licenses>
  <scm>
    <url>https://github.com/qtekfun/ultimate-sodium</url>
  </scm>
</project>
"""


def pack(files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, content in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_STORED  # Each zlib compresses in its own way.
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
    for name, packaging, files in (("sodium-android", "aar", aar), ("sodium-jvm", "jar", jar)):
        pom = POM.format(name=name, version=VERSION, packaging=packaging).encode()
        for ending, data in ((packaging, pack(files)), ("pom", pom)):
            file = f"{name}-{VERSION}.{ending}"
            digest = hashlib.sha256(data).hexdigest()
            (DIST / file).write_bytes(data)
            (DIST / f"{file}.sha256").write_text(f"{digest}  {file}\n")
            print(digest, file, len(data))


if __name__ == "__main__":
    main()
