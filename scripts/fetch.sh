#!/usr/bin/env bash
# Downloads the source of libsodium and unpacks it in build/src, only if its author signed it and its hash is the pinned one.
#   scripts/fetch.sh               the version of version.conf
#   scripts/fetch.sh --new 1.0.24  another version: the signature is checked and its hash printed, nothing is unpacked
set -euo pipefail
cd "$(dirname "$0")/.."
source ./version.conf
# Public Ed25519 key of the author of libsodium, https://doc.libsodium.org/installation
AUTHOR=RWQf6LRCGA9i53mlYecO4IzT51TGPpvWucNSCh1CBM0QTaLn73Y7GFO3
new=
if [[ "${1:-}" == --new ]]; then new=1; SODIUM_VERSION=$2; fi
[[ "$SODIUM_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "bad version" >&2; exit 1; }

name=libsodium-$SODIUM_VERSION.tar.gz
mkdir -p build/dl
for f in "$name" "$name.minisig"; do
  curl -fsSL --proto '=https' --retry 5 --retry-all-errors --max-time 120 -o "build/dl/$f" \
    "https://github.com/jedisct1/libsodium/releases/download/$SODIUM_VERSION-RELEASE/$f"
done
trusted=$(minisign -V -Q -P "$AUTHOR" -m "build/dl/$name")
# The signed comment names the file: an old release cannot pass for a new one.
[[ "$trusted" == *"file:$name"* ]] || { echo "the signature is of another file: $trusted" >&2; exit 1; }
sum=$(sha256sum "build/dl/$name" | cut -d' ' -f1)
if [[ -n "$new" ]]; then echo "$sum"; exit; fi
[[ "$sum" == "$SODIUM_SHA256" ]] || { echo "unexpected hash: $sum" >&2; exit 1; }
rm -rf build/src
mkdir -p build/src
tar -xzf "build/dl/$name" -C build/src --strip-components=1
echo "libsodium $SODIUM_VERSION: signature and hash are right"
