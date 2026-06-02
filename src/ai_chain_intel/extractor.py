from __future__ import annotations

import json
import os
import re
from typing import Any


TRACK_KEYWORDS = {
    "compute": ["gpu", "算力", "inference", "推理", "training", "训练", "cluster", "集群"],
    "model": ["foundation model", "大模型", "模型", "fine tuning", "微调", "alignment"],
    "agent": ["agent", "copilot", "workflow", "工作流", "自动化", "tool use"],
    "rag": ["rag", "retrieval", "vector", "向量", "知识库", "检索"],
    "ai_application": ["应用", "assistant", "助手", "医疗", "金融", "制造", "客服", "销售"],
    "ai_infra": ["infra", "平台", "database", "数据库", "observability", "评测", "安全", "部署"],
    "enterprise_ai": ["enterprise", "企业", "sla", "私有化", "权限", "合规", "客户"],
    "healthcare": ["healthcare", "medical", "医疗", "临床", "患者", "随访"],
    "safety": ["safety", "guardrail", "安全", "审计", "red team", "prompt injection", "提示注入"],
}

STAGE_PATTERNS = [
    (r"\bpre[- ]?seed\b|天使", "Pre-seed"),
    (r"\bseed\b|种子", "Seed"),
    (r"series a|a 轮|A轮", "Series A"),
    (r"series b|b 轮|B轮", "Series B"),
    (r"series c|c 轮|C轮", "Series C"),
    (r"ipo|上市", "Public"),
]


def infer_tags(text: str) -> list[str]:
    lowered = text.lower()
    tags = []
    for tag, keywords in TRACK_KEYWORDS.items():
        if any(keyword.lower() in lowered for keyword in keywords):
            tags.append(tag)
    return sorted(set(tags))


def infer_stage(text: str, default: str = "Unknown") -> str:
    for pattern, stage in STAGE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return stage
    return default


def merge_tags(*groups: list[str]) -> list[str]:
    merged = set()
    for group in groups:
        merged.update(value for value in group if value)
    return sorted(merged)


def llm_extract_profile(text: str) -> dict[str, Any]:
    """Extract project fields with OpenAI when OPENAI_API_KEY is configured."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    prompt = f"""
请把下面的 AI 公司或新闻文本抽取成 JSON。
字段：company_name, event_type, summary, stage, founders, business_model, tags, risk_notes。
tags 只能从 compute, model, agent, rag, ai_application, ai_infra, enterprise_ai, healthcare, safety 中选择。

文本：
{text}
"""
    response = client.responses.create(
        model=model,
        input=prompt,
        text={"format": {"type": "json_object"}},
    )
    content = response.output_text
    return json.loads(content)

