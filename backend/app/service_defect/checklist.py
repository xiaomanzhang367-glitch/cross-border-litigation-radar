"""Generate a Hague-Convention service-defect checklist for a docket.

Every check is a potential defense point that a Chinese defendant (or their
counsel) can raise:
  - during the US action to quash/dismiss for lack of service, or
  - later in China when the plaintiff tries to enforce the US judgment
    under the 2024 CPL reciprocity rules (Art. 300).

Key legal anchors:
  - Hague Service Convention Art. 10 — China's objection is explicit and total.
    Direct mail, private process server, "any interested person" service on a
    China-domiciled party are barred; attempts void service.
  - Central Authority route — must be routed through China's Ministry of Justice
    (International Legal Cooperation Center).
  - Translation — Chinese translation required; the seal/attestation matters.
  - Smart Study Co. (2d Cir. 2025-12-18) — Hague is closed/exclusive; e-mail
    to a China-domiciled defendant is invalid.
  - Rockefeller v. SinoType (Cal. 2020) — parties can waive Hague by
    pre-dispute contract, but only for pre-existing consensual service.
  - Rule 12(a): 21-day answer window from valid service.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.models import Docket


def _has_china_defendant(docket: Docket) -> bool:
    cs = docket.china_signal
    return bool(cs and cs.is_china)


def _fmt_date(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%d") if dt else "—"


def build_checklist(docket: Docket) -> dict[str, Any]:
    china = _has_china_defendant(docket)
    now = datetime.utcnow()
    date_filed = docket.date_filed
    days_since_filing = (now - date_filed).days if date_filed else None
    likely_answer_deadline = (date_filed + timedelta(days=21)) if date_filed else None

    items: list[dict[str, Any]] = [
        {
            "key": "hague_central_authority",
            "title": "确认送达是否经中国司法部（中央机关）转递",
            "description": (
                "《海牙送达公约》第 5 条要求经受送达国中央机关转递。中国指定的中央机关为"
                "司法部国际司国际合作局（ILCC）。若原告直接通过邮寄/私人送达/电子邮件送达，"
                "对中国被告一律构成送达瑕疵。核查 PACER 上的 return of service / affidavit "
                "是否有中国司法部回执或送达证明书 (certificate of service under Art. 6)."
            ),
            "applies": china,
            "severity": "critical",
        },
        {
            "key": "hague_article_10_objection",
            "title": "检查是否走了《海牙公约》第 10 条被中国明确保留的方式",
            "description": (
                "中国明确对第 10 条（邮寄送达、代理送达、任何利害关系人直接送达）声明保留。"
                "若原告以 Article 10(a) 邮寄、10(b)/(c) 委托私人送达，第二巡回法院 Smart Study "
                "Co. (2025-12-18) 已重申 Hague 是封闭且排他的框架，此类送达对中国被告一律无效。"
                "可作为在美 motion to quash/dismiss 或后续在中国申请不予承认执行的核心抗辩理由。"
            ),
            "applies": china,
            "severity": "critical",
        },
        {
            "key": "email_service",
            "title": "识别原告是否申请 Rule 4(f)(3) 电子邮件替代送达",
            "description": (
                "许多 Schedule A 案原告向法院申请 email 替代送达；对 China-domiciled 被告，"
                "Smart Study Co. 判决明确此类替代送达违反海牙公约，属送达瑕疵。核查 docket "
                "上有无 'motion for alternative service' / 'order authorizing service by e-mail'."
            ),
            "applies": china,
            "severity": "critical",
        },
        {
            "key": "chinese_translation",
            "title": "确认送达文书是否附合规中文翻译",
            "description": (
                "《海牙公约》Art. 5(3) 要求向 ILCC 转递的文书附中文翻译。翻译若缺失、错误或"
                "未加盖翻译机构章，中国司法部可拒绝转递，导致送达不成立。核查是否有官方翻译公司"
                "盖章的翻译件；简单机翻不满足要求。"
            ),
            "applies": china,
            "severity": "warn",
        },
        {
            "key": "consensual_waiver",
            "title": "是否存在合同项下预先约定的送达豁免（Rockefeller v. SinoType 例外）",
            "description": (
                "Cal. Supreme (2020) 在 Rockefeller v. Changzhou SinoType 认可当事人可在纠纷前"
                "签署合同约定送达方式（如邮寄或指定代理），此时无需遵守 Hague 送达程序。若"
                "本案存在原被告间的仲裁/合同并含此类条款，则送达抗辩空间被压缩。反之亦然。"
            ),
            "applies": china,
            "severity": "info",
        },
        {
            "key": "answer_deadline_status",
            "title": f"跟踪答辩期状态（Rule 12(a) 21 天基线；本案立案 {_fmt_date(date_filed)}）",
            "description": (
                "在有效送达情形下，Rule 12(a) 给被告 21 天应答期。缺席判决前若能证明送达瑕疵，"
                f"可通过 motion to set aside 挽救。本案立案至今 {days_since_filing if days_since_filing is not None else '?'} 天；"
                f"若已收到有效送达，答辩截止约 {_fmt_date(likely_answer_deadline)}。"
            ),
            "applies": True,
            "severity": "warn",
        },
        {
            "key": "assets_in_us",
            "title": "评估中国被告在美是否有可执行财产",
            "description": (
                "若被告在美无实质财产，考虑接受缺席判决 vs 主动应诉的成本收益。若原告拿到判决后"
                "预计来中国申请承认执行（2024 CPL 互惠原则），应保留完整送达瑕疵证据链，作为"
                "国内《民诉法》第 300 条 '违反正当程序' 抗辩要点。"
            ),
            "applies": china,
            "severity": "info",
        },
        {
            "key": "china_enforcement_defense_package",
            "title": "构建国内承认执行阶段的抗辩证据包（关键！）",
            "description": (
                "在美国 docket 早期就应留档：complaint 与 summons 原件、送达方式、中央机关回执"
                "缺失/异常、翻译瑕疵、法院对送达合规性的裁定。这些是日后在中国法院抗辩承认执行"
                "美国判决的黄金证据。等到国内被起诉承认执行时再补取证极为被动。"
            ),
            "applies": china,
            "severity": "critical",
        },
    ]

    return {
        "docket_id": docket.id,
        "generated_by": "rule",
        "items": items,
        "markdown": render_markdown(docket, items),
    }


def render_markdown(docket: Docket, items: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append(f"# 送达瑕疵抗辩清单：{docket.case_name}")
    lines.append("")
    lines.append(f"- **Docket #**: {docket.docket_number or '—'}")
    lines.append(f"- **Court**: {docket.court.full_name if docket.court else '—'}")
    lines.append(f"- **立案日期**: {_fmt_date(docket.date_filed)}")
    if docket.china_signal:
        lines.append(
            f"- **中国被告识别置信度**: {docket.china_signal.confidence:.2f}"
            f" ({'YES' if docket.china_signal.is_china else 'NO'})"
        )
    lines.append("")
    lines.append("---")
    lines.append("")
    severity_icon = {"critical": "🔴", "warn": "🟠", "info": "🔵"}
    for i, item in enumerate(items, 1):
        if not item["applies"]:
            continue
        icon = severity_icon.get(item["severity"], "•")
        lines.append(f"## {i}. {icon} {item['title']}")
        lines.append("")
        lines.append(item["description"])
        lines.append("")
    lines.append("---")
    lines.append("*生成器: rule-based v1；LLM 深度分析待接入 (H02)*")
    return "\n".join(lines)
