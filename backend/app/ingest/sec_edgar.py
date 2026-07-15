"""SEC EDGAR 中概股 / 中国相关公司抓取.

Strategy:
  1. 通过 EDGAR full-text search `efts.sec.gov` 拉 country=CN 或 stateOfIncorporation=CN
     的 filings, 提取 unique CIK.
  2. 对每个 CIK 拉 `data.sec.gov/submissions/CIK{...}.json` 拿到公司名/地址/SIC.
  3. 追加考虑 country=E9 (Cayman Islands) - 中概股常见 VIE 注册地，标记为
     `via_offshore=True` 供下游打分区分.
  4. 全量存到 `china_related_companies` 表，enrich 阶段 join 匹配被告名.

SEC 规则：
  - 必须发 User-Agent 带联系邮箱（"Sample Company Name AdminContact@samplecompany.com"）
  - 免费, rate 10 req/s
  - 无需 API key
"""
from __future__ import annotations

import argparse
import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import ChinaRelatedCompany

logger = logging.getLogger(__name__)

USER_AGENT = "CrossBorderLitigationRadar radar@example.com"
EDGAR_BROWSE = "https://www.sec.gov/cgi-bin/browse-edgar"
EDGAR_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_MIN_INTERVAL = 0.11  # 10 req/s hard cap; give margin

# SEC state codes for country-of-incorporation:
#   F4 = China (Mainland)
#   E9 = Cayman Islands (中概股 VIE 常见)
#   K3 = Hong Kong
#   U0 = Taiwan  (not中概股, but 有时会被指为"China-related"; 保守起见 default 不含)
COUNTRY_TO_STATE_CODE = {
    "CN": "F4",
    "E9": "E9",
    "HK": "K3",
}


@dataclass
class SecCompany:
    cik: str
    name: str
    tickers: list[str]
    country: str | None
    state_of_incorp: str | None
    sic: str | None
    sic_description: str | None
    business_address: str | None
    mailing_address: str | None
    via_offshore: bool = False


class SecEdgarClient:
    def __init__(self):
        self._client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"},
            timeout=30.0,
        )
        self._last = 0.0

    def close(self) -> None:
        self._client.close()

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last
        if elapsed < SEC_MIN_INTERVAL:
            time.sleep(SEC_MIN_INTERVAL - elapsed)
        self._last = time.monotonic()

    def search_ciks_by_country(self, country: str, max_hits: int = 500) -> set[str]:
        """通过 EDGAR browse-edgar (Atom feed) 拉某注册国 filers 的 CIK.

        SEC full-text search API 的 country 参数指的是文件语言/发行地而非公司注册国,
        所以走传统 cgi-bin/browse-edgar 的 State= 过滤才能真正拿到中概股列表.
        每页 100 条, start= 分页.
        """
        import re as _re

        state_code = COUNTRY_TO_STATE_CODE.get(country, country)
        seen_ciks: set[str] = set()
        for start in range(0, max_hits, 100):
            self._throttle()
            r = self._client.get(
                EDGAR_BROWSE,
                params={
                    "action": "getcompany",
                    "State": state_code,
                    "SIC": "",
                    "dateb": "",
                    "owner": "include",
                    "count": 100,
                    "start": start,
                    "output": "atom",
                },
            )
            if r.status_code != 200:
                logger.warning("EDGAR browse state=%s status=%d", state_code, r.status_code)
                break
            # Atom 里 <cik>0001478242</cik>, 用正则解析比 XML parser 快且稳
            found = _re.findall(r"<cik>(\d{10})</cik>", r.text)
            if not found:
                break
            new_ct = 0
            for cik in found:
                if cik not in seen_ciks:
                    seen_ciks.add(cik)
                    new_ct += 1
            if new_ct == 0:
                break  # 翻到底了
        logger.info("EDGAR state=%s → %d unique CIKs", state_code, len(seen_ciks))
        return seen_ciks

    def fetch_company_submission(self, cik: str) -> SecCompany | None:
        cik10 = cik.zfill(10)
        r = None
        for attempt in range(3):
            self._throttle()
            try:
                r = self._client.get(EDGAR_SUBMISSIONS.format(cik=cik10))
                break
            except httpx.RequestError as e:
                logger.debug("SEC transient error for CIK %s: %s (attempt %d)", cik, e, attempt)
                time.sleep(0.5 * (attempt + 1))
        if r is None or r.status_code != 200:
            logger.debug("Submissions not found for CIK %s (%s)", cik, r.status_code if r else "no response")
            return None
        d = r.json()
        addresses = d.get("addresses", {}) or {}
        biz = addresses.get("business") or {}
        mail = addresses.get("mailing") or {}
        biz_str = ", ".join(
            filter(
                None,
                [biz.get("street1"), biz.get("street2"), biz.get("city"), biz.get("stateOrCountry")],
            )
        ) or None
        mail_str = ", ".join(
            filter(
                None,
                [mail.get("street1"), mail.get("city"), mail.get("stateOrCountry")],
            )
        ) or None
        tickers = d.get("tickers", []) or []
        return SecCompany(
            cik=cik10,
            name=d.get("name") or "",
            tickers=tickers[:5],
            country=biz.get("stateOrCountry") or None,
            state_of_incorp=d.get("stateOfIncorporation") or None,
            sic=d.get("sic") or None,
            sic_description=d.get("sicDescription") or None,
            business_address=biz_str,
            mailing_address=mail_str,
        )


