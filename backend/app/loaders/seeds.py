"""Load seed ingredients from CSV."""

import csv
import re
from pathlib import Path
from typing import Any

from app.loaders.brief import LoaderError

REQUIRED_COLUMNS = ("ingredient", "category", "proposed_function", "notes")


def slugify(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def load_seed_ingredients(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise LoaderError(f"Seed ingredients CSV not found: {path}")

    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise LoaderError(f"Seed ingredients CSV has no header row: {path}")
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise LoaderError(
                f"Seed ingredients CSV missing required columns {missing}: {path}"
            )
        for row in reader:
            name = (row.get("ingredient") or "").strip()
            if not name:
                continue
            rows.append(
                {
                    "id": slugify(name),
                    "name": name,
                    "category": (row.get("category") or "").strip(),
                    "proposed_function": (row.get("proposed_function") or "").strip(),
                    "notes": (row.get("notes") or "").strip(),
                }
            )

    if not rows:
        raise LoaderError(f"Seed ingredients CSV contains no data rows: {path}")
    return rows
