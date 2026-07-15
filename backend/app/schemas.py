"""Pydantic schemas exposed via the API."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_hours: int


class UserOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str | None
    role: str
    model_config = ConfigDict(from_attributes=True)


class CourtOut(BaseModel):
    id: int
    courtlistener_id: str
    full_name: str
    jurisdiction: str
    citation_string: str | None = None
    model_config = ConfigDict(from_attributes=True)


class UsccRecordOut(BaseModel):
    matched: bool
    provider: str
    uscc: str | None = None
    name_cn: str | None = None
    province: str | None = None
    city: str | None = None
    address: str | None = None
    legal_representative: str | None = None
    registered_capital: str | None = None
    business_scope: str | None = None
    company_type: str | None = None
    confidence: float = 0.0
    evidence: list[str] | None = None
    manual_verify_url: str | None = None
    model_config = ConfigDict(from_attributes=True)


class PartyOut(BaseModel):
    id: int
    name: str
    party_type: str | None
    uscc_record: UsccRecordOut | None = None
    model_config = ConfigDict(from_attributes=True)


class ChinaSignalOut(BaseModel):
    is_china: bool
    confidence: float
    matched_parties: list[dict] | None = None
    reasons: list[str] | None = None
    model_config = ConfigDict(from_attributes=True)


class RiskScoreOut(BaseModel):
    score: float
    tier: str
    factors: list[dict] | None = None
    answer_deadline: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class DocketListItem(BaseModel):
    id: int
    docket_number: str | None
    case_name: str
    nature_of_suit: str | None
    date_filed: datetime | None
    court: CourtOut | None = None
    china_signal: ChinaSignalOut | None = None
    risk_score: RiskScoreOut | None = None
    defendant_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class DocketDetail(DocketListItem):
    cause: str | None = None
    assigned_to_str: str | None = None
    absolute_url: str | None = None
    parties: list[PartyOut] = []


class DocketListResponse(BaseModel):
    total: int
    items: list[DocketListItem]


class WatchlistIn(BaseModel):
    label: str = Field(min_length=1, max_length=255)
    keyword: str = Field(min_length=1, max_length=255)
    kind: str = "company"


class WatchlistOut(BaseModel):
    id: int
    label: str
    keyword: str
    kind: str
    active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AlertOut(BaseModel):
    id: int
    watchlist_id: int
    docket_id: int
    tier: str
    status: str
    matched_snippet: str | None
    dispatched_at: datetime | None
    created_at: datetime
    docket: DocketListItem | None = None
    model_config = ConfigDict(from_attributes=True)


class LawFirmIn(BaseModel):
    name: str
    region: str
    specialties: list[str] | None = None
    contact_email: EmailStr | None = None
    website: str | None = None
    description: str | None = None


class LawFirmOut(BaseModel):
    id: int
    name: str
    region: str
    specialties: list[str] | None = None
    contact_email: str | None = None
    website: str | None = None
    description: str | None = None
    model_config = ConfigDict(from_attributes=True)


class CaseLeadOut(BaseModel):
    id: int
    docket_id: int
    law_firm_id: int | None
    status: str
    notes: str | None
    model_config = ConfigDict(from_attributes=True)


class ServiceDefectItem(BaseModel):
    key: str
    title: str
    description: str
    applies: bool
    severity: str  # info / warn / critical


class ServiceDefectChecklistOut(BaseModel):
    docket_id: int
    generated_by: str
    items: list[ServiceDefectItem]
    markdown: str
