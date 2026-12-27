# ultimate-sodium

[libsodium](https://github.com/jedisct1/libsodium) for Android, built on GitHub from the source its author signed. Nothing is changed or added: this repository only holds the recipe.

Made for [UltimateOTP](https://github.com/qtekfun/UltimateOTP), which needs to know exactly which code keeps its secrets.

## What it publishes

| File | For |
| --- | --- |
| `sodium-android-<version>.aar` | Android 8.0 and later: `arm64-v8a`, `armeabi-v7a`, `x86_64`, `x86`, with 16 KB pages |
| `sodium-jvm-<version>.jar` | Tests on the JVM, Linux x86-64: JNA finds the library in it |

Each has a `.pom` next to it that declares its licence. They hold the complete library and no Java or Kotlin code. The version is libsodium's and a number of our own: `1.0.23-2`.

## How each version is built

1. The source is downloaded from the libsodium release. Its [minisign](https://jedisct1.github.io/minisign/) signature and the hash in [`version.conf`](version.conf) must be right.
2. libsodium's own scripts build it for each processor, with the NDK version that `version.conf` names.
3. libsodium's own tests run on every one of them, the ARM ones under QEMU.
4. [`scripts/check.py`](scripts/check.py) opens each library and checks the version inside, that every public function of the headers is there, the processor, the size of the pages and that it needs only system libraries.
5. The files are published with their SHA-256 and a statement signed by GitHub of the commit and the run that built them.

To check a file:

```sh
gh attestation verify sodium-android-1.0.23-2.aar --repo qtekfun/ultimate-sodium
```

## Using it from Gradle

```kotlin
// settings.gradle.kts
exclusiveContent {
    forRepository {
        ivy("https://github.com/qtekfun/ultimate-sodium/releases/download") {
            patternLayout { artifact("v[revision]/[artifact]-[revision].[ext]") }
            metadataSources { artifact() }
        }
    }
    filter { includeGroup("com.qtekfun.sodium") }
}

// build.gradle.kts
implementation("com.qtekfun.sodium:sodium-android:1.0.23-2@aar")
testRuntimeOnly("com.qtekfun.sodium:sodium-jvm:1.0.23-2@jar")
```

Pin the hashes with Gradle's dependency verification.

## New versions

A workflow looks for a new libsodium every day. If the signature is right it opens a pull request, and merging it publishes the build. Nobody but a person merges it.

To publish the same libsodium again, for example with another NDK, raise `REVISION` in `version.conf`.

## Building it here

It needs Linux, `minisign`, `make`, the NDK and, to test the ARM libraries, `qemu-user-static`.

```sh
scripts/fetch.sh
ANDROID_NDK_HOME=... scripts/build.sh arm64-v8a --test
```

## Licence

libsodium is under the ISC licence, copyright Frank Denis; its text goes inside every file. The recipe is under the ISC licence too: see [LICENSE](LICENSE).
