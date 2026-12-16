from inf_vein_swind import Client


def test_recognize_steam():
    c = Client()
    hit = c.recognize(
        "Ontario food plant replaces natural-gas steam boilers with electric boilers "
        "and heat pumps at 110 psig; ASME CRN required."
    )
    assert hit["status"] == "matched"
    assert hit["best"]["pack_id"] == "steam_electrification"


def test_analyze_draft():
    c = Client()
    out = c.analyze(
        "Amdahl parallel speedup for n=32 processors",
        customer_id="cust-t",
        case_id="cs-1",
        use_llm=False,
    )
    assert out["request"]["recognized_pack_id"] == "parallel_speedup"
    assert out["pending_still_open"] is True
