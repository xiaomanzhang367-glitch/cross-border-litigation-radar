import httpx

from app.ingest.sec_edgar import (
    SecCompany,
    SecEdgarClient,
    _upsert_company,
    ingest_sec_china_companies,
)
from app.models import ChinaRelatedCompany


def test_search_by_country_parses_hits():
    """Mock EDGAR browse-edgar Atom feed and verify CIK extraction."""
    ATOM_PAGE1 = """<?xml version="1.0" encoding="ISO-8859-1"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><content type="text/xml"><company-info><cik>0001478242</cik></company-info></content></entry>
  <entry><content type="text/xml"><company-info><cik>0001800637</cik></company-info></content></entry>
</feed>"""
    ATOM_EMPTY = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>"""

    call_count = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        call_count["n"] += 1
        return httpx.Response(200, text=ATOM_PAGE1 if call_count["n"] == 1 else ATOM_EMPTY)

    transport = httpx.MockTransport(handler)
    cli = SecEdgarClient()
    cli._client = httpx.Client(transport=transport, headers={"User-Agent": "test"})

    ciks = cli.search_ciks_by_country("CN", max_hits=200)
    cli.close()
    assert "0001478242" in ciks
    assert "0001800637" in ciks
    assert len(ciks) == 2


def test_fetch_submission_extracts_metadata():
    fake_json = {
        "cik": "1478242",
        "name": "PDD HOLDINGS INC.",
        "tickers": ["PDD"],
        "sic": "5990",
        "sicDescription": "Retail Stores, NEC",
        "stateOfIncorporation": "E9",
        "addresses": {
            "business": {
                "street1": "28 Lane 588",
                "city": "Shanghai",
                "stateOrCountry": "CN",
            },
            "mailing": {"city": "Shanghai", "stateOrCountry": "CN"},
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=fake_json)

    transport = httpx.MockTransport(handler)
    cli = SecEdgarClient()
    cli._client = httpx.Client(transport=transport, headers={"User-Agent": "test"})

    comp = cli.fetch_company_submission("1478242")
    cli.close()
    assert comp is not None
    assert comp.name == "PDD HOLDINGS INC."
    assert "PDD" in comp.tickers
    assert comp.country == "CN"
    assert comp.state_of_incorp == "E9"
    assert "Shanghai" in (comp.business_address or "")


def test_upsert_is_idempotent(db_session):
    comp = SecCompany(
        cik="0001478242",
        name="PDD HOLDINGS INC.",
        tickers=["PDD"],
        country="CN",
        state_of_incorp="E9",
        sic="5990",
        sic_description="Retail",
        business_address="Shanghai",
        mailing_address="Shanghai",
        via_offshore=True,
    )
    _upsert_company(db_session, comp)
    _upsert_company(db_session, comp)
    db_session.commit()
    rows = db_session.query(ChinaRelatedCompany).filter_by(cik="0001478242").all()
    assert len(rows) == 1
    assert rows[0].via_offshore is True


def test_ingest_end_to_end_mocked(db_session, monkeypatch):
    """搜索 + 详情 两个端点都 mock, 验证 ingest 的端到端逻辑."""
    from app.ingest import sec_edgar

    def fake_search(self, country, max_hits=100):
        # CN 给两家, E9 给一家 (与 CN 有重叠)
        if country == "CN":
            return {"0001478242", "0001800637"}
        if country == "E9":
            return {"0001478242", "0002000001"}
        return set()

    def fake_fetch(self, cik):
        return SecCompany(
            cik=cik.zfill(10),
            name=f"Test Corp {cik}",
            tickers=["TST"],
            country="CN",
            state_of_incorp="E9",
            sic="1234",
            sic_description="Testing",
            business_address="Shanghai",
            mailing_address=None,
        )

    monkeypatch.setattr(sec_edgar.SecEdgarClient, "search_ciks_by_country", fake_search)
    monkeypatch.setattr(sec_edgar.SecEdgarClient, "fetch_company_submission", fake_fetch)

    counts = ingest_sec_china_companies(session=db_session, max_hits_per_country=10)
    # dedup on CIK, so unique count is 3 (CN∪E9 = 3)
    assert counts["searched_ciks"] == 3
    assert counts["fetched"] == 3

    rows = db_session.query(ChinaRelatedCompany).all()
    assert len(rows) == 3
    # 0002000001 只出现在 E9，应标 via_offshore=True
    offshore_only = db_session.query(ChinaRelatedCompany).filter_by(cik="0002000001").one()
    assert offshore_only.via_offshore is True
