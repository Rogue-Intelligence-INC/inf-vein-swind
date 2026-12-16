# inf-vein-swind

Frozen **inf-vein × s-wind** SDK. Own repository — **does not change** the base [inf-vein](https://github.com/Rogue-Intelligence-INC/inf-vein) tree.

## Install (source / encrypted wheel)

```bash
# Source (dev)
set PYTHONPATH=%CD%

# Encrypted wheel (customer)
set INF_VEIN_SWIND_KEY_FILE=C:\path\to\key.b64
pip install --no-index path\to\inf_vein_swind-0.1.0rc1-cp312-none-any.whl
```

## SDK API

```python
from inf_vein_swind import Client

c = Client(swind_bin=r"C:\path\to\swind.exe")
print(c.recognize("110 psig steam electrification with e-boilers…")["best"]["pack_id"])
draft = c.analyze(brief, use_llm=False)
# c.solve(brief, evidence=ev, dir="out/")  # s-wind delivery; PENDING kept
```

See `PACKAGE_README.md`. Build encrypted candidate:

```bash
python tools/build_encrypted_sdk.py --out %USERPROFILE%\.inf-vein-swind\editions\0.1.0rc1 --key-file %USERPROFILE%\.inf-vein-swind\keys\0.1.0rc1.key --new-test-key
```
