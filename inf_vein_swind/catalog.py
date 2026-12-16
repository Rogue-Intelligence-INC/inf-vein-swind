"""Built-in industry + science topic catalog for Fate recognition (inf-vein native).

Pack ids align with s-wind compute packs when present. Recognition does not require
the swind binary; solve/assemble still does.
"""
from __future__ import annotations

# Compute packs that s-wind can run today (id → metadata).
INDUSTRY_PACKS: list[dict] = [
    {
        "id": "steam_electrification",
        "title": "Industrial steam / hot-water electrification",
        "sector": "thermal",
        "maturity": "compute",
        "standards": ["ASME_BPVC", "CSA_B51_ONTARIO", "EPA_40CFR98_C1", "ASHRAE_G12_LEGIONELLA"],
        "tags": ["steam", "electrification", "boiler", "heat_pump", "food_process", "eboil"],
        "science": ["thermodynamics", "heat_transfer"],
        "lexicon": [
            "steam", "boiler", "electrification", "heat pump", "hthp", "eboil", "electrode",
            "sanitation", "washdown", "psig", "crn", "asme", "natural gas", "decarb",
        ],
        "pending_scope": ["CSA_B51_ONTARIO", "REFRIG_CODE_HP"],
        "optimizer_example": "maple_leaf_steam_electrification_optimize",
    },
    {
        "id": "pv_bess_sizing",
        "title": "PV + BESS sizing",
        "sector": "solar",
        "maturity": "compute",
        "standards": ["GB_50797", "NEC_690", "IEC_62548"],
        "tags": ["pv", "bess", "solar", "storage", "inverter"],
        "science": ["electromagnetism", "optimization_math"],
        "lexicon": ["photovoltaic", "pv", "bess", "battery storage", "inverter", "string", "tariff", "kwh"],
        "pending_scope": [],
        "optimizer_example": "pv_bess_optimize",
    },
    {
        "id": "battery_pack_config",
        "title": "Stationary battery pack series/parallel",
        "sector": "energy_storage",
        "maturity": "compute",
        "standards": ["IEC_62619", "NFPA_855", "UL_9540"],
        "tags": ["battery", "ess", "nfpa855", "iec62619"],
        "science": ["electromagnetism", "thermodynamics"],
        "lexicon": ["battery pack", "series parallel", "nfpa 855", "iec 62619", "ess", "fire area"],
        "pending_scope": ["UL_9540"],
        "optimizer_example": "battery_pack_config_optimize",
    },
    {
        "id": "pump_piping_lcc",
        "title": "Pump + piping life-cycle cost",
        "sector": "process",
        "maturity": "compute",
        "standards": ["ASME_B31_3", "ASME_B36_10M", "ASME_B16_5", "ANSI_HI_NPSH"],
        "tags": ["pump", "piping", "lcc", "b31_3", "npsh"],
        "science": ["fluid_dynamics", "optimization_math"],
        "lexicon": ["pump", "piping", "npsh", "b31.3", "flange", "life cycle", "lcc", "impeller"],
        "pending_scope": [],
        "optimizer_example": "pump_piping_lcc_optimize",
    },
    {
        "id": "pipeline_cleaning",
        "title": "Pipeline cleaning / pigging",
        "sector": "oil_gas",
        "maturity": "compute",
        "standards": ["ASME_B36_10M", "ASME_B16_5"],
        "tags": ["pipeline", "pigging", "cleaning", "oil_gas"],
        "science": ["fluid_dynamics"],
        "lexicon": ["pigging", "pipeline cleaning", "foam pig", "ice pig", "gathering line"],
        "pending_scope": [],
        "optimizer_example": "ypf_pipeline_cleaning_optimize",
    },
    {
        "id": "utility_detection",
        "title": "Subsurface utility detection",
        "sector": "geophysics",
        "maturity": "compute",
        "standards": ["PAS128", "ASCE38"],
        "tags": ["utility", "gpr", "pas128", "geophysics"],
        "science": ["geophysics_basics", "electromagnetism"],
        "lexicon": ["gpr", "utility detection", "pas128", "asce 38", "subsurface", "cable locate"],
        "pending_scope": [],
        "optimizer_example": "syria_utility_detect_optimize",
    },
    {
        "id": "cold_storage_tes",
        "title": "Cold storage + thermal energy storage",
        "sector": "cold_chain",
        "maturity": "compute",
        "standards": ["CODEX_CXC8", "ASHRAE_15", "IIAR"],
        "tags": ["cold_storage", "tes", "refrigeration", "food"],
        "science": ["thermodynamics", "heat_transfer"],
        "lexicon": ["cold storage", "thermal storage", "tes", "ammonia", "refrigeration", "freezer"],
        "pending_scope": ["REFRIG_SAFETY"],
        "optimizer_example": "cold_storage_tes_optimize",
    },
    {
        "id": "materials_traceability",
        "title": "Materials identification / traceability",
        "sector": "logistics",
        "maturity": "compute",
        "standards": ["BARCODE_SUBSTITUTION", "VISUAL_RETRIEVAL"],
        "tags": ["traceability", "barcode", "warehouse", "logistics"],
        "science": ["information_theory"],
        "lexicon": ["traceability", "barcode", "sku", "warehouse pick", "material id"],
        "pending_scope": [],
        "optimizer_example": "ypf_traceability_optimize",
    },
    {
        "id": "adaptive_loading",
        "title": "Closed-fleet adaptive loading",
        "sector": "mining",
        "maturity": "compute",
        "standards": ["CAT_PRODUCTIVITY"],
        "tags": ["loading", "fleet", "mining", "earthmoving"],
        "science": ["classical_mechanics", "optimization_math"],
        "lexicon": ["loader", "haul truck", "payload", "cycle time", "bucket", "fleet"],
        "pending_scope": [],
        "optimizer_example": "adaptive_loading_optimize",
    },
    {
        "id": "factory_cutting",
        "title": "Factory bar cutting",
        "sector": "manufacturing",
        "maturity": "compute",
        "standards": [],
        "tags": ["cutting", "factory", "steel", "nesting"],
        "science": ["optimization_math", "discrete_math"],
        "lexicon": ["cutting stock", "bar cutting", "nesting", "kerf", "steel bar"],
        "pending_scope": [],
        "optimizer_example": "factory_cutting_pilot_20261122",
    },
    {
        "id": "city_resource",
        "title": "Municipal crew allocation",
        "sector": "municipal",
        "maturity": "compute",
        "standards": [],
        "tags": ["city", "311", "crew", "municipal"],
        "science": ["optimization_math"],
        "lexicon": ["311", "crew allocation", "municipal", "work order", "service request"],
        "pending_scope": [],
        "optimizer_example": "city_resource_optimize",
    },
    {
        "id": "parallel_speedup",
        "title": "CS parallel speedup (Amdahl / Gustafson)",
        "sector": "cs",
        "maturity": "compute",
        "standards": ["AMDAHL_1967", "GUSTAFSON_1988"],
        "tags": ["cs", "parallel", "amdahl", "gustafson", "scalability"],
        "science": ["algorithms_basics", "numerical_computing"],
        "lexicon": ["amdahl", "gustafson", "parallel speedup", "processor count", "serial fraction"],
        "pending_scope": ["VENDOR_SPEEDUP_CLAIM"],
        "optimizer_example": "cs_parallel_speedup_optimize",
    },
    {
        "id": "queueing_littles",
        "title": "CS queueing (Little's Law)",
        "sector": "cs",
        "maturity": "compute",
        "standards": ["LITTLE_1961"],
        "tags": ["cs", "queue", "littles", "sre", "latency"],
        "science": ["probability_basics", "statistics_basics"],
        "lexicon": ["little's law", "queueing", "latency", "throughput", "slo", "arrival rate"],
        "pending_scope": ["DISTRIBUTION_TAIL"],
        "optimizer_example": "",
    },
    {
        "id": "roofline_capacity",
        "title": "CS Roofline capacity",
        "sector": "cs",
        "maturity": "compute",
        "standards": ["ROOFLINE_2009"],
        "tags": ["cs", "roofline", "hpc", "bandwidth"],
        "science": ["numerical_computing", "algorithms_basics"],
        "lexicon": ["roofline", "arithmetic intensity", "bandwidth bound", "flops", "hpc"],
        "pending_scope": ["PERF_COUNTER_TRACE"],
        "optimizer_example": "",
    },
]

