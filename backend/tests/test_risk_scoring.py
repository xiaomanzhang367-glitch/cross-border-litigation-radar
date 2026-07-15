from datetime import datetime, timedelta

from app.scoring.risk import score_docket_risk


NOW = datetime(2026, 7, 15, 12, 0, 0)


def test_critical_schedule_a_sweep():
    r = score_docket_risk(
        date_filed=NOW - timedelta(days=1),
        nature_of_suit="840 Trademark",
        cause="15:1114 Trademark Infringement",
        case_name="Nintendo v. THE PARTNERSHIPS AND UNINCORPORATED ASSOCIATIONS ...",
        court_cl_id="nysd",
        china_confidence=0.93,
        defendant_count=200,
        now=NOW,
    )
    assert r.tier == "CRITICAL"
    assert r.score >= 80
    labels = " ".join(f["label"] for f in r.factors)
    assert "Schedule A" in labels
    assert "IP" in labels or "trademark" in labels.lower()


def test_high_china_ip_no_schedule_a():
    r = score_docket_risk(
        date_filed=NOW - timedelta(days=1),
        nature_of_suit="830 Patent",
        cause="35:271 Patent Infringement",
        case_name="Sunpower v. Zhejiang Solar",
        court_cl_id="cacd",
        china_confidence=0.83,
        defendant_count=1,
        now=NOW,
    )
    assert r.tier in ("HIGH", "MID"), r.to_dict()
    assert 45 <= r.score <= 80


def test_mid_securities():
    r = score_docket_risk(
        date_filed=NOW - timedelta(days=10),
        nature_of_suit="850 Securities",
        cause="15:78j(b)",
        case_name="SEC v. Wuxi BioTech USA Inc.",
        court_cl_id="cacd",
        china_confidence=0.78,
        defendant_count=3,
        now=NOW,
    )
    assert r.tier in ("HIGH", "MID"), r.to_dict()


def test_low_pure_us_contract_case():
    r = score_docket_risk(
        date_filed=NOW - timedelta(days=1),
        nature_of_suit="190 Other Contract",
        cause="28:1332 Diversity",
        case_name="Smith v. Jones LLC",
        court_cl_id="wyd",  # low-activity court
        china_confidence=0.0,
        defendant_count=1,
        now=NOW,
    )
    assert r.tier == "LOW", r.to_dict()
    assert r.score < 31


def test_edtx_patent_without_china_is_mid_not_critical():
    """EDTX patent suits are default-magnet forum; MID tier fits even without CN defendant."""
    r = score_docket_risk(
        date_filed=NOW - timedelta(days=1),
        nature_of_suit="830 Patent",
        cause="35:271",
        case_name="Acme v. Broadcom",
        court_cl_id="txed",
        china_confidence=0.0,
        defendant_count=1,
        now=NOW,
    )
    assert r.tier == "MID", r.to_dict()


def test_answer_deadline_computed():
    filed = NOW - timedelta(days=5)
    r = score_docket_risk(
        date_filed=filed,
        nature_of_suit="840 Trademark",
        cause=None,
        case_name="X v. Y",
        court_cl_id="nysd",
        china_confidence=0.5,
        defendant_count=1,
        now=NOW,
    )
    assert r.answer_deadline == filed + timedelta(days=21)


def test_deadline_urgency_boost():
    filed_early = NOW - timedelta(days=1)
    filed_urgent = NOW - timedelta(days=17)  # 4 days left
    early = score_docket_risk(
        date_filed=filed_early, nature_of_suit=None, cause=None, case_name="X",
        court_cl_id=None, china_confidence=0.5, defendant_count=1, now=NOW,
    )
    urgent = score_docket_risk(
        date_filed=filed_urgent, nature_of_suit=None, cause=None, case_name="X",
        court_cl_id=None, china_confidence=0.5, defendant_count=1, now=NOW,
    )
    assert urgent.score > early.score