def _upsert_company(db: Session, comp: SecCompany) -> ChinaRelatedCompany:
    existing = db.query(ChinaRelatedCompany).filter_by(cik=comp.cik).one_or_none()
    fields = {
        "name": comp.name,
        "tickers": comp.tickers,
        "country": comp.country,
        "state_of_incorporation": comp.state_of_incorp,
        "sic": comp.sic,
        "sic_description": comp.sic_description,
        "business_address": comp.business_address,
        "mailing_address": comp.mailing_address,
        "via_offshore": comp.via_offshore,
    }
    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
        db.flush()
        return existing
    row = ChinaRelatedCompany(cik=comp.cik, **fields)
    db.add(row)
    db.flush()
    return row


def ingest_sec_china_companies(
    countries: tuple[str, ...] = ("CN",),
    include_offshore: bool = True,
    max_hits_per_country: int = 100,
    session: Session | None = None,
) -> dict[str, int]:
    """主入口: 抓中国相关公司, 落地 china_related_companies.

    - countries: 主抓 CN；`include_offshore=True` 时额外抓 E9 (Cayman)
      并标 via_offshore=True (中概股 VIE 常用)
    """
    counts = {"searched_ciks": 0, "fetched": 0, "written": 0}
    cli = SecEdgarClient()
    db = session or SessionLocal()
    own_session = session is None
    try:
        target_countries = list(countries)
        offshore_ciks: set[str] = set()
        if include_offshore and "E9" not in target_countries:
            target_countries.append("E9")

        all_ciks: dict[str, bool] = {}  # cik -> via_offshore
        for c in target_countries:
            ciks = cli.search_ciks_by_country(c, max_hits=max_hits_per_country)
            for cik in ciks:
                if c == "E9":
                    offshore_ciks.add(cik)
                all_ciks.setdefault(cik, False)
                if c == "E9" and cik not in all_ciks:
                    all_ciks[cik] = True
        counts["searched_ciks"] = len(all_ciks)

        for cik in all_ciks:
            comp = cli.fetch_company_submission(cik)
            if not comp:
                continue
            comp.via_offshore = cik in offshore_ciks
            _upsert_company(db, comp)
            counts["fetched"] += 1
            counts["written"] += 1
            if counts["written"] % 50 == 0:
                db.commit()
                logger.info("Progress: %d companies written", counts["written"])
        db.commit()
    finally:
        cli.close()
        if own_session:
            db.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest SEC EDGAR China-related companies")
    parser.add_argument("--max-hits", type=int, default=100)
    parser.add_argument("--no-offshore", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    counts = ingest_sec_china_companies(
        include_offshore=not args.no_offshore,
        max_hits_per_country=args.max_hits,
    )
    print(f"SEC ingest done: {counts}")


if __name__ == "__main__":
    main()
