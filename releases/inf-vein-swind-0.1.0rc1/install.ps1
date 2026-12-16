# Cross-platform (Windows PowerShell) installer for inf-vein-swind encrypted wheel.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Version = "0.1.0rc1"
$Wheel = Join-Path $Root "inf_vein_swind-$Version-cp312-none-any.whl"
$Cand = Join-Path $Root "candidate.json"
$Py = if ($env:PYTHON) { $env:PYTHON } else { "python" }

if (-not (Test-Path $Wheel)) { throw "missing wheel: $Wheel" }
$expected = (Get-Content $Cand -Raw | ConvertFrom-Json).wheel_sha256
$sha = [System.BitConverter]::ToString(
  [System.Security.Cryptography.SHA256]::Create().ComputeHash([System.IO.File]::ReadAllBytes($Wheel))
).Replace("-", "").ToLowerInvariant()
if ($sha -ne $expected) { throw "sha256 mismatch: $sha != $expected" }
Write-Host "sha256 OK $sha"

if (-not $env:INF_VEIN_SWIND_KEY_FILE) {
  throw "Set INF_VEIN_SWIND_KEY_FILE to the 32-byte base64 key file (never shipped in the kit)."
}
if (-not (Test-Path $env:INF_VEIN_SWIND_KEY_FILE)) {
  throw "key file not found: $($env:INF_VEIN_SWIND_KEY_FILE)"
}

& $Py -m pip install "cryptography>=42"
& $Py -m pip install --no-index --no-deps --force-reinstall $Wheel
& $Py -c "from inf_vein_swind import Client, __version__; c=Client(); print('OK', __version__, c.recognize('110 psig steam e-boiler heat pump')['best']['pack_id'])"
Write-Host "install complete"
