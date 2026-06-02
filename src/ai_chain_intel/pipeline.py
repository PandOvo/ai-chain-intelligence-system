from __future__ import annotations

from pathlib import Path

from .collectors import fetch_rss_events, load_seed_companies, load_seed_events, load_sources
from .config import REPORTS_DIR, ensure_runtime_dirs, get_db_path
from .db import connect, init_db, insert_event, list_companies, list_events, upsert_company, upsert_score
from .reporting import write_outputs
from .scoring import score_company


def run_pipeline(fetch_live: bool = False, db_path: Path | None = None) -> dict[str, object]:
    ensure_runtime_dirs()
    path = db_path or get_db_path()

    with connect(path) as conn:
        init_db(conn)

        for company in load_seed_companies():
            upsert_company(conn, company)
        for event in load_seed_events():
            insert_event(conn, event)

        live_event_count = 0
        if fetch_live:
            live_events = fetch_rss_events(load_sources())
            live_event_count = len(live_events)
            for event in live_events:
                insert_event(conn, event)

        conn.commit()
        companies = list_companies(conn)
        events = list_events(conn)
        events_by_company = _events_by_company(events)

        for company in companies:
            company_events = events_by_company.get(company["name"], [])
            upsert_score(conn, score_company(company, company_events))

        conn.commit()
        report_path = REPORTS_DIR / "ai_project_radar.md"
        ranking_path = REPORTS_DIR / "project_ranking.csv"
        write_outputs(conn, report_path, ranking_path)

    return {
        "db_path": path,
        "report_path": report_path,
        "ranking_path": ranking_path,
        "company_count": len(companies),
        "event_count": len(events),
        "live_event_count": live_event_count,
    }


def _events_by_company(events: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for event in events:
        grouped.setdefault(event.get("company_name", "Unknown"), []).append(event)
    return grouped

