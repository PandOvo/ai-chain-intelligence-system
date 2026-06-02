from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path
from typing import Any

from .db import list_companies, list_events, list_scores
from .schema import SCORE_DIMENSIONS, TRACK_LABELS


def write_outputs(conn, report_path: Path, ranking_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    ranking_path.parent.mkdir(parents=True, exist_ok=True)

    companies = list_companies(conn)
    events = list_events(conn)
    scores = list_scores(conn)

    _write_ranking_csv(scores, ranking_path)
    report_path.write_text(
        _render_report(companies, events, scores, ranking_path),
        encoding="utf-8",
    )


def _write_ranking_csv(scores: list[dict[str, Any]], path: Path) -> None:
    fields = [
        "company_name",
        "total_score",
        "track_heat",
        "funding_stage",
        "product_maturity",
        "customer_fit",
        "team_background",
        "moat",
        "rationale",
        "risk_notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in scores:
            writer.writerow({field: row.get(field, "") for field in fields})


def _render_report(
    companies: list[dict[str, Any]],
    events: list[dict[str, Any]],
    scores: list[dict[str, Any]],
    ranking_path: Path,
) -> str:
    top = scores[:5]
    tag_counter = Counter()
    for company in companies:
        tag_counter.update(tag for tag in company.get("tags", []) if tag in TRACK_LABELS)
    for event in events:
        tag_counter.update(tag for tag in event.get("tags", []) if tag in TRACK_LABELS)

    sections = [
        "# AI 产业链项目雷达报告",
        "",
        "## 摘要",
        "",
        f"- 项目数：{len(companies)}",
        f"- 事件数：{len(events)}",
        f"- 榜单文件：`{ranking_path.as_posix()}`",
        "",
        "## 赛道分布",
        "",
        "| 赛道 | 数量 |",
        "| --- | ---: |",
    ]
    for tag, count in tag_counter.most_common():
        sections.append(f"| {TRACK_LABELS.get(tag, tag)} | {count} |")

    sections.extend(
        [
            "",
            "## 筛选榜单",
            "",
            "| 排名 | 公司 | 总分 | 主要理由 | 风险提示 |",
            "| ---: | --- | ---: | --- | --- |",
        ]
    )
    for index, row in enumerate(top, start=1):
        sections.append(
            f"| {index} | {row['company_name']} | {row['total_score']} | "
            f"{row.get('rationale', '')} | {row.get('risk_notes', '')} |"
        )

    sections.extend(
        [
            "",
            "## 六维评分口径",
            "",
            "| 字段 | 维度 |",
            "| --- | --- |",
        ]
    )
    for field, label in SCORE_DIMENSIONS:
        sections.append(f"| {field} | {label} |")

    sections.extend(
        [
            "",
            "## 风险提示",
            "",
            "- demo seed 数据只用于验证流程，不能直接作为投资或项目判断依据。",
            "- 真实使用时需复核融资金额、客户真实性、创始人履历、商业合同和技术壁垒。",
            "- LLM 抽取结果应保留来源链接和人工审核状态，避免把生成内容当作事实。",
        ]
    )
    return "\n".join(sections) + "\n"
