# Steam / hot-water electrification — candidate set

- **Customer:** `cust-pkg`  
- **Case:** `steam-pkg`  
- **Pack:** `steam_electrification`  
- **Candidates:** 5 (as emitted — not padded)  
- **Evaluated / feasible:** 48 / 12
- **Labels:** recognition_score=263, recognized_pack=steam_electrification, source=inf_vein_industry_recognize
- **Standards priority:** ASME_BPVC → CSA_B51_ONTARIO → ASHRAE_G12_LEGIONELLA → EPA_40CFR98_C1 → CSA_B52_ASHRAE_15_34
- **PENDING scope:** CSA_B51_ONTARIO, REFRIG_CODE_HP

Objective: annualised cost / emissions trade space under ASME scope triage.

| # | Candidate id | Configuration | Value | Gap | Detail |
|---|---|---|---|---|---|

| 1 | `cust-pkg/steam-pkg/alt-1` | e-boiler 2 MW / no steam HP | 1000000/1 | 0.0000 | lowest cost |
| 2 | `cust-pkg/steam-pkg/alt-2` | e-boiler 2 MW / steam HP 500 kW | 1050000/1 | 0.0500 | same e-boiler family |
| 3 | `cust-pkg/steam-pkg/alt-3` | HTHP cascade / no e-boiler | 1100000/1 | 0.1000 | heat-pump led |
| 4 | `cust-pkg/steam-pkg/alt-4` | electrode 1 MW + HTHP | 1120000/1 | 0.1200 | hybrid |
| 5 | `cust-pkg/steam-pkg/alt-5` | gas baseline retrofit | 900000/1 | -0.1000 | keep gas |

Registration / refrigerant codes remain PENDING unless listed as computed.
