from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from .config import get_db_path
from .schema import Company, Event, Score


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            name TEXT PRIMARY KEY,
            website TEXT,
            description TEXT,
            stage TEXT,
            founded_year INTEGER,
            founders TEXT,
            business_model TEXT,
            tags_json TEXT NOT NULL DEFAULT '[]',
            source_url TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            company_name TEXT,
            event_type TEXT,
            title TEXT NOT NULL,
            summary TEXT,
            published_at TEXT,
            source TEXT,
            url TEXT,
            raw_text TEXT,
            tags_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS scores (
            company_name TEXT PRIMARY KEY,
            track_heat INTEGER NOT NULL,
            funding_stage INTEGER NOT NULL,
            product_maturity INTEGER NOT NULL,
            customer_fit INTEGER NOT NULL,
            team_background INTEGER NOT NULL,
            moat INTEGER NOT NULL,
            total_score REAL NOT NULL,
            rationale TEXT,
            risk_notes TEXT,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()


def _json_list(values: Iterable[str]) -> str:
    unique = sorted({value for value in values if value})
    return json.dumps(unique, ensure_ascii=False)


def _event_id(event: Event) -> str:
    raw = "|".join([event.company_name, event.title, event.url or event.published_at])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def upsert_company(conn: sqlite3.Connection, company: Company) -> None:
    conn.execute(
        """
        INSERT INTO companies (
            name, website, description, stage, founded_year, founders,
            business_model, tags_json, source_url
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(name) DO UPDATE SET
            website = excluded.website,
            description = excluded.description,
            stage = excluded.stage,
            founded_year = excluded.founded_year,
            founders = excluded.founders,
            business_model = excluded.business_model,
            tags_json = excluded.tags_json,
            source_url = excluded.source_url,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            company.name,
            company.website,
            company.description,
            company.stage,
            company.founded_year,
            company.founders,
            company.business_model,
            _json_list(company.tags),
            company.source_url,
        ),
    )


def insert_event(conn: sqlite3.Connection, event: Event) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO events (
            id, company_name, event_type, title, summary, published_at,
            source, url, raw_text, tags_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            _event_id(event),
            event.company_name,
            event.event_type,
            event.title,
            event.summary,
            event.published_at,
            event.source,
            event.url,
            event.raw_text,
            _json_list(event.tags),
        ),
    )


def upsert_score(conn: sqlite3.Connection, score: Score) -> None:
    conn.execute(
        """
        INSERT INTO scores (
            company_name, track_heat, funding_stage, product_maturity,
            customer_fit, team_background, moat, total_score, rationale, risk_notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(company_name) DO UPDATE SET
            track_heat = excluded.track_heat,
            funding_stage = excluded.funding_stage,
            product_maturity = excluded.product_maturity,
            customer_fit = excluded.customer_fit,
            moat = excluded.moat,
            team_background = excluded.team_background,
            total_score = excluded.total_score,
            rationale = excluded.rationale,
            risk_notes = excluded.risk_notes,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            score.company_name,
            score.track_heat,
            score.funding_stage,
            score.product_maturity,
            score.customer_fit,
            score.team_background,
            score.moat,
            score.total_score,
            score.rationale,
            score.risk_notes,
        ),
    )


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    if "tags_json" in data:
        data["tags"] = json.loads(data.pop("tags_json") or "[]")
    return data


def list_companies(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM companies ORDER BY name").fetchall()
    return [_row_to_dict(row) for row in rows]


def list_events(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM events ORDER BY published_at DESC, created_at DESC"
    ).fetchall()
    return [_row_to_dict(row) for row in rows]


def list_scores(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM scores ORDER BY total_score DESC").fetchall()
    return [dict(row) for row in rows]

