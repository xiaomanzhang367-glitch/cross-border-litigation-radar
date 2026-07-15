"""Fallback sample docket data.

Used when COURTLISTENER_TOKEN is not set, so the full pipeline (ingest → enrich →
score → alert → UI) can be demoed end-to-end without waiting on API credentials.

Structure mirrors real CourtListener /dockets/ v4 responses so the same upsert
code path exercises real data once the token is added.
"""
from __future__ import annotations

SAMPLE_COURTS = [
    {
        "id": "nysd",
        "full_name": "United States District Court for the Southern District of New York",
        "jurisdiction": "FD",
        "citation_string": "S.D.N.Y.",
        "url": "https://www.nysd.uscourts.gov/",
    },
    {
        "id": "cacd",
        "full_name": "United States District Court for the Central District of California",
        "jurisdiction": "FD",
        "citation_string": "C.D. Cal.",
        "url": "https://www.cacd.uscourts.gov/",
    },
    {
        "id": "ilnd",
        "full_name": "United States District Court for the Northern District of Illinois",
        "jurisdiction": "FD",
        "citation_string": "N.D. Ill.",
        "url": "https://www.ilnd.uscourts.gov/",
    },
    {
        "id": "txed",
        "full_name": "United States District Court for the Eastern District of Texas",
        "jurisdiction": "FD",
        "citation_string": "E.D. Tex.",
        "url": "https://www.txed.uscourts.gov/",
    },
]


SAMPLE_DOCKETS = [
    {
        "id": 900001,
        "court": "nysd",
        "docket_number": "1:26-cv-05001",
        "case_name": "Nintendo of America Inc. v. THE PARTNERSHIPS AND UNINCORPORATED ASSOCIATIONS IDENTIFIED ON SCHEDULE A",
        "case_name_short": "Nintendo v. Schedule A",
        "nature_of_suit": "840 Trademark",
        "cause": "15:1114 Trademark Infringement",
        "date_filed": "2026-07-10",
        "assigned_to_str": "Judge Jesse M. Furman",
        "absolute_url": "/docket/900001/nintendo-schedule-a/",
        "pacer_case_id": "601001",
        "_sample_parties": [
            {"name": "Nintendo of America Inc.", "party_types": [{"name": "Plaintiff"}]},
            {"name": "SHENZHEN HUAXING TECHNOLOGY CO., LTD.", "party_types": [{"name": "Defendant"}]},
            {"name": "GUANGZHOU XIAOMANG TRADING CO LTD", "party_types": [{"name": "Defendant"}]},
            {"name": "Yiwu Junming E-commerce Firm", "party_types": [{"name": "Defendant"}]},
        ],
    },
    {
        "id": 900002,
        "court": "cacd",
        "docket_number": "2:26-cv-04321",
        "case_name": "Sunpower Corp. v. Zhejiang Solar Energy Group Ltd.",
        "case_name_short": "Sunpower v. Zhejiang Solar",
        "nature_of_suit": "830 Patent",
        "cause": "35:271 Patent Infringement",
        "date_filed": "2026-07-09",
        "assigned_to_str": "Judge R. Gary Klausner",
        "absolute_url": "/docket/900002/sunpower-zhejiang/",
        "pacer_case_id": "601002",
        "_sample_parties": [
            {"name": "Sunpower Corp.", "party_types": [{"name": "Plaintiff"}]},
            {"name": "ZHEJIANG SOLAR ENERGY GROUP LTD.", "party_types": [{"name": "Defendant"}]},
        ],
    },
    {
        "id": 900003,
        "court": "ilnd",
        "docket_number": "1:26-cv-03876",
        "case_name": "Louis Vuitton Malletier, S.A.S. v. THE PARTNERSHIPS AND UNINCORPORATED ASSOCIATIONS IDENTIFIED ON SCHEDULE A",
        "case_name_short": "Louis Vuitton v. Schedule A",
        "nature_of_suit": "840 Trademark",
        "cause": "15:1114 Trademark Infringement",
        "date_filed": "2026-07-08",
        "assigned_to_str": "Judge Sara L. Ellis",
        "absolute_url": "/docket/900003/lv-schedule-a/",
        "pacer_case_id": "601003",
        "_sample_parties": [
            {"name": "Louis Vuitton Malletier, S.A.S.", "party_types": [{"name": "Plaintiff"}]},
            {"name": "Fujian Quanzhou Sunrise Bag Co Ltd", "party_types": [{"name": "Defendant"}]},
            {"name": "SHANGHAI XINHUI LEATHER FIRM", "party_types": [{"name": "Defendant"}]},
            {"name": "wenzhou_leather_88 (Alibaba seller)", "party_types": [{"name": "Defendant"}]},
        ],
    },
    {
        "id": 900004,
        "court": "txed",
        "docket_number": "2:26-cv-00721",
        "case_name": "Acme Semiconductor LLC v. Broadcom Inc.",
        "case_name_short": "Acme v. Broadcom",
        "nature_of_suit": "830 Patent",
        "cause": "35:271 Patent Infringement",
        "date_filed": "2026-07-11",
        "assigned_to_str": "Judge Rodney Gilstrap",
        "absolute_url": "/docket/900004/acme-broadcom/",
        "pacer_case_id": "601004",
        "_sample_parties": [
            {"name": "Acme Semiconductor LLC", "party_types": [{"name": "Plaintiff"}]},
            {"name": "Broadcom Inc.", "party_types": [{"name": "Defendant"}]},
        ],
    },
    {
        "id": 900005,
        "court": "cacd",
        "docket_number": "2:26-cv-04555",
        "case_name": "SEC v. Wuxi BioTech USA Inc. et al.",
        "case_name_short": "SEC v. Wuxi BioTech",
        "nature_of_suit": "850 Securities/Commodities",
        "cause": "15:78j(b) Securities Fraud",
        "date_filed": "2026-07-12",
        "assigned_to_str": "Judge Otis D. Wright, II",
        "absolute_url": "/docket/900005/sec-wuxi/",
        "pacer_case_id": "601005",
        "_sample_parties": [
            {"name": "Securities and Exchange Commission", "party_types": [{"name": "Plaintiff"}]},
            {"name": "Wuxi BioTech USA Inc.", "party_types": [{"name": "Defendant"}]},
            {"name": "Li Wei", "party_types": [{"name": "Defendant"}]},
            {"name": "Zhang Xiaoming", "party_types": [{"name": "Defendant"}]},
        ],
    },
]
