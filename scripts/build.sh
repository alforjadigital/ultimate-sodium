#!/usr/bin/env bash
# Builds libsodium for one target with its own scripts, and runs its own tests on the result.
#   scripts/build.sh arm64-v8a|armeabi-v7a|x86_64|x86|linux-x86-64 [--test]
# The Android targets need ANDROID_NDK_HOME; their tests, qemu-user for the ARM ones.
set -euo pipefail
cd "$(dirname "$0")/.."
source ./version.conf
root=$PWD target=$1
work=build/work/$target out=build/lib/$target
rm -rf "$work" "$out"
mkdir -p build/work "$out"
cp -a build/src "$work"
cd "$work"

runner=
case "$target" in
  arm64-v8a) script=android-armv8-a.sh runner=qemu-aarch64-static ;;
  armeabi-v7a) script=android-armv7-a.sh runner=qemu-arm-static ;;
  x86_64) script=android-x86_64.sh ;;
  x86) script=android-x86.sh ;;
  linux-x86-64) script= ;;
  *) echo "unknown target $target" >&2; exit 1 ;;
esac

if [[ -n "$script" ]]; then
  grep -q "^Pkg.Revision = $NDK_VERSION\$" "$ANDROID_NDK_HOME/source.properties" || { echo "the NDK is not $NDK_VERSION" >&2; exit 1; }
  bin=$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin
  export PATH=$PATH:$bin
  LIBSODIUM_FULL_BUILD=1 NDK_PLATFORM=android-$MIN_SDK "dist-build/$script"
  strip=$bin/llvm-strip
  static=(LDFLAGS=-all-static)
else
  ./configure --disable-soname-versions --prefix="$PWD/installed"
  make -j"$(nproc)" install
  strip=strip static=()
fi
if [[ "${2:-}" == --test ]]; then
  # A static program needs nothing of Android, so it runs here; ARM ones, under qemu.
  make -C test -j"$(nproc)" check "${static[@]}" ${runner:+LOG_COMPILER="$runner"} || { cat test/default/test-suite.log; exit 1; }
fi
"$strip" --strip-unneeded -o "$root/$out/libsodium.so" src/libsodium/.libs/libsodium.so
