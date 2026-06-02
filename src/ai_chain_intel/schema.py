from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


TRACK_LABELS = {
    "compute": "算力",
    "model": "模型",
    "agent": "Agent",
    "rag": "RAG",
    "ai_application": "AI 应用",
    "ai_infra": "AI infra",
    "enterprise_ai": "企业 AI",
    "healthcare": "医疗 AI",
    "safety": "安全/评测",
}

SCORE_DIMENSIONS = [
    ("track_heat", "赛道热度"),
    ("funding_stage", "融资阶段"),
    ("product_maturity", "产品成熟度"),
    ("customer_fit", "客户场景"),
    ("team_background", "团队背景"),
    ("moat", "竞争壁垒"),
]


@dataclass
class Company:
    name: str
    website: str = ""
    description: str = ""
    stage: str = "Unknown"
    founded_year: int | None = None
    founders: str = ""
    business_model: str = ""
    tags: list[str] = field(default_factory=list)
    source_url: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Company":
        return cls(
            name=data["name"],
            website=data.get("website", ""),
            description=data.get("description", ""),
            stage=data.get("stage", "Unknown"),
            founded_year=data.get("founded_year"),
            founders=data.get("founders", ""),
            business_model=data.get("business_model", ""),
            tags=list(data.get("tags", [])),
            source_url=data.get("source_url", ""),
        )


@dataclass
class Event:
    company_name: str
    event_type: str
    title: str
    summary: str = ""
    published_at: str = ""
    source: str = ""
    url: str = ""
    raw_text: str = ""
    tags: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Event":
        return cls(
            company_name=data.get("company_name", "Unknown"),
            event_type=data.get("event_type", "news"),
            title=data["title"],
            summary=data.get("summary", ""),
            published_at=data.get("published_at", ""),
            source=data.get("source", ""),
            url=data.get("url", ""),
            raw_text=data.get("raw_text", ""),
            tags=list(data.get("tags", [])),
        )


@dataclass
class Score:
    company_name: str
    track_heat: int
    funding_stage: int
    product_maturity: int
    customer_fit: int
    team_background: int
    moat: int
    total_score: float
    rationale: str
    risk_notes: str = ""

    def dimension_values(self) -> dict[str, int]:
        return {
            "track_heat": self.track_heat,
            "funding_stage": self.funding_stage,
            "product_maturity": self.product_maturity,
            "customer_fit": self.customer_fit,
            "team_background": self.team_background,
            "moat": self.moat,
        }

