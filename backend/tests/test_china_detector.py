import pytest

from app.enrich.china_detector import (
    detect_by_llm,
    detect_china_entity,
    score_docket,
)


POSITIVE_CASES = [
    ("SHENZHEN HUAXING TECHNOLOGY CO., LTD.", 0.75),
    ("GUANGZHOU XIAOMANG TRADING CO LTD", 0.75),
    ("ZHEJIANG SOLAR ENERGY GROUP LTD.", 0.7),
    ("Fujian Quanzhou Sunrise Bag Co Ltd", 0.75),
    ("SHANGHAI XINHUI LEATHER FIRM", 0.65),
    ("Beijing Kuaishou Technology Co., Ltd.", 0.75),
    ("Yiwu Junming E-commerce Firm", 0.65),
    ("Wuxi BioTech USA Inc.", 0.55),
    ("Hangzhou Alibaba Advertising Co Ltd", 0.75),
    ("wenzhou_leather_88 (Alibaba seller)", 0.55),
    ("Chongqing Zhongtai Automobile Co Ltd", 0.75),
    ("Ningbo Deye Inverter Technology Co Ltd", 0.75),
]

NEGATIVE_CASES = [
    "Broadcom Inc.",
    "Sunpower Corp.",
    "Nintendo of America Inc.",
    "Louis Vuitton Malletier, S.A.S.",
    "Acme Semiconductor LLC",
    "Securities and Exchange Commission",
    "John Smith",
    "The Partnerships and Unincorporated Associations Identified on Schedule A",
    "Apple Inc.",
    "Microsoft Corporation",
]


@pytest.mark.parametrize("name,min_conf", POSITIVE_CASES)
def test_positive_china_entities(name, min_conf):
    v = detect_china_entity(name)
    assert v.is_china is True, f"{name} -> {v.to_dict()}"
    assert v.confidence >= min_conf, f"{name} conf={v.confidence} < {min_conf}"
    assert v.reasons, "expected at least one reason"


@pytest.mark.parametrize("name", NEGATIVE_CASES)
def test_negative_china_entities(name):
    v = detect_china_entity(name)
    assert v.is_china is False, f"{name} wrongly flagged as China: {v.to_dict()}"


def test_schedule_a_context_boosts_confidence():
    name = "wenzhou_leather_88 (Alibaba seller)"
    without = detect_china_entity(name)
    with_ctx = detect_china_entity(
        name,
        docket_context=(
            "Louis Vuitton v. THE PARTNERSHIPS AND UNINCORPORATED ASSOCIATIONS "
            "IDENTIFIED ON SCHEDULE A"
        ),
    )
    assert with_ctx.confidence >= without.confidence


def test_score_docket_rolls_up_defendants_only():
    parties = [
        {"name": "Nintendo of America Inc.", "party_type": "plaintiff"},
        {"name": "SHENZHEN HUAXING TECHNOLOGY CO., LTD.", "party_type": "defendant"},
        {"name": "GUANGZHOU XIAOMANG TRADING CO LTD", "party_type": "defendant"},
    ]
    result = score_docket(parties, case_name="Nintendo v. Schedule A")
    assert result["is_china"] is True
    assert len(result["matched_parties"]) == 2
    assert all("Nintendo" not in mp["name"] for mp in result["matched_parties"])


def test_score_docket_negative():
    parties = [
        {"name": "Acme Semiconductor LLC", "party_type": "plaintiff"},
        {"name": "Broadcom Inc.", "party_type": "defendant"},
    ]
    result = score_docket(parties, case_name="Acme v. Broadcom")
    assert result["is_china"] is False
    assert result["matched_parties"] == []


def test_llm_detect_is_stub():
    with pytest.raises(NotImplementedError):
        detect_by_llm("anything")


def test_pipeline_on_sample_data_finds_expected_dockets(db_session, monkeypatch):
    """End-to-end mini: ingest samples → enrich → verify ≥3 dockets flagged China."""
    from app import db as db_mod
    from app.enrich.run_enrich import enrich_all
    from app.ingest.courtlistener import ingest_samples

    class _NoClose:
        def __init__(self, real):
            self._r = real

        def close(self):
            pass

        def __getattr__(self, name):
            return getattr(self._r, name)

    monkeypatch.setattr(db_mod, "SessionLocal", lambda: _NoClose(db_session))

    ingest_samples()
    counts = enrich_all()
    assert counts["scanned"] == 5
    assert counts["china_hits"] >= 3, counts
