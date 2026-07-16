from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Court(Base, TimestampMixin):
    __tablename__ = "courts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    courtlistener_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    jurisdiction: Mapped[str] = mapped_column(String(32))
    citation_string: Mapped[str | None] = mapped_column(String(128), nullable=True)
    url: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Docket(Base, TimestampMixin):
    __tablename__ = "dockets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    courtlistener_id: Mapped[int | None] = mapped_column(Integer, unique=True, index=True, nullable=True)
    pacer_case_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    court_id: Mapped[int | None] = mapped_column(ForeignKey("courts.id"), index=True, nullable=True)
    docket_number: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    case_name: Mapped[str] = mapped_column(String(500))
    case_name_short: Mapped[str | None] = mapped_column(String(255), nullable=True)
    nature_of_suit: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cause: Mapped[str | None] = mapped_column(String(255), nullable=True)
    date_filed: Mapped[datetime | None] = mapped_column(DateTime, index=True, nullable=True)
    date_terminated: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    date_last_filing: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    assigned_to_str: Mapped[str | None] = mapped_column(String(255), nullable=True)
    absolute_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    court: Mapped["Court | None"] = relationship("Court")
    parties: Mapped[list["Party"]] = relationship("Party", back_populates="docket", cascade="all, delete-orphan")
    entries: Mapped[list["DocketEntry"]] = relationship("DocketEntry", back_populates="docket", cascade="all, delete-orphan")
    china_signal: Mapped["ChinaSignal | None"] = relationship(
        "ChinaSignal", back_populates="docket", uselist=False, cascade="all, delete-orphan"
    )
    risk_score: Mapped["RiskScore | None"] = relationship(
        "RiskScore", back_populates="docket", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_dockets_court_filed", "court_id", "date_filed"),)


class Party(Base, TimestampMixin):
    __tablename__ = "parties"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), index=True)
    name: Mapped[str] = mapped_column(String(500), index=True)
    party_type: Mapped[str | None] = mapped_column(String(64), nullable=True)  # plaintiff / defendant / etc
    role_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    extra: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    docket: Mapped["Docket"] = relationship("Docket", back_populates="parties")
    uscc_record: Mapped["UsccRecord | None"] = relationship(
        "UsccRecord",
        back_populates="party",
        uselist=False,
        cascade="all, delete-orphan",
    )


class DocketEntry(Base, TimestampMixin):
    __tablename__ = "docket_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), index=True)
    entry_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    date_filed: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    docket: Mapped["Docket"] = relationship("Docket", back_populates="entries")


class ChinaSignal(Base, TimestampMixin):
    __tablename__ = "china_signals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), unique=True, index=True)
    is_china: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    matched_parties: Mapped[list | None] = mapped_column(JSON, nullable=True)
    reasons: Mapped[list | None] = mapped_column(JSON, nullable=True)
    llm_verdict: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    docket: Mapped["Docket"] = relationship("Docket", back_populates="china_signal")


class RiskScore(Base, TimestampMixin):
    __tablename__ = "risk_scores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), unique=True, index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    tier: Mapped[str] = mapped_column(String(16), default="LOW", index=True)  # LOW/MID/HIGH/CRITICAL
    factors: Mapped[list | None] = mapped_column(JSON, nullable=True)
    answer_deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    docket: Mapped["Docket"] = relationship("Docket", back_populates="risk_score")


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(32), default="user")  # user / lawfirm / admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    watchlists: Mapped[list["Watchlist"]] = relationship("Watchlist", back_populates="user", cascade="all, delete-orphan")


class Watchlist(Base, TimestampMixin):
    __tablename__ = "watchlists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    label: Mapped[str] = mapped_column(String(255))
    keyword: Mapped[str] = mapped_column(String(255), index=True)
    kind: Mapped[str] = mapped_column(String(32), default="company")  # company / uscc / keyword
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped["User"] = relationship("User", back_populates="watchlists")
    alerts: Mapped[list["Alert"]] = relationship("Alert", back_populates="watchlist", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("user_id", "keyword", name="uq_watchlist_user_kw"),)


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(ForeignKey("watchlists.id"), index=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), index=True)
    tier: Mapped[str] = mapped_column(String(16), default="LOW")
    status: Mapped[str] = mapped_column(String(32), default="new")  # new / read / dispatched
    matched_snippet: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    watchlist: Mapped["Watchlist"] = relationship("Watchlist", back_populates="alerts")
    docket: Mapped["Docket"] = relationship("Docket")


