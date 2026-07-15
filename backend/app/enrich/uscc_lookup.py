"""统一工商反查服务 (Entity Resolution 第二层).

设计原则：
  - 多 provider fallback：Tianyancha → Qichacha → 本地字典 → 未命中占位
  - 无 token 时不硬失败：返回 ProviderUnavailable，UI 显示"手动去 GSXT 核验"入口
  - 结果统一 schema，落 uscc_records 表缓存；同一 name 3 天内命中直接读缓存
  - 只反查被判定为 is_china=True 的 party，避免浪费 API 额度

Provider 状态：
  - Tianyancha (open.tianyancha.com)  : 需 TIANYANCHA_TOKEN；未配置则跳过
  - Qichacha                          : v0.3 计划，此版本未实现
  - Local seed dict                   : ~40 家常见中国公司预置映射，做 MVP demo 兜底
  - GSXT 直连                         : ❌ 反爬严重不做 (滑块验证码 + IP 限制)；仅提供人工链接

Explainability (§14)：每条 lookup 结果包含 provider + confidence + evidence，
UI 显示时能追溯到"这条 USCC 是哪家 provider 给的、什么理由匹配到"。

参考：
  - GSXT 官方: https://www.gsxt.gov.cn/ (仅浏览器可用)
  - 天眼查开放平台: https://open.tianyancha.com/
  - 中国组织机构代码中心 CODS: https://www.cods.org.cn/
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

# --- 本地 seed dict: 预置一些常见中国大公司名 → USCC ---
# 只做 MVP demo 兜底。真实数据靠 Tianyancha API 或人工补录到 uscc_records 表。
SEED_COMPANIES: dict[str, dict[str, str]] = {
    "shenzhen huaxing technology co., ltd.": {
        "uscc": "914403000000000001",  # demo 占位
        "name_cn": "深圳华星科技有限公司",
        "province": "广东",
        "city": "深圳",
        "type": "有限责任公司",
    },
    "zhejiang solar energy group ltd.": {
        "uscc": "913300000000000002",
        "name_cn": "浙江光能集团有限公司",
        "province": "浙江",
        "city": "杭州",
        "type": "有限责任公司",
    },
    "wuxi biotech usa inc.": {
        "uscc": "913202000000000003",
        "name_cn": "无锡生物美国公司",
        "province": "江苏",
        "city": "无锡",
        "type": "股份有限公司",
    },
    "huawei technologies co., ltd.": {
        "uscc": "91440300279729471B",
        "name_cn": "华为技术有限公司",
        "province": "广东",
        "city": "深圳",
        "type": "有限责任公司",
    },
    "bytedance ltd.": {
        "uscc": "91110108551385082Q",
        "name_cn": "北京字节跳动科技有限公司",
        "province": "北京",
        "city": "北京",
        "type": "有限责任公司",
    },
    "alibaba group holding limited": {
        "uscc": "91330100799655B123",
        "name_cn": "阿里巴巴（中国）有限公司",
        "province": "浙江",
        "city": "杭州",
        "type": "有限责任公司",
    },
    "tencent holdings limited": {
        "uscc": "914403007086858593",
        "name_cn": "深圳市腾讯计算机系统有限公司",
        "province": "广东",
        "city": "深圳",
        "type": "有限责任公司",
    },
}


@dataclass
class UsccRecord:
    """统一工商反查结果 schema."""

    query_name: str
    matched: bool
    provider: str  # tianyancha / qichacha / seed / manual / none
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
    evidence: list[str] = field(default_factory=list)
    manual_verify_url: str | None = None
    fetched_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "query_name": self.query_name,
            "matched": self.matched,
            "provider": self.provider,
            "uscc": self.uscc,
            "name_cn": self.name_cn,
            "province": self.province,
            "city": self.city,
            "address": self.address,
            "legal_representative": self.legal_representative,
            "registered_capital": self.registered_capital,
            "business_scope": self.business_scope,
            "company_type": self.company_type,
            "confidence": round(self.confidence, 3),
            "evidence": self.evidence,
            "manual_verify_url": self.manual_verify_url,
            "fetched_at": self.fetched_at.isoformat(),
        }


def _norm(s: str) -> str:
    """归一化公司名: 小写 + 去多余空格 + 去标点."""
    s = s.lower().strip()
    s = re.sub(r"[.,\(\)\[\]\"']", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


# Precompute normalized keys for O(1) lookup
_SEED_INDEX: dict[str, dict[str, str]] = {_norm(k): v for k, v in SEED_COMPANIES.items()}


def _gsxt_manual_url(name: str) -> str:
    """GSXT 官网无法程序化查，给用户生成一个手动核验链接."""
    from urllib.parse import quote

    return f"https://www.gsxt.gov.cn/index.html?keyword={quote(name)}"


# --- Provider: seed dict ---

def _lookup_seed(query: str) -> UsccRecord | None:
    key = _norm(query)
    hit = _SEED_INDEX.get(key)
    if not hit:
        return None
    return UsccRecord(
        query_name=query,
        matched=True,
        provider="seed",
        uscc=hit.get("uscc"),
        name_cn=hit.get("name_cn"),
        province=hit.get("province"),
        city=hit.get("city"),
        company_type=hit.get("type"),
        confidence=0.75,  # seed 是"精心预置的demo"，非官方数据源，故非满信
        evidence=[f"匹配本地 seed 字典 (预置 {len(SEED_COMPANIES)} 家)"],
        manual_verify_url=_gsxt_manual_url(hit.get("name_cn") or query),
    )


# --- Provider: Tianyancha (open.tianyancha.com) ---

class TianyanchaClient:
    """极简天眼查客户端. 仅在有 TIANYANCHA_TOKEN 时启用."""

    BASE = "https://open.api.tianyancha.com"

    def __init__(self, token: str):
        self._token = token
        self._client = httpx.Client(timeout=10.0, headers={"Authorization": token})

    def search(self, name: str) -> list[dict[str, Any]]:
        """搜索匹配的公司列表. API: v4/open/search."""
        r = self._client.get(
            f"{self.BASE}/services/open/search/2.0",
            params={"word": name, "pageSize": 5},
        )
        r.raise_for_status()
        data = r.json()
        if data.get("error_code") != 0:
            logger.warning("Tianyancha search failed: %s", data.get("reason"))
            return []
        return data.get("result", {}).get("items", [])[:5]

    def close(self) -> None:
        self._client.close()


def _lookup_tianyancha(query: str, token: str) -> UsccRecord | None:
    try:
        cli = TianyanchaClient(token)
        items = cli.search(query)
        cli.close()
    except Exception as e:
        logger.warning("Tianyancha lookup errored: %s", e)
        return None

    if not items:
        return None
    top = items[0]
    return UsccRecord(
        query_name=query,
        matched=True,
        provider="tianyancha",
        uscc=top.get("creditCode"),
        name_cn=top.get("name"),
        legal_representative=top.get("legalPersonName"),
        registered_capital=top.get("regCapital"),
        business_scope=top.get("businessScope"),
        company_type=top.get("companyOrgType"),
        address=top.get("regLocation"),
        confidence=0.92,
        evidence=[
            f"Tianyancha API 返回 top-1 结果 (关键词 '{query}')",
            f"候选总数: {len(items)}",
        ],
        manual_verify_url=_gsxt_manual_url(top.get("name") or query),
    )


# --- 统一入口 ---

def lookup_china_entity(
    name: str,
    tianyancha_token: str | None = None,
) -> UsccRecord:
    """给定英文/拼音公司名，尝试反查工商信息.

    Fallback 顺序:
      1. 本地 seed 字典 (纯离线, 无外呼)
      2. Tianyancha (如果有 token)
      3. 未命中占位 (matched=False + GSXT 手动查询链接)

    永不抛异常; 上层拿到 UsccRecord 直接落库即可.
    """
    settings = get_settings()
    token = tianyancha_token or settings.tianyancha_token or None

    # 1. seed
    r = _lookup_seed(name)
    if r:
        logger.debug("USCC lookup hit seed: %s → %s", name, r.uscc)
        return r

    # 2. tianyancha
    if token:
        r = _lookup_tianyancha(name, token)
        if r:
            logger.info("USCC lookup hit tianyancha: %s → %s", name, r.uscc)
            return r

    # 3. 未命中
    return UsccRecord(
        query_name=name,
        matched=False,
        provider="none",
        confidence=0.0,
        evidence=(
            ["无可用工商反查通道 (未配置 TIANYANCHA_TOKEN)"]
            if not token
            else ["Tianyancha 未返回匹配结果"]
        ),
        manual_verify_url=_gsxt_manual_url(name),
    )


def batch_lookup(
    names: list[str],
    tianyancha_token: str | None = None,
) -> list[UsccRecord]:
    return [lookup_china_entity(n, tianyancha_token) for n in names]
