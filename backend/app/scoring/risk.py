"""Rule-based risk score v1 for a docket.

Inputs:
  - docket: date_filed / nature_of_suit / case_name / court (relationship)
  - parties: list of party rows
  - china_signal: {is_china, confidence, matched_parties}

Output:
  {score: 0-100, tier: LOW|MID|HIGH|CRITICAL, factors: [...], answer_deadline}

Factors (weighted, cumulative but soft-capped at 100):
  A. Nature of suit          up to 25  (IP/AT/Sec highest)
  B. China defendant conf    up to 30  (30 * china_signal.confidence)
  C. Schedule A pattern      15        (default-judgment prone e-commerce sweeps)
  D. High-activity court     10 / 5    (SDNY/NDIL/EDVA/CDCA get full 10)
  E. Defendant count         3-10
  F. Answer window remaining 0-10      (<= 7 days => 10; 8-14 => 6; 15-21 => 3)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

HIGH_ACTIVITY_COURTS = {"nysd", "ilnd", "cacd", "vaed", "txed", "dedge", "nyed"}

IP_PAT = re.compile(r"\b(830|840|patent|trademark|copyright)\b", re.IGNORECASE)
ANTITRUST_PAT = re.compile(r"\b(410|antitrust|sherman|clayton)\b", re.IGNORECASE)
SECURITIES_PAT = re.compile(r"\b(850|securit|10b-?5|78j\(b\)|exchange act)\b", re.IGNORECASE)
CONTRACT_PAT = re.compile(r"\b(190|110|contract|breach)\b", re.IGNORECASE)
SCHEDULE_A_PAT = re.compile(r"partnerships\s+and\s+unincorporated\s+associations", re.IGNORECASE)

TIER_BANDS = [
    (81, "CRITICAL"),
    (56, "HIGH"),
    (31, "MID"),
    (0, "LOW"),
]


@dataclass
class RiskResult:
    score: float
    tier: str
    factors: list[dict]
    answer_deadline: datetime | None

    def to_dict(self) -> dict:
        return {
            "score": round(self.score, 1),
            "tier": self.tier,
            "factors": self.factors,
            "answer_deadline": self.answer_deadline.isoformat() if self.answer_deadline else None,
        }


def _tier_for(score: float) -> str:
    for thresh, name in TIER_BANDS:
        if score >= thresh:
            return name
    return "LOW"


def _nature_score(nature: str | None, cause: str | None) -> tuple[float, str]:
    text = " ".join(filter(None, [nature, cause])) or ""
    if IP_PAT.search(text):
        return 25.0, "IP suit (patent/trademark/copyright)"
    if ANTITRUST_PAT.search(text):
        return 25.0, "Antitrust suit"
    if SECURITIES_PAT.search(text):
        return 25.0, "Securities suit"
    if CONTRACT_PAT.search(text):
        return 15.0, "Contract suit"
    if text.strip():
        return 5.0, f"Other suit ({text.strip()[:60]})"
    return 3.0, "Unknown nature of suit"


def _defendant_count_score(defendant_count: int) -> tuple[float, str]:
    if defendant_count >= 5:
        return 10.0, f"{defendant_count} defendants (sweep)"
    if defendant_count >= 2:
        return 5.0, f"{defendant_count} defendants"
    if defendant_count == 1:
        return 3.0, "1 defendant"
    return 0.0, "no defendants recorded"


def _deadline_score(date_filed: datetime | None, now: datetime | None = None) -> tuple[float, str, datetime | None]:
    if not date_filed:
        return 0.0, "no filing date", None
    deadline = date_filed + timedelta(days=21)  # Rule 12(a) default
    ref = now or datetime.utcnow()
    days_left = (deadline - ref).days
    if days_left <= 7 and days_left >= -3:
        return 10.0, f"answer window closing ({days_left} d left)", deadline
    if days_left <= 14 and days_left > 7:
        return 6.0, f"{days_left} days to answer", deadline
    if days_left <= 21 and days_left > 14:
        return 3.0, f"{days_left} days to answer", deadline
    if days_left < -3:
        return 8.0, "answer deadline passed — default judgment risk", deadline
    return 1.0, f"{days_left} days to answer (early)", deadline


def _court_score(court_cl_id: str | None) -> tuple[float, str]:
    if not court_cl_id:
        return 3.0, "court unknown"
    if court_cl_id.lower() in HIGH_ACTIVITY_COURTS:
        return 10.0, f"filed in high-activity court '{court_cl_id}'"
    return 5.0, f"filed in court '{court_cl_id}'"


def score_docket_risk(
    date_filed: datetime | None,
    nature_of_suit: str | None,
    cause: str | None,
    case_name: str | None,
    court_cl_id: str | None,
    china_confidence: float,
    defendant_count: int,
    now: datetime | None = None,
) -> RiskResult:
    factors: list[dict] = []

    val, label = _nature_score(nature_of_suit, cause)
    factors.append({"factor": "nature", "weight": val, "label": label})

    china_weight = round(30.0 * max(0.0, min(1.0, china_confidence)), 2)
    factors.append({"factor": "china_defendant", "weight": china_weight, "label": f"China defendant confidence {china_confidence:.2f}"})

    schedule_a = 15.0 if case_name and SCHEDULE_A_PAT.search(case_name) else 0.0
    if schedule_a:
        factors.append({"factor": "schedule_a", "weight": schedule_a, "label": "Schedule A e-commerce sweep (default-judgment prone)"})

    court_w, court_label = _court_score(court_cl_id)
    factors.append({"factor": "court", "weight": court_w, "label": court_label})

    def_w, def_label = _defendant_count_score(defendant_count)
    factors.append({"factor": "defendants", "weight": def_w, "label": def_label})

    dl_w, dl_label, deadline = _deadline_score(date_filed, now)
    factors.append({"factor": "deadline", "weight": dl_w, "label": dl_label})

    raw = sum(f["weight"] for f in factors)
    score = min(100.0, max(0.0, raw))
    return RiskResult(score=score, tier=_tier_for(score), factors=factors, answer_deadline=deadline)
