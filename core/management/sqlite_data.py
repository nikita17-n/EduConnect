"""Shared helpers for backing up, exporting and importing the legacy SQLite DB."""

from __future__ import annotations

import base64
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime, parse_time


@dataclass(frozen=True)
class ModelSpec:
    """A model that should be copied from SQLite into the active database."""

    app_label: str
    model_name: str
    # Each tuple is a candidate natural-key lookup. The first match wins.
    natural_keys: tuple[tuple[str, ...], ...] = ()


# Dependency order matters: referenced rows are imported before their children.
SYNC_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec("courses", "CourseCategory", (("slug",), ("name",))),
    ModelSpec("faculty", "Faculty", (("slug",),)),
    ModelSpec("courses", "Course", (("code",), ("slug",))),
    ModelSpec("courses", "CourseModule", (("course", "title"),)),
    ModelSpec("courses", "LearningOutcome", (("course", "text"),)),
    ModelSpec("core", "SiteSettings"),
    ModelSpec("core", "Testimonial"),
    ModelSpec("core", "ContactMessage"),
    ModelSpec("admissions", "AdmissionEnquiry", (("reference",),)),
    ModelSpec("auth", "Group", (("name",),)),
    ModelSpec("auth", "User", (("username",),)),
    ModelSpec("accounts", "StudentProfile", (("user",),)),
)


def resolve_sqlite_path(path: str | Path | None = None) -> Path:
    """Return the SQLite database path, defaulting to the project's db.sqlite3."""

    if path:
        return Path(path).expanduser().resolve()
    return (Path(settings.BASE_DIR) / "db.sqlite3").resolve()


def connect_readonly(path: str | Path) -> sqlite3.Connection:
    sqlite_path = Path(path).expanduser().resolve()
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {sqlite_path}")
    return sqlite3.connect(f"{sqlite_path.as_uri()}?mode=ro", uri=True)


def list_tables(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [row[0] for row in rows]


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def read_table(
    connection: sqlite3.Connection, table: str
) -> tuple[list[str], list[dict]]:
    cursor = connection.execute(f"SELECT * FROM {quote_identifier(table)}")
    columns = [item[0] for item in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return columns, rows


def count_table(connection: sqlite3.Connection, table: str) -> int:
    row = connection.execute(
        f"SELECT COUNT(*) FROM {quote_identifier(table)}"
    ).fetchone()
    return int(row[0])


def json_safe(value):
    """Convert SQLite values into JSON-serialisable values for the export file."""

    if isinstance(value, bytes):
        return {
            "__type__": "bytes",
            "base64": base64.b64encode(value).decode("ascii"),
        }
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return value


def convert_field_value(field: models.Field, value):
    """Convert a raw SQLite value into the Python type Django expects."""

    if value is None:
        return None

    if isinstance(field, models.DateTimeField):
        parsed = value if isinstance(value, datetime) else parse_datetime(str(value))
        if parsed is None:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, dt_timezone.utc)
        return parsed

    if isinstance(field, models.DateField):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        parsed = parse_date(str(value))
        return parsed if parsed is not None else date.fromisoformat(str(value)[:10])

    if isinstance(field, models.TimeField):
        if isinstance(value, time):
            return value
        parsed = parse_time(str(value))
        return parsed if parsed is not None else time.fromisoformat(str(value))

    if isinstance(field, models.BooleanField):
        return bool(value)

    return value
