#!/usr/bin/env bash
# Download the pinned YANG modules (docs/protokoll.md ch. 4) from YangModels/yang.
# The commit SHA is fixed so the module set is reproducible.
set -euo pipefail

SHA="e13b05c4ddcbfab9170e60dddbbe9eaf6a831964"   # YangModels/yang main, 2026-11-16
BASE="https://raw.githubusercontent.com/YangModels/yang/${SHA}/standard"
DIR="$(cd "$(dirname "$0")" && pwd)/modules"
mkdir -p "$DIR"

# path in repo -> local file name (name@revision.yang)
FILES=(
  "ietf/RFC/ietf-inet-types@2025-12-22.yang"   # RFC 9911; aligned with the server (D-33)
  "ietf/RFC/ietf-yang-types@2025-12-22.yang"   # RFC 9911; aligned with the server (D-33)
  "ietf/RFC/ietf-interfaces@2018-02-20.yang"
  "ietf/RFC/ietf-ip@2018-02-22.yang"
  "ietf/RFC/ietf-routing@2018-03-13.yang"
  "ietf/RFC/ietf-ipv4-unicast-routing@2018-03-13.yang"
  "ietf/RFC/ietf-system@2014-08-06.yang"
  "ietf/RFC/ietf-netconf-acm@2018-02-14.yang"
  "ietf/RFC/ietf-nat@2019-01-10.yang"
  # Added in F1 for the seven areas of docs/protokoll.md ch. 4 (D-33).
  "ietf/RFC/ietf-ipv6-unicast-routing@2018-03-13.yang"
  "ietf/RFC/ietf-ipv6-router-advertisements@2018-03-13.yang"
  "ietf/RFC/ietf-access-control-list@2019-03-04.yang"
  "ietf/RFC/ietf-packet-fields@2019-03-04.yang"
  "ietf/RFC/ietf-ethertypes@2019-03-04.yang"
  "iana/iana-if-type@2026-10-23.yang"
  "iana/iana-crypt-hash@2014-08-06.yang"
)
IEEE=(
  "802/ieee802-types"
  "802.1/ieee802-dot1q-bridge"
  "802.1/ieee802-dot1q-sched"
  "802.1/ieee802-dot1q-sched-bridge"
  "802.1/ieee802-dot1q-types"
)

for f in "${FILES[@]}"; do
  curl -sfL "${BASE}/${f}" -o "${DIR}/$(basename "$f")"
done
# IEEE published files carry no revision in the file name; rename to name@revision.
for p in "${IEEE[@]}"; do
  m="$(basename "$p")"
  tmp="${DIR}/${m}.yang"
  curl -sfL "${BASE}/ieee/published/${p}.yang" -o "$tmp"
  rev=$(grep -m1 -oE 'revision "?[0-9]{4}-[0-9]{2}-[0-9]{2}' "$tmp" | grep -oE '[0-9-]{10}')
  mv "$tmp" "${DIR}/${m}@${rev}.yang"
done
ls -1 "$DIR"
