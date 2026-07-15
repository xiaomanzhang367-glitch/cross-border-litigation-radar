from datetime import datetime

from app.models import (
    Alert,
    ChinaSignal,
    Court,
    Docket,
    LawFirm,
    Party,
    RiskScore,
    User,
    Watchlist,
)


def test_can_create_full_docket_graph(db_session):
    court = Court(courtlistener_id="nysd", full_name="SDNY", jurisdiction="FD")
    db_session.add(court)
    db_session.flush()

    docket = Docket(
        courtlistener_id=12345,
        court_id=court.id,
        docket_number="1:26-cv-99999",
        case_name="Acme LLC v. Shenzhen XYZ Tech Co Ltd",
        nature_of_suit="820 IP - Copyrights",
        date_filed=datetime(2026, 7, 10),
    )
    db_session.add(docket)
    db_session.flush()

    db_session.add_all(
        [
            Party(docket_id=docket.id, name="Acme LLC", party_type="plaintiff"),
            Party(docket_id=docket.id, name="SHENZHEN XYZ TECH CO LTD", party_type="defendant"),
        ]
    )
    db_session.add(
        ChinaSignal(
            docket_id=docket.id,
            is_china=True,
            confidence=0.92,
            matched_parties=[{"name": "SHENZHEN XYZ TECH CO LTD"}],
            reasons=["contains 'SHENZHEN'", "'CO LTD' suffix"],
        )
    )
    db_session.add(
        RiskScore(docket_id=docket.id, score=78.5, tier="HIGH", factors=["IP suit", "China defendant"])
    )
    db_session.commit()

    fetched = db_session.query(Docket).filter_by(courtlistener_id=12345).one()
    assert fetched.case_name.startswith("Acme LLC")
    assert len(fetched.parties) == 2
    assert fetched.china_signal.is_china is True
    assert fetched.risk_score.tier == "HIGH"


def test_user_watchlist_alert(db_session):
    user = User(email="pm@example.com", hashed_password="x", display_name="PM")
    db_session.add(user)
    db_session.flush()

    wl = Watchlist(user_id=user.id, label="my-brand", keyword="Shenzhen XYZ")
    db_session.add(wl)
    db_session.flush()

    court = Court(courtlistener_id="ca", full_name="CDCA", jurisdiction="FD")
    docket = Docket(
        courtlistener_id=1, court=court, case_name="Some case", date_filed=datetime(2026, 7, 1)
    )
    db_session.add_all([court, docket])
    db_session.flush()

    alert = Alert(watchlist_id=wl.id, docket_id=docket.id, tier="HIGH", matched_snippet="Shenzhen XYZ")
    db_session.add(alert)
    db_session.commit()

    got = db_session.query(Alert).one()
    assert got.watchlist.user.email == "pm@example.com"
    assert got.docket.case_name == "Some case"


def test_law_firm_specialties_json(db_session):
    lf = LawFirm(
        name="Doe & Associates",
        region="US",
        specialties=["IP", "Antitrust"],
        contact_email="hello@example.com",
    )
    db_session.add(lf)
    db_session.commit()

    got = db_session.query(LawFirm).one()
    assert "IP" in got.specialties
