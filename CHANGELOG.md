# Changelog

## 0.1.0rc1 — Fate hardening (PR #1, merged to `main` as `b77cd4c`, 2026-12-17)

- **Fate enforcement**: all 7 `Client` methods (`recognize`, `science`, `analyze`, `solve`, `route`, `assemble`, `export`) and the CLI (`recognize`, `science`, `analyze`, `solve`, `install-fate`) run through the host `valhalla_server.fate_runtime.execute`. A missing host raises `FateUnavailableError` (CLI exit code 3); there is no silent fallback. LLM calls go through the host `valhalla_server.fate_semantics.call` only.
- **No default industry pack**: removed the hardcoded `steam_electrification` fallback. Briefs without sufficient industry evidence (for example general physics/science briefs) return `unmatched`; `science` still identifies the science domain; `analyze` / `solve` report `unresolved`.
- **Caller IDs preserved**: caller-supplied `customer_id` / `case_id` and the `Client` defaults are kept when `use_llm=True`; LLM suggestions stay in the separate `llm` field.
- **rc27 `swind_bridge` integration**: added `fate_adapter.provide` and the entry point `swind = inf_vein_swind.fate_adapter:provide` (group `inf_vein.fate_extensions`), plus `fate_adapter.run_bridge`.
- **Release refresh** (`1912ed7`): rebuilt encrypted wheel and cross-platform kits.
  - wheel `e13aed8fa6136ac81a3ee95031bb6a7449a8f665c7cec22179dc30685f795597`
  - zip `20cb2d759ad4991a8c7aa962543f4858149d2dd18517b365abc99c2fc2979832`
  - tar.gz `33ed3b3cfa015b5198749d9c5c8d50c02451cd0b413937f650c2942d8a214234`
- **Verification (unofficial, local)**: CPU pytest 44/44 passed; 24B real-model integration check: 10/10 bridge calls completed through Fate, physics brief `unmatched`, caller IDs preserved; rebuilt wheel auto-discovered by `swind_bridge` in an isolated venv.
