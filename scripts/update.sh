#!/usr/bin/env bash
# Looks for a newer libsodium. If there is one and its signature is right, writes it in version.conf and prints its version.
set -euo pipefail
cd "$(dirname "$0")/.."
source ./version.conf
tag=$(gh api repos/jedisct1/libsodium/releases/latest --jq .tag_name)
[[ "$tag" =~ ^([0-9]+\.[0-9]+\.[0-9]+)-RELEASE$ ]] || { echo "unexpected tag: $tag" >&2; exit 1; }
new=${BASH_REMATCH[1]}
newest=$(printf '%s\n%s\n' "$SODIUM_VERSION" "$new" | sort -V | tail -1)
if [[ "$new" == "$SODIUM_VERSION" || "$newest" != "$new" ]]; then echo "libsodium $SODIUM_VERSION is the latest" >&2; exit; fi
sum=$(scripts/fetch.sh --new "$new")
[[ "$sum" =~ ^[0-9a-f]{64}$ ]] || { echo "no hash" >&2; exit 1; }
sed -i -E "s/^SODIUM_VERSION=.*/SODIUM_VERSION=$new/; s/^SODIUM_SHA256=.*/SODIUM_SHA256=$sum/; s/^REVISION=.*/REVISION=1/" version.conf
echo "$new"
