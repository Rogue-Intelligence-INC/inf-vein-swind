#!/usr/bin/env bash
# Cross-platform (Linux/macOS) installer for inf-vein-swind encrypted wheel.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
VERSION="0.1.0rc1"
WHEEL="$ROOT/inf_vein_swind-${VERSION}-cp312-none-any.whl"
CAND="$ROOT/candidate.json"
PY="${PYTHON:-python3}"

if [[ ! -f "$WHEEL" ]]; then
  echo "missing wheel: $WHEEL" >&2
  exit 1
fi

EXPECTED="$($PY -c "import json; print(json.load(open('$CAND',encoding='utf-8'))['wheel_sha256'])")"
GOT="$($PY -c "import hashlib; print(hashlib.sha256(open('$WHEEL','rb').read()).hexdigest())")"
if [[ "$EXPECTED" != "$GOT" ]]; then
  echo "sha256 mismatch: $GOT != $EXPECTED" >&2
  exit 1
fi
echo "sha256 OK $GOT"

if [[ -z "${INF_VEIN_SWIND_KEY_FILE:-}" ]]; then
  echo "Set INF_VEIN_SWIND_KEY_FILE to the 32-byte base64 key file (never shipped in the kit)." >&2
  exit 1
fi
if [[ ! -f "$INF_VEIN_SWIND_KEY_FILE" ]]; then
  echo "key file not found: $INF_VEIN_SWIND_KEY_FILE" >&2
  exit 1
fi

$PY -m pip install "cryptography>=42"
$PY -m pip install --no-index --no-deps --force-reinstall "$WHEEL"
$PY -c "from inf_vein_swind import Client, __version__; c=Client(); print('OK', __version__, c.recognize('110 psig steam e-boiler heat pump')['best']['pack_id'])"
echo "install complete"
