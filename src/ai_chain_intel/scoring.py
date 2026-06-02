from __future__ import annotations

from collections import Counter
from typing import Any

from .extractor import infer_tags, merge_tags
from .schema import SCORE_DIMENSIONS, Score


STAGE_SCORE = {
    "Unknown": 35,
    "Pre-seed": 35,
    "Seed": 48,
    "Series A": 62,
    "Series B": 72,
    "Series C": 78,
    "Public": 68,
}

TRACK_SCORE = {
    "compute": 82,
    "model": 78,
    "agent": 88,
    "rag": 76,
    "ai_application": 72,
    "ai_infra": 84,
    "enterprise_ai": 80,
    "healthcare": 68,
    "safety": 74,
}

WEIGHTS = {
    "track_heat": 0.22,
    "funding_stage": 0.14,
    "product_maturity": 0.18,
    "customer_fit": 0.16,
    "team_background": 0.14,
    "moat": 0.16,
}


def score_company(company: dict[str, Any], events: list[dict[str, Any]]) -> Score:
    text = _company_text(company, events)
    tags = merge_tags(company.get("tags", []), infer_tags(text), *_event_tags(events))
    stage = company.get("stage") or "Unknown"

    track_heat = _score_track_heat(tags)
    funding_stage = STAGE_SCORE.get(stage, STAGE_SCORE["Unknown"])
    product_maturity = _score_product_maturity(text, events)
    customer_fit = _score_customer_fit(text)
    team_background = _score_team_background(company.get("founders", ""))
    moat = _score_moat(text, tags)

    dimensions = {
        "track_heat": track_heat,
        "funding_stage": funding_stage,
        "product_maturity": product_maturity,
        "customer_fit": customer_fit,
        "team_background": team_background,
        "moat": moat,
    }
    total = sum(dimensions[key] * weight for key, weight in WEIGHTS.items())
    rationale = _rationale(tags, stage, dimensions)
    risk_notes = _risk_notes(company, events, dimensions)

    return Score(
        company_name=company["name"],
        total_score=round(total, 1),
        rationale=rationale,
        risk_notes=risk_notes,
        **dimensions,
    )


def _event_tags(events: list[dict[str, Any]]) -> list[list[str]]:
    return [event.get("tags", []) for event in events]


def _company_text(company: dict[str, Any], events: list[dict[str, Any]]) -> str:
    parts = [
        company.get("description", ""),
        company.get("business_model", ""),
        company.get("founders", ""),
    ]
    for event in events:
        parts.extend([event.get("title", ""), event.get("summary", ""), event.get("raw_text", "")])
    return "\n".join(parts)


def _score_track_heat(tags: list[str]) -> int:
    if not tags:
        return 40
    scores = [TRACK_SCORE.get(tag, 55) for tag in tags]
    return min(95, round(sum(scores) / len(scores) + min(len(tags), 4) * 3))


def _score_product_maturity(text: str, events: list[dict[str, Any]]) -> int:
    lowered = text.lower()
    score = 38
    keyword_bonus = {
        "product": 10,
        "产品": 10,
        "上线": 10,
        "launch": 10,
        "customer": 12,
        "客户": 12,
        "deployment": 10,
        "部署": 10,
        "sla": 8,
        "合规": 8,
    }
    for keyword, bonus in keyword_bonus.items():
        if keyword in lowered:
            score += bonus
    event_types = Counter(event.get("event_type", "") for event in events)
    score += min(event_types.get("product", 0) * 8, 18)
    score += min(event_types.get("customer", 0) * 10, 20)
    return min(score, 95)


def _score_customer_fit(text: str) -> int:
    lowered = text.lower()
    score = 35
    for keyword in ["enterprise", "企业", "金融", "制造", "医疗", "客服", "销售", "合同", "知识库", "客户"]:
        if keyword in lowered:
            score += 8
    return min(score, 92)


def _score_team_background(founders: str) -> int:
    lowered = founders.lower()
    if not lowered:
        return 35
    score = 42
    for keyword in ["founder", "创业", "工程", "架构", "research", "研究", "产品", "销售", "专家", "安全"]:
        if keyword in lowered:
            score += 10
    return min(score, 90)


def _score_moat(text: str, tags: list[str]) -> int:
    lowered = text.lower()
    score = 38
    for keyword in ["平台", "database", "数据库", "gpu", "合规", "安全", "评测", "权限", "审计", "托管", "sla"]:
        if keyword in lowered:
            score += 8
    if "ai_infra" in tags:
        score += 8
    if "compute" in tags:
        score += 6
    return min(score, 94)


def _rationale(tags: list[str], stage: str, dimensions: dict[str, int]) -> str:
    label_by_field = dict(SCORE_DIMENSIONS)
    top_dims = sorted(dimensions.items(), key=lambda item: item[1], reverse=True)[:2]
    top_text = "、".join(label_by_field.get(name, name) for name, _ in top_dims)
    return f"标签={','.join(tags) or 'unknown'}；阶段={stage}；优势维度={top_text}。"


def _risk_notes(company: dict[str, Any], events: list[dict[str, Any]], dimensions: dict[str, int]) -> str:
    risks = []
    if dimensions["funding_stage"] < 50:
        risks.append("融资阶段偏早，需复核现金流和下一轮融资窗口")
    if dimensions["product_maturity"] < 60:
        risks.append("产品成熟度仍需更多客户或上线证据")
    if not events:
        risks.append("近期事件不足，需补充新闻和产品动态")
    if company.get("source_url", "").startswith("https://example.com"):
        risks.append("当前为 demo 数据，正式判断前需替换为真实来源")
    return "；".join(risks) or "暂无明显结构性风险，仍需人工尽调验证"
