"""Create a timestamped, integrity-checked backup of the legacy SQLite DB."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.management.sqlite_data import resolve_sqlite_path


class Command(BaseCommand):
    help = "Back up db.sqlite3 to backups/ without modifying the original file."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            default=None,
            help="SQLite file to back up (default: <project>/db.sqlite3).",
        )
        parser.add_argument(
            "--output-dir",
            default=None,
            help="Destination directory (default: <project>/backups).",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Overwrite the destination if the generated name already exists.",
        )

    def handle(self, *args, **options):
        source_path = resolve_sqlite_path(options["source"])
        if not source_path.exists():
            raise CommandError(f"SQLite database not found: {source_path}")

        output_dir = (
            Path(options["output_dir"]).expanduser().resolve()
            if options["output_dir"]
            else Path(settings.BASE_DIR) / "backups"
        )
        output_dir.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        destination = output_dir / f"db-{stamp}.sqlite3"
        suffix = 1
        while destination.exists() and not options["force"]:
            destination = output_dir / f"db-{stamp}-{suffix}.sqlite3"
            suffix += 1

        source = sqlite3.connect(f"{source_path.as_uri()}?mode=ro", uri=True)
        target = sqlite3.connect(destination)
        try:
            source.backup(target)
            target.commit()
            integrity = target.execute("PRAGMA integrity_check").fetchone()[0]
            table_count = target.execute(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone()[0]
            course_count = target.execute(
                "SELECT COUNT(*) FROM courses_course"
            ).fetchone()[0]
            user_count = target.execute("SELECT COUNT(*) FROM auth_user").fetchone()[0]
        except Exception as exc:  # pragma: no cover - safety net around sqlite
            raise CommandError(f"Backup failed: {exc}") from exc
        finally:
            source.close()
            target.close()

        if integrity != "ok":
            raise CommandError(
                f"Backup integrity check failed ({integrity}): {destination}"
            )

        self.stdout.write(self.style.SUCCESS(f"Backup created: {destination}"))
        self.stdout.write(
            f"Integrity: {integrity} | Tables: {table_count} | "
            f"Courses: {course_count} | Users: {user_count}"
        )
