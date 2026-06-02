from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .config import CONFIG_DIR, SEED_DIR
from .extractor import infer_tags
from .schema import Company, Event


def load_seed_companies(seed_dir: Path = SEED_DIR) -> list[Company]:
    path = seed_dir / "companies.json"
    with path.open("r", encoding="utf-8") as file:
        return [Company.from_dict(item) for item in json.load(file)]


def load_seed_events(seed_dir: Path = SEED_DIR) -> list[Event]:
    path = seed_dir / "events.json"
    with path.open("r", encoding="utf-8") as file:
        return [Event.from_dict(item) for item in json.load(file)]


def load_sources(config_dir: Path = CONFIG_DIR) -> list[dict[str, str]]:
    path = config_dir / "sources.json"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def fetch_rss_events(sources: Iterable[dict[str, str]]) -> list[Event]:
    try:
        import feedparser
    except ImportError as exc:
        raise RuntimeError("feedparser is required for live RSS collection") from exc

    events: list[Event] = []
    for source in sources:
        if source.get("type") != "rss":
            continue
        feed = feedparser.parse(source["url"])
        for entry in feed.entries[:20]:
            title = entry.get("title", "").strip()
            summary = entry.get("summary", "").strip()
            if not title:
                continue
            text = f"{title}\n{summary}"
            published = _format_published(entry)
            events.append(
                Event(
                    company_name="Unknown",
                    event_type="news",
                    title=title,
                    summary=summary,
                    published_at=published,
                    source=source["name"],
                    url=entry.get("link", ""),
                    raw_text=text,
                    tags=infer_tags(text),
                )
            )
    return events


def _format_published(entry: dict) -> str:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return ""
    return datetime(*parsed[:6]).date().isoformat()

