"""Juriscraper caller tests. We fully mock Juriscraper Site to keep tests
offline and stable — real state-court sites break in CI due to their JS/anti-
scrape behavior; that's why Juriscraper exists in the first place."""
from datetime import date
from unittest.mock import MagicMock, patch

from app.ingest.state_courts import (
    _fake_party_from_case_name,
    ingest_state,
)
from app.models import Court, Docket, Party


def test_synth_parties_from_case_name():
    ps = _fake_party_from_case_name("Acme LLC v. Shenzhen XYZ Tech Co Ltd")
    assert len(ps) == 2
    assert ps[0]["name"] == "Acme LLC"
    assert ps[1]["name"] == "Shenzhen XYZ Tech Co Ltd"
    assert ps[1]["party_types"][0]["name"] == "Defendant"


def test_synth_parties_no_vs_returns_empty():
    assert _fake_party_from_case_name("In re Foo Bar") == []
    assert _fake_party_from_case_name("") == []


def test_ingest_state_with_mocked_juriscraper(db_session):
    """Patch juriscraper.opinions...cal.Site to return 3 fake opinions,
    verify upsert into dockets + parties."""
    fake_site = MagicMock()
    fake_site.case_names = [
        "Nintendo v. Shenzhen Huaxing Technology Co Ltd",
        "In re Zhejiang Solar Ltd.",
        "SEC v. Wuxi BioTech USA Inc.",
    ]
    fake_site.case_dates = [date(2026, 7, 10), date(2026, 7, 11), date(2026, 7, 12)]
    fake_site.docket_numbers = ["S123456", "S123457", "S123458"]
    fake_site.download_urls = ["http://x/1", "http://x/2", "http://x/3"]
    fake_site.parse = MagicMock()

    with patch(
        "juriscraper.opinions.united_states.state.cal.Site", return_value=fake_site, create=True
    ) as _:
        counts = ingest_state("cal", session=db_session)

    assert counts["opinions"] == 3
    court = db_session.query(Court).filter_by(courtlistener_id="cal").one()
    assert court.full_name.startswith("Supreme Court")
    dockets = db_session.query(Docket).all()
    assert len(dockets) == 3

    # Nintendo case should have 2 parties (synthesized from case name)
    nintendo = db_session.query(Docket).filter(Docket.case_name.like("Nintendo%")).one()
    assert len(nintendo.parties) == 2
    def_names = [p.name for p in nintendo.parties if (p.party_type or "").startswith("defendant")]
    assert any("Shenzhen" in n for n in def_names)

    # "In re ..." should have 0 parties (no 'v.')
    in_re = db_session.query(Docket).filter(Docket.case_name.like("In re%")).one()
    assert len(in_re.parties) == 0


def test_ingest_swallows_juriscraper_errors(db_session):
    """State scraper site being down should NOT crash the pipeline; it logs
    and returns zero counts."""
    with patch(
        "juriscraper.opinions.united_states.state.cal.Site",
        side_effect=RuntimeError("site down"),
        create=True,
    ):
        counts = ingest_state("cal", session=db_session)
    assert counts == {"opinions": 0, "parties": 0}


def test_unknown_state_raises():
    import pytest as _p

    with _p.raises(ValueError):
        ingest_state("bogus")
