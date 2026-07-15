"""Detect whether a party (or a full docket) has a Chinese principal.

Signals:
  1. Chinese place-name lexicon (province + top-100 cities).
  2. Chinese entity-suffix lexicon (Co Ltd, Enterprise, Trading, Firm).
  3. Pinyin-syllable density in tokens preceding the suffix.
  4. Explicit English-name whitelist (well-known US corps) as negative signal.
  5. Schedule-A "PARTNERSHIPS AND UNINCORPORATED ASSOCIATIONS" case-name pattern.
  6. Explicit country tokens (China / PRC / HK where PRC filed).

Confidence is a 0..1 score derived from a weighted sum, clamped and calibrated
so that a single strong signal (e.g. "SHENZHEN") lands around 0.85 and multiple
weak signals compound.

The LLM verdict path is stubbed (detect_by_llm) — see HUMAN_TODO [H02].
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from pypinyin import Style, lazy_pinyin
from rapidfuzz import fuzz

# ---- Lexicons ----------------------------------------------------------

CHINA_PROVINCES: set[str] = {
    "anhui", "beijing", "chongqing", "fujian", "gansu", "guangdong", "guangxi",
    "guizhou", "hainan", "hebei", "heilongjiang", "henan", "hubei", "hunan",
    "jiangsu", "jiangxi", "jilin", "liaoning", "ningxia", "qinghai", "shaanxi",
    "shandong", "shanghai", "shanxi", "sichuan", "tianjin", "tibet", "xinjiang",
    "yunnan", "zhejiang", "inner mongolia", "hongkong", "hong kong", "macau", "macao",
}

CHINA_CITIES: set[str] = {
    "shenzhen", "guangzhou", "shanghai", "beijing", "hangzhou", "chengdu",
    "wuhan", "chongqing", "nanjing", "tianjin", "xian", "xi'an", "suzhou",
    "qingdao", "changsha", "ningbo", "wuxi", "kunming", "zhengzhou", "dalian",
    "shenyang", "harbin", "jinan", "changchun", "fuzhou", "xiamen", "hefei",
    "shijiazhuang", "taiyuan", "nanchang", "haikou", "sanya", "urumqi", "lanzhou",
    "guiyang", "nanning", "lhasa", "yinchuan", "xining", "hohhot",
    "yiwu", "wenzhou", "dongguan", "foshan", "zhongshan", "zhuhai", "shantou",
    "quanzhou", "putian", "linyi", "weifang", "zibo", "yantai", "tangshan",
    "baoding", "handan", "cangzhou", "langfang", "chengde", "zhangjiakou",
    "luoyang", "kaifeng", "xinxiang", "anyang", "nanyang", "shangqiu",
    "changzhou", "nantong", "yangzhou", "taizhou", "zhenjiang", "huai'an",
    "yancheng", "lianyungang", "xuzhou", "suqian", "shaoxing", "jiaxing",
    "huzhou", "quzhou", "jinhua", "lishui", "zhoushan",
}

CHINA_ENTITY_SUFFIXES: list[str] = [
    "co., ltd", "co ltd", "co.,ltd", "company limited", "company ltd",
    "limited liability company", "limited",
    "e-commerce firm", "e-commerce co", "trading co", "trading firm",
    "technology co", "tech co", "electronics co", "industry co", "industrial co",
    "import & export co", "import export co", "int'l co", "international co",
    "manufacturing co", "development co", "group co", "holdings co", "holding co",
    "enterprise", "corporation", "group ltd", "holdings ltd", "holding ltd",
    "network technology", "biotech", "pharmaceutical", "logistics",
]

# 拼音音节（简化：辅音 + 元音/韵母组合）—— 用于估算 token 里的中文音节密度。
PINYIN_INITIALS = "bpmfdtnlgkhjqxzhchshrzcsy"
PINYIN_FINALS = {
    "a", "o", "e", "i", "u", "v", "ai", "ei", "ao", "ou", "an", "en", "ang",
    "eng", "ong", "er", "ia", "ie", "iao", "iu", "ian", "in", "iang", "ing",
    "iong", "ua", "uo", "uai", "ui", "uan", "un", "uang", "ueng", "ve", "van",
}

# 明显美/欧公司名负样本 (只是负样本；命中不会一票否决，但会显著降分)
NON_CHINA_HINTS: set[str] = {
    "apple", "google", "microsoft", "meta", "amazon", "netflix", "tesla",
    "broadcom", "intel", "qualcomm", "nvidia", "oracle", "ibm", "cisco",
    "sunpower", "nintendo", "louis vuitton", "malletier", "chanel", "gucci",
    "adidas", "nike", "puma", "levi", "levi's", "walmart", "target",
    "boeing", "lockheed", "raytheon", "ford", "chevrolet", "gm ",
    "bank of america", "chase", "wells fargo", "goldman sachs",
    "securities and exchange commission",
    "the partnerships and unincorporated associations",
}

SCHEDULE_A_PATTERN = re.compile(
    r"partnerships\s+and\s+unincorporated\s+associations", re.IGNORECASE
)


@dataclass
class ChinaVerdict:
    is_china: bool
    confidence: float
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"is_china": self.is_china, "confidence": round(self.confidence, 3), "reasons": self.reasons}


def _normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _pinyin_syllable_count(token: str) -> int:
    """Rough count of syllables in a lowercase alphabetic token."""
    t = re.sub(r"[^a-z]", "", token.lower())
    if not t:
        return 0
    i = 0
    count = 0
    while i < len(t):
        matched = False
        for size in (2, 1):  # try 2-char initial (zh/ch/sh) first
            init = t[i : i + size]
            if init in {"zh", "ch", "sh"} or (size == 1 and init in PINYIN_INITIALS):
                for fsize in (4, 3, 2, 1):
                    fin = t[i + size : i + size + fsize]
                    if fin in PINYIN_FINALS:
                        i += size + fsize
                        count += 1
                        matched = True
                        break
                if matched:
                    break
        if not matched:
            if t[i] in "aeiou":
                for fsize in (4, 3, 2, 1):
                    fin = t[i : i + fsize]
                    if fin in PINYIN_FINALS:
                        i += fsize
                        count += 1
                        matched = True
                        break
        if not matched:
            i += 1
    return count


def _pinyin_ratio(name: str) -> float:
    tokens = [t for t in re.split(r"[^a-zA-Z]+", name) if t]
    if not tokens:
        return 0.0
    syllables = sum(_pinyin_syllable_count(t) for t in tokens)
    chars = sum(len(t) for t in tokens)
    return syllables / max(chars, 1)


def detect_china_entity(
    name: str,
    docket_context: str | None = None,
    sec_matcher=None,  # callable: (norm_name) -> dict|None; injected to avoid tight coupling
) -> ChinaVerdict:
    reasons: list[str] = []
    weight = 0.0
    norm = _normalize(name)

    # (G) SEC EDGAR 中概股名单 - 极强信号 (公开财报文件披露的中国相关公司)
    if sec_matcher:
        sec_hit = sec_matcher(norm)
        if sec_hit:
            weight += 0.35
            offshore_note = " (via 开曼 VIE)" if sec_hit.get("via_offshore") else ""
            reasons.append(
                f"SEC EDGAR 中概股名单命中: {sec_hit.get('name')} CIK {sec_hit.get('cik')}{offshore_note}"
            )

    # (A) explicit place-name (very strong)
    place_hit = None
    for place in CHINA_PROVINCES | CHINA_CITIES:
        if re.search(rf"(^|[^a-z]){re.escape(place)}([^a-z]|$)", norm):
            place_hit = place
            break
    if place_hit:
        weight += 0.60
        reasons.append(f"contains China place-name '{place_hit}'")

    # (B) Chinese entity suffix
    suffix_hit = next((s for s in CHINA_ENTITY_SUFFIXES if s in norm), None)
    if suffix_hit:
        weight += 0.18
        reasons.append(f"has Chinese-style entity suffix '{suffix_hit}'")

    # (B') All-caps corporate name (SHENZHEN … CO., LTD.) — mildly amplifies confidence
    if name.isupper() and any(ch.isalpha() for ch in name):
        weight += 0.05
        reasons.append("all-caps corporate name (typical PRC filing convention)")

    # (C) pinyin syllable density
    ratio = _pinyin_ratio(name)
    if ratio >= 0.7:
        weight += 0.25
        reasons.append(f"high pinyin syllable density ({ratio:.2f})")
    elif ratio >= 0.5:
        weight += 0.10
        reasons.append(f"moderate pinyin syllable density ({ratio:.2f})")

    # (D) explicit country tokens
    if re.search(r"\b(china|prc|people'?s republic of china)\b", norm):
        weight += 0.4
        reasons.append("contains 'China'/'PRC'")

    # (E) negative hints from well-known non-China names
    neg_hit = None
    for h in NON_CHINA_HINTS:
        if fuzz.partial_ratio(h, norm) >= 92 and h in norm:
            neg_hit = h
            break
    if neg_hit:
        weight -= 0.35
        reasons.append(f"negative hint '{neg_hit}'")

    # (F) Schedule-A docket context — softly boost
    if docket_context and SCHEDULE_A_PATTERN.search(docket_context):
        weight += 0.10
        reasons.append("filed in Schedule A style case (defendant is likely CN e-commerce)")

    confidence = max(0.0, min(1.0, weight))
    is_china = confidence >= 0.55
    return ChinaVerdict(is_china=is_china, confidence=confidence, reasons=reasons)


def detect_by_llm(name: str, docket_context: str | None = None) -> dict:
    """Placeholder for LLM-backed second-pass judgement.

    Wired to Anthropic API in Sprint 2; see HUMAN_TODO [H02].
    """
    raise NotImplementedError("LLM judge not configured — see HUMAN_TODO [H02]")


# --- Docket-level roll-up ------------------------------------------------

def score_docket(parties: list[dict], case_name: str | None = None, sec_matcher=None) -> dict:
    """Roll up party-level verdicts into a docket-level signal.

    parties: [{'name': str, 'party_type': 'defendant'|'plaintiff'|...}]
    sec_matcher: optional callable (norm_name -> dict|None) for SEC EDGAR check
    Returns dict matching ChinaSignal columns.
    """
    hits: list[dict] = []
    max_conf = 0.0
    all_reasons: list[str] = []
    for p in parties:
        role = (p.get("party_type") or "").lower()
        if role and "defendant" not in role:
            continue
        v = detect_china_entity(p["name"], docket_context=case_name, sec_matcher=sec_matcher)
        if v.is_china:
            hits.append({"name": p["name"], "confidence": v.confidence, "reasons": v.reasons})
            all_reasons.extend([f"[{p['name']}] {r}" for r in v.reasons])
            max_conf = max(max_conf, v.confidence)

    return {
        "is_china": bool(hits),
        "confidence": round(max_conf, 3),
        "matched_parties": hits,
        "reasons": all_reasons,
    }
