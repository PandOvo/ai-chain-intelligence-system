from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_chain_intel.config import get_db_path
from ai_chain_intel.db import connect, init_db, list_companies, list_events, list_scores
from ai_chain_intel.pipeline import run_pipeline
from ai_chain_intel.schema import SCORE_DIMENSIONS, TRACK_LABELS


st.set_page_config(page_title="AI 产业链项目雷达", layout="wide")

SCORE_COLUMN_LABELS = {
    "company_name": "公司",
    "total_score": "总分",
    "track_heat": "赛道热度",
    "funding_stage": "融资阶段",
    "product_maturity": "产品成熟度",
    "customer_fit": "客户场景",
    "team_background": "团队背景",
    "moat": "竞争壁垒",
    "rationale": "主要理由",
    "risk_notes": "风险提示",
}


@st.cache_data(show_spinner=False)
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with connect(get_db_path()) as conn:
        init_db(conn)
        companies = pd.DataFrame(list_companies(conn))
        events = pd.DataFrame(list_events(conn))
        scores = pd.DataFrame(list_scores(conn))
    return companies, events, scores


def refresh_pipeline() -> None:
    run_pipeline(fetch_live=False)
    load_data.clear()


if not get_db_path().exists():
    refresh_pipeline()

companies_df, events_df, scores_df = load_data()

with st.sidebar:
    st.title("AI 项目雷达")
    if st.button("刷新", use_container_width=True):
        refresh_pipeline()
        st.rerun()
    stage_options = ["全部"] + sorted(companies_df["stage"].dropna().unique().tolist()) if not companies_df.empty else ["全部"]
    selected_stage = st.selectbox("融资阶段", stage_options)
    min_score = st.slider("最低总分", 0, 100, 0)

filtered_scores = scores_df.copy()
if selected_stage != "全部" and not companies_df.empty:
    names = companies_df.loc[companies_df["stage"] == selected_stage, "name"]
    filtered_scores = filtered_scores[filtered_scores["company_name"].isin(names)]
if not filtered_scores.empty:
    filtered_scores = filtered_scores[filtered_scores["total_score"] >= min_score]

st.title("AI 产业链情报与项目筛选系统")

metric_cols = st.columns(4)
metric_cols[0].metric("项目数", len(companies_df))
metric_cols[1].metric("事件数", len(events_df))
metric_cols[2].metric("平均分", f"{scores_df['total_score'].mean():.1f}" if not scores_df.empty else "0")
metric_cols[3].metric("候选项目", len(filtered_scores))

tab_overview, tab_ranking, tab_compare, tab_events, tab_report = st.tabs(
    ["总览", "榜单", "雷达图", "事件流", "研报"]
)

with tab_overview:
    left, right = st.columns([1.2, 1])
    with left:
        if not scores_df.empty:
            fig = px.bar(
                scores_df.sort_values("total_score", ascending=True),
                x="total_score",
                y="company_name",
                orientation="h",
                color="total_score",
                color_continuous_scale="Tealrose",
                labels={"company_name": "公司", "total_score": "总分"},
            )
            fig.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)
    with right:
        tag_counts: dict[str, int] = {}
        if not companies_df.empty and "tags" in companies_df:
            for tags in companies_df["tags"].dropna():
                for tag in tags:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1
        if tag_counts:
            tag_df = pd.DataFrame(
                [{"赛道": TRACK_LABELS.get(tag, tag), "数量": count} for tag, count in tag_counts.items()]
            )
            fig = px.pie(tag_df, values="数量", names="赛道", hole=0.45)
            fig.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)

with tab_ranking:
    display_cols = [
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
    ranking_table = (
        filtered_scores[display_cols].rename(columns=SCORE_COLUMN_LABELS)
        if not filtered_scores.empty
        else filtered_scores
    )
    st.dataframe(
        ranking_table,
        use_container_width=True,
        hide_index=True,
        height=460,
    )

with tab_compare:
    if not scores_df.empty:
        selected = st.multiselect(
            "公司",
            scores_df["company_name"].tolist(),
            default=scores_df["company_name"].head(3).tolist(),
        )
        radar_df = scores_df[scores_df["company_name"].isin(selected)]
        fig = go.Figure()
        labels = [label for _, label in SCORE_DIMENSIONS]
        fields = [field for field, _ in SCORE_DIMENSIONS]
        for _, row in radar_df.iterrows():
            values = [row[field] for field in fields]
            fig.add_trace(
                go.Scatterpolar(
                    r=values + values[:1],
                    theta=labels + labels[:1],
                    fill="toself",
                    name=row["company_name"],
                )
            )
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            height=560,
            margin=dict(l=20, r=20, t=30, b=20),
            showlegend=True,
        )
        st.plotly_chart(fig, use_container_width=True)

with tab_events:
    if events_df.empty:
        st.info("暂无事件")
    else:
        columns = ["published_at", "company_name", "event_type", "title", "source", "url"]
        st.dataframe(events_df[columns], use_container_width=True, hide_index=True)

with tab_report:
    report_path = ROOT / "reports" / "ai_project_radar.md"
    if report_path.exists():
        st.markdown(report_path.read_text(encoding="utf-8"))
    else:
        st.info("暂无研报")