class LawFirm(Base, TimestampMixin):
    __tablename__ = "law_firms"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    region: Mapped[str] = mapped_column(String(64))  # US / CN / BOTH
    specialties: Mapped[list | None] = mapped_column(JSON, nullable=True)  # ["IP","Antitrust",...]
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class CaseLead(Base, TimestampMixin):
    __tablename__ = "case_leads"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), index=True)
    law_firm_id: Mapped[int | None] = mapped_column(ForeignKey("law_firms.id"), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open / claimed / engaged / closed
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    docket: Mapped["Docket"] = relationship("Docket")
    law_firm: Mapped["LawFirm | None"] = relationship("LawFirm")


class UsccRecord(Base, TimestampMixin):
    """工商反查结果缓存 (per party name)."""

    __tablename__ = "uscc_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    party_id: Mapped[int | None] = mapped_column(
        ForeignKey("parties.id"), index=True, nullable=True
    )
    query_name: Mapped[str] = mapped_column(String(500), index=True)
    matched: Mapped[bool] = mapped_column(Boolean, default=False)
    provider: Mapped[str] = mapped_column(String(32), default="none")
    uscc: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    name_cn: Mapped[str | None] = mapped_column(String(255), nullable=True)
    province: Mapped[str | None] = mapped_column(String(64), nullable=True)
    city: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    legal_representative: Mapped[str | None] = mapped_column(String(128), nullable=True)
    registered_capital: Mapped[str | None] = mapped_column(String(64), nullable=True)
    business_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    company_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence: Mapped[list | None] = mapped_column(JSON, nullable=True)
    manual_verify_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    party: Mapped["Party | None"] = relationship("Party", back_populates="uscc_record")


class ChinaRelatedCompany(Base, TimestampMixin):
    """SEC EDGAR 中概股 / VIE / 中国相关公司名单.
    源自 SEC 全文检索 country=CN 和 country=E9 (Cayman, 中概股 VIE 常用注册地).
    """

    __tablename__ = "china_related_companies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cik: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(500), index=True)
    tickers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    country: Mapped[str | None] = mapped_column(String(8), nullable=True)
    state_of_incorporation: Mapped[str | None] = mapped_column(String(8), nullable=True)
    sic: Mapped[str | None] = mapped_column(String(8), nullable=True)
    sic_description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    business_address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mailing_address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    via_offshore: Mapped[bool] = mapped_column(Boolean, default=False)


class PipelineRun(Base, TimestampMixin):
    """一次 pipeline 执行的元数据 + 各阶段计数, 供 /pipeline 页展示 24h 时间线."""

    __tablename__ = "pipeline_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    trigger: Mapped[str] = mapped_column(String(32), default="manual")
    days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    limit_: Mapped[int | None] = mapped_column("limit", Integer, nullable=True)
    force_samples: Mapped[bool] = mapped_column(Boolean, default=False)
    counts: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class IngestSourceStatus(Base, TimestampMixin):
    """4 个数据源 (CourtListener / Juriscraper / SEC EDGAR / USCC) 的最新状态,
    供数据引擎面板卡片使用. 每个 source 一行, 每次抓取后 upsert."""

    __tablename__ = "ingest_source_status"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128))
    kind: Mapped[str] = mapped_column(String(32))  # api / scraper / registry
    homepage: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_live: Mapped[bool] = mapped_column(Boolean, default=False)
    uses_samples: Mapped[bool] = mapped_column(Boolean, default=False)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_error_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_stats: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    total_records: Mapped[int] = mapped_column(Integer, default=0)


class ServiceDefectChecklist(Base, TimestampMixin):
    __tablename__ = "service_defect_checklists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    docket_id: Mapped[int] = mapped_column(ForeignKey("dockets.id"), index=True)
    payload: Mapped[dict] = mapped_column(JSON)  # 结构化清单 (items[])
    markdown: Mapped[str] = mapped_column(Text)
    generated_by: Mapped[str] = mapped_column(String(32), default="rule")  # rule / llm

    docket: Mapped["Docket"] = relationship("Docket")
