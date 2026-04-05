from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class HistoryItem:
    id: str
    created_at: str
    text: str
    category: str
    voice: str
    language: str
    output_path: str


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_history(history_path: Path) -> list[HistoryItem]:
    if not history_path.exists():
        return []

    raw = json.loads(history_path.read_text(encoding="utf-8"))
    items: list[HistoryItem] = []
    for row in raw if isinstance(raw, list) else []:
        if isinstance(row, dict):
            try:
                items.append(HistoryItem(**row))
            except TypeError:
                continue
    return items


def append_history(history_path: Path, item: HistoryItem, max_items: int = 200) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    items = read_history(history_path)
    items.insert(0, item)
    items = items[:max_items]
    history_path.write_text(
        json.dumps([asdict(x) for x in items], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def history_to_json(items: list[HistoryItem]) -> list[dict[str, Any]]:
    return [asdict(x) for x in items]
