"""Pilot CSV import — structure only (Phase 4 analysis deferred)."""

import csv
import io
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import PilotParticipant


PILOT_COLUMNS = [
    "participant_id",
    "formula_version",
    "date",
    "time_since_last_meal",
    "hunger_score",
    "energy_score",
    "mental_clarity_score",
    "cravings_score",
    "taste_score",
    "aftertaste_score",
    "gi_symptoms",
    "fasting_completed",
    "repeat_use_intent",
    "notes",
]


def _parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _int_or_none(value: str | None) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    return int(float(value))


def import_pilot_csv(db: Session, run_id: str, file_content: str | bytes) -> dict[str, Any]:
    if isinstance(file_content, bytes):
        file_content = file_content.decode("utf-8")

    reader = csv.DictReader(io.StringIO(file_content))
    missing = [c for c in PILOT_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    rows_imported = 0
    for row in reader:
        db.add(
            PilotParticipant(
                run_id=run_id,
                participant_id=row["participant_id"].strip(),
                formula_version=row["formula_version"].strip(),
                date=_parse_date(row.get("date")),
                time_since_last_meal=_int_or_none(row.get("time_since_last_meal")),
                hunger_score=_int_or_none(row.get("hunger_score")),
                energy_score=_int_or_none(row.get("energy_score")),
                mental_clarity_score=_int_or_none(row.get("mental_clarity_score")),
                cravings_score=_int_or_none(row.get("cravings_score")),
                taste_score=_int_or_none(row.get("taste_score")),
                aftertaste_score=_int_or_none(row.get("aftertaste_score")),
                gi_symptoms=(row.get("gi_symptoms") or "").strip() or None,
                fasting_completed=(row.get("fasting_completed") or "").strip() or None,
                repeat_use_intent=_int_or_none(row.get("repeat_use_intent")),
                notes=(row.get("notes") or "").strip() or None,
            )
        )
        rows_imported += 1

    db.commit()
    return {
        "run_id": run_id,
        "rows_imported": rows_imported,
        "message": "Pilot data stored. Analysis agent not run in Phase 0–1.",
    }
