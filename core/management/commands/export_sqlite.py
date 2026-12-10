"""Export every row from the legacy SQLite database to a portable JSON file."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.management.sqlite_data import (
    connect_readonly,
    count_table,
    json_safe,
    list_tables,
    read_table,
    resolve_sqlite_path,
)


class Command(BaseCommand):
    help = (
        "Export all SQLite tables (courses, users, admin accounts, orders, etc.) "
        "to backups/sqlite-export-<timestamp>.json."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            default=None,
            help="SQLite file to export (default: <project>/db.sqlite3).",
        )
        parser.add_argument(
            "--output",
            default=None,
            help="JSON output path (default: backups/sqlite-export-<timestamp>.json).",
        )

    def handle(self, *args, **options):
        source_path = resolve_sqlite_path(options["source"])
        if not source_path.exists():
            raise CommandError(f"SQLite database not found: {source_path}")

        if options["output"]:
            output_path = Path(options["output"]).expanduser().resolve()
        else:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            output_path = (
                Path(settings.BASE_DIR)
                / "backups"
                / f"sqlite-export-{stamp}.json"
            )
        output_path.parent.mkdir(parents=True, exist_ok=True)

        digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
        connection = connect_readonly(source_path)
        try:
            tables = list_tables(connection)
            payload = {
                "format": "educonnect-sqlite-export-v1",
                "exported_at": datetime.now().isoformat(),
                "source": str(source_path),
                "source_sha256": digest,
                "tables": {},
            }
            row_counts = {}
            for table in tables:
                columns, rows = read_table(connection, table)
                payload["tables"][table] = {
                    "columns": columns,
                    "row_count": len(rows),
                    "rows": [
                        {key: json_safe(value) for key, value in row.items()}
                        for row in rows
                    ],
                }
                row_counts[table] = count_table(connection, table)
        finally:
            connection.close()

        with output_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

        self.stdout.write(self.style.SUCCESS(f"Export written: {output_path}"))
        self.stdout.write(f"SHA-256: {digest}")
        for table in tables:
            self.stdout.write(f"  {table}: {row_counts[table]}")