# Science / mathematics subject markers (align with s-wind knowledge_base/subjects).
SCIENCE_FIELDS: list[dict] = [
    {
        "id": "mathematics",
        "subjects": ["algebra_basics", "linear_algebra", "calculus_limits", "probability_basics",
                     "statistics_basics", "discrete_math", "numerical_analysis", "optimization_math"],
        "lexicon": ["algebra", "matrix", "derivative", "integral", "probability", "variance",
                    "binomial", "optimization", "convex", "simplex"],
    },
    {
        "id": "physics",
        "subjects": ["classical_mechanics", "thermodynamics", "electromagnetism", "waves_optics",
                     "fluid_dynamics", "statistical_mechanics"],
        "lexicon": ["newton", "energy", "momentum", "carnot", "ideal gas", "ohm", "faraday",
                    "bernoulli", "continuity", "wavelength", "thermodynamic"],
    },
    {
        "id": "chemistry",
        "subjects": ["general_chemistry", "physical_chemistry", "analytical_chemistry"],
        "lexicon": ["mole", "stoichiometry", "equilibrium", "arrhenius", "beer-lambert", "ph"],
    },
    {
        "id": "computing",
        "subjects": ["algorithms_basics", "information_theory", "numerical_computing"],
        "lexicon": [
            "algorithm", "complexity", "entropy", "bit", "numerical", "floating point",
            "amdahl", "gustafson", "speedup", "parallel", "queueing", "little's law",
            "littles", "latency", "throughput", "roofline", "bandwidth", "hpc",
        ],
    },
    {
        "id": "engineering_science",
        "subjects": ["heat_transfer", "statics_strength", "transport_phenomena", "control_markers"],
        "lexicon": ["heat transfer", "conduction", "convection", "stress", "strain", "reynolds",
                    "control loop", "pid"],
    },
    {
        "id": "earth_science",
        "subjects": ["geology_basics", "geophysics_basics", "hydrology", "meteorology"],
        "lexicon": ["geology", "geophysics", "seismic", "hydrology", "rainfall", "groundwater"],
    },
]


def pack_by_id(pack_id: str) -> dict | None:
    for p in INDUSTRY_PACKS:
        if p["id"] == pack_id:
            return p
    return None


def pack_ids() -> list[str]:
    return [p["id"] for p in INDUSTRY_PACKS]
