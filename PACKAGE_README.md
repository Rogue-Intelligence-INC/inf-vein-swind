# inf-vein-swind (encrypted SDK)

Frozen **inf-vein × s-wind** product SDK. Independent repository — does **not** modify the base `inf-vein` tree.

## API

```python
from inf_vein_swind import Client

c = Client(swind_bin=r"C:\path\to\swind.exe")  # optional complete=model_binding.complete
c.recognize("Replace gas steam boilers with e-boilers at 110 psig…")
c.science("thermodynamic heat transfer and fluid continuity…")
out = c.analyze(brief, use_llm=False)          # → IndustryRequest draft
c.solve(brief, evidence=ev, dir="out/")        # → s-wind delivery (PENDING kept)
c.install_fate()                               # optional runtime register into host inf-vein
```

CLI: `inf-vein-swind recognize|science|analyze|install-fate`

## Encryption

Wheel is AES-256-GCM bytecode. Set `INF_VEIN_SWIND_KEY_FILE` to a 32-byte key (base64 text) **outside** the repo. No PyPI; candidate freeze hashes ship on the branch.
