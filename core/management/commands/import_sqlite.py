"""Copy all business data from the legacy SQLite database into PostgreSQL.

The command is idempotent: it matches existing rows by natural keys (or primary
key for singleton/audit-style tables) and updates them instead of creating
duplicates. It never deletes rows from either database.
"""

from __future__ import annotations

from collections import OrderedDict

from django.apps import apps
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction

from core.management.sqlite_data import (
    SYNC_MODELS,
    ModelSpec,
    connect_readonly,
    convert_field_value,
    count_table,
    list_tables,
    read_table,
    resolve_sqlite_path,
)


class Command(BaseCommand):
    help = (
        "Import all records from db.sqlite3 into the configured PostgreSQL "
        "database (users, admin accounts, courses, categories and relationships)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            default=None,
            help="SQLite file to import (default: <project>/db.sqlite3).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Run the complete import inside a transaction, then roll it back.",
        )
        parser.add_argument(
            "--include-sessions",
            action="store_true",
            help="Also copy django_session rows (normally unnecessary).",
        )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError(
                "The target database is not PostgreSQL. Set DATABASE_URL (or "
                "DB_ENGINE=django.db.backends.postgresql) before importing."
            )

        dry_run = options["dry_run"]
        source_path = resolve_sqlite_path(options["source"])
        if not source_path.exists():
            raise CommandError(f"SQLite database not found: {source_path}")

        source = connect_readonly(source_path)
        tables = set(list_tables(source))
        self.stdout.write(f"Source: {source_path}")
        self.stdout.write(
            f"Target: PostgreSQL database "
            f"{connection.settings_dict.get('NAME', '')!r}"
        )
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN: changes will be rolled back."))

        stats: "OrderedDict[str, dict[str, int]]" = OrderedDict()
        id_maps: dict[tuple[str, str], dict[int, int]] = {}

        try:
            with transaction.atomic():
                for spec in SYNC_MODELS:
                    self._import_model(
                        source, tables, spec, id_maps, stats, dry_run
                    )
                self._import_m2m(
                    source, tables, id_maps, stats, dry_run
                )
                self._import_admin_log(
                    source, tables, id_maps, stats, dry_run
                )
                if options["include_sessions"]:
                    self._import_sessions(source, tables, stats, dry_run)
                else:
                    stats["sessions"] = {
                        "created": 0,
                        "updated": 0,
                        "source": count_table(source, "django_session")
                        if "django_session" in tables
                        else 0,
                        "skipped": True,
                    }

                sequence_models = [
                    apps.get_model(spec.app_label, spec.model_name)
                    for spec in SYNC_MODELS
                ] + [LogEntry]
                if options["include_sessions"]:
                    sequence_models.append(Session)
                sequence_count = self._reset_sequences(sequence_models)

                if dry_run:
                    transaction.set_rollback(True)
                else:
                    self._verify_user_accounts(source, tables, id_maps)
                    self.stdout.write(f"Database sequences reset: {sequence_count}")
        finally:
            source.close()

        self.stdout.write("")
        self.stdout.write("Import summary")
        self.stdout.write("--------------")
        for label, item in stats.items():
            if item.get("skipped"):
                self.stdout.write(
                    f"{label}: source={item['source']} (skipped by design)"
                )
            else:
                self.stdout.write(
                    f"{label}: source={item['source']} "
                    f"created={item['created']} updated={item['updated']}"
                )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "Dry run complete. No target rows were changed."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Import committed. Run `python manage.py verify_database "
                    "--compare-sqlite` for a full integrity report."
                )
            )

    # ------------------------------------------------------------------ rows
    def _import_model(
        self,
        source,
        tables: set[str],
        spec: ModelSpec,
        id_maps: dict[tuple[str, str], dict[int, int]],
        stats,
        dry_run: bool,
    ):
        model = apps.get_model(spec.app_label, spec.model_name)
        table = model._meta.db_table
        label = f"{spec.app_label}.{spec.model_name}"
        if table not in tables:
            self.stdout.write(
                self.style.WARNING(f"{label}: source table {table!r} not found, skipped.")
            )
            stats[label] = {"source": 0, "created": 0, "updated": 0}
            id_maps[(spec.app_label.lower(), spec.model_name.lower())] = {}
            return

        _, source_rows = read_table(source, table)
        mapping: dict[int, int] = {}

        # Load the target once, then match in memory. This keeps the import
        # fast even over a high-latency Neon connection.
        existing_rows = list(model._base_manager.all())
        by_pk = {obj.pk: obj for obj in existing_rows}

        natural_indexes = []
        for lookup_fields in spec.natural_keys:
            attnames = [
                model._meta.get_field(field_name).attname
                for field_name in lookup_fields
            ]
            index = {}
            for obj in existing_rows:
                key = tuple(getattr(obj, attname) for attname in attnames)
                if None not in key:
                    index.setdefault(key, obj)
            natural_indexes.append((attnames, index))

        unique_indexes = []
        for field in model._meta.concrete_fields:
            if field.primary_key or not field.unique:
                continue
            index = {}
            for obj in existing_rows:
                value = getattr(obj, field.attname)
                if value not in (None, ""):
                    index.setdefault(value, obj)
            unique_indexes.append((field.attname, index))

        max_pk = max(
            [0]
            + list(by_pk)
            + [row.get("id") or 0 for row in source_rows]
        )
        next_pk = max_pk + 1
        created_objects = []
        updated_by_pk = {}
        auto_payload = {}

        def find_existing(data, old_pk):
            for attnames, index in natural_indexes:
                key = tuple(data.get(attname) for attname in attnames)
                if None in key:
                    continue
                obj = index.get(key)
                if obj is not None:
                    return obj
            for attname, index in unique_indexes:
                value = data.get(attname)
                if value in (None, ""):
                    continue
                obj = index.get(value)
                if obj is not None:
                    return obj
            # Only singleton/audit-style tables are matched by PK. For keyed
            # tables a PK clash is a different record and must not overwrite it.
            if not spec.natural_keys and old_pk is not None:
                return by_pk.get(old_pk)
            return None

        def remember(obj):
            by_pk[obj.pk] = obj
            for attnames, index in natural_indexes:
                key = tuple(getattr(obj, attname) for attname in attnames)
                if None not in key:
                    index.setdefault(key, obj)
            for attname, index in unique_indexes:
                value = getattr(obj, attname)
                if value not in (None, ""):
                    index.setdefault(value, obj)

        for row in source_rows:
            old_pk = row.get("id")
            data, auto_values = self._prepare_row(model, row, id_maps)
            obj = find_existing(data, old_pk)

            if obj is None:
                obj = model()
                if old_pk is not None and old_pk not in by_pk:
                    obj.pk = old_pk
                else:
                    obj.pk = next_pk
                    next_pk += 1
                created_objects.append(obj)
            else:
                updated_by_pk[obj.pk] = obj

            for field_name, value in data.items():
                setattr(obj, field_name, value)
            if auto_values:
                auto_payload[obj.pk] = auto_values
            if old_pk is not None:
                mapping[old_pk] = obj.pk
            remember(obj)

        if created_objects:
            model._base_manager.bulk_create(created_objects, batch_size=200)
        if updated_by_pk:
            update_fields = [
                field.name
                for field in model._meta.concrete_fields
                if not field.primary_key
            ]
            model._base_manager.bulk_update(
                list(updated_by_pk.values()), update_fields, batch_size=200
            )
        self._restore_auto_values(model, auto_payload)

        id_maps[(spec.app_label.lower(), spec.model_name.lower())] = mapping
        stats[label] = {
            "source": len(source_rows),
            "created": len(created_objects),
            "updated": len(updated_by_pk),
        }

    def _restore_auto_values(self, model, auto_payload):
        """bulk_create/bulk_update overwrite auto_now fields; restore source values."""

        if not auto_payload:
            return
        auto_fields = sorted(
            {field_name for values in auto_payload.values() for field_name in values}
        )
        if not auto_fields:
            return

        quote = connection.ops.quote_name
        table = quote(model._meta.db_table)
        assignments = ", ".join(
            f"{quote(field_name)} = %s" for field_name in auto_fields
        )
        pk_column = quote(model._meta.pk.column)
        sql = f"UPDATE {table} SET {assignments} WHERE {pk_column} = %s"
        parameters = [
            [values.get(field_name) for field_name in auto_fields] + [pk]
            for pk, values in auto_payload.items()
        ]
        with connection.cursor() as cursor:
            cursor.executemany(sql, parameters)

    def _reset_sequences(self, models):
        """Advance PostgreSQL sequences after inserting rows with explicit PKs."""

        statements = connection.ops.sequence_reset_sql(no_style(), models)
        if not statements:
            return 0
        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
        return len(statements)

    def _prepare_row(self, model, row, id_maps):
        data = {}
        auto_values = {}
        for field in model._meta.concrete_fields:
            if field.primary_key:
                continue
            key = field.attname
            if key not in row:
                key = field.name
            if key not in row:
                continue

            value = row[key]
            if field.is_relation and value is not None:
                related = field.related_model
                related_key = (
                    related._meta.app_label,
                    related._meta.model_name,
                )
                value = id_maps.get(related_key, {}).get(value, value)

            converted = convert_field_value(field, value)
            data[field.attname] = converted
            if getattr(field, "auto_now", False) or getattr(
                field, "auto_now_add", False
            ):
                auto_values[field.attname] = converted
        return data, auto_values

    # ------------------------------------------------------------- relations
    def _import_m2m(self, source, tables, id_maps, stats, dry_run):
        user_model = get_user_model()
        group_map = id_maps.get(("auth", "group"), {})
        user_map = id_maps.get(("auth", "user"), {})

        permissions_by_key = {}
        for permission in Permission.objects.select_related("content_type"):
            content_type = permission.content_type
            permissions_by_key[
                (content_type.app_label, content_type.model, permission.codename)
            ] = permission.pk

        source_content_types = {}
        if "django_content_type" in tables:
            _, rows = read_table(source, "django_content_type")
            source_content_types = {row["id"]: row for row in rows}

        source_permission_map = {}
        if "auth_permission" in tables:
            _, rows = read_table(source, "auth_permission")
            for row in rows:
                content_type = source_content_types.get(row["content_type_id"])
                if not content_type:
                    continue
                key = (
                    content_type["app_label"],
                    content_type["model"],
                    row["codename"],
                )
                target_pk = permissions_by_key.get(key)
                if target_pk is not None:
                    source_permission_map[row["id"]] = target_pk

        created = 0
        updated = 0
        group_through = Group.permissions.through
        if "auth_group_permissions" in tables:
            _, rows = read_table(source, "auth_group_permissions")
            for row in rows:
                group_id = group_map.get(row["group_id"])
                permission_id = source_permission_map.get(row["permission_id"])
                if not group_id or not permission_id:
                    continue
                _, was_created = group_through.objects.get_or_create(
                    group_id=group_id, permission_id=permission_id
                )
                created += int(was_created)
                updated += int(not was_created)

        user_group_through = user_model.groups.through
        if "auth_user_groups" in tables:
            _, rows = read_table(source, "auth_user_groups")
            for row in rows:
                user_id = user_map.get(row["user_id"])
                group_id = group_map.get(row["group_id"])
                if not user_id or not group_id:
                    continue
                _, was_created = user_group_through.objects.get_or_create(
                    user_id=user_id, group_id=group_id
                )
                created += int(was_created)
                updated += int(not was_created)

        user_permission_through = user_model.user_permissions.through
        if "auth_user_user_permissions" in tables:
            _, rows = read_table(source, "auth_user_user_permissions")
            for row in rows:
                user_id = user_map.get(row["user_id"])
                permission_id = source_permission_map.get(row["permission_id"])
                if not user_id or not permission_id:
                    continue
                _, was_created = user_permission_through.objects.get_or_create(
                    user_id=user_id, permission_id=permission_id
                )
                created += int(was_created)
                updated += int(not was_created)

        stats["auth.m2m"] = {"source": created + updated, "created": created, "updated": updated}

    def _import_admin_log(self, source, tables, id_maps, stats, dry_run):
        if "django_admin_log" not in tables:
            stats["admin.LogEntry"] = {"source": 0, "created": 0, "updated": 0}
            return

        _, rows = read_table(source, "django_admin_log")
        source_content_types = {}
        if "django_content_type" in tables:
            _, content_type_rows = read_table(source, "django_content_type")
            source_content_types = {
                row["id"]: (row["app_label"], row["model"])
                for row in content_type_rows
            }
        target_content_types = {
            (content_type.app_label, content_type.model): content_type.pk
            for content_type in ContentType.objects.all()
        }
        user_map = id_maps.get(("auth", "user"), {})
        action_time_field = LogEntry._meta.get_field("action_time")

        created = 0
        updated = 0
        skipped = 0
        for row in rows:
            user_id = user_map.get(row["user_id"])
            content_type_key = source_content_types.get(row["content_type_id"])
            content_type_id = target_content_types.get(content_type_key)
            if not user_id or not content_type_id:
                skipped += 1
                continue
            defaults = {
                "action_time": convert_field_value(
                    action_time_field, row["action_time"]
                ),
                "user_id": user_id,
                "content_type_id": content_type_id,
                "object_id": row["object_id"],
                "object_repr": row["object_repr"],
                "action_flag": row["action_flag"],
                "change_message": row["change_message"],
            }
            _, was_created = LogEntry.objects.update_or_create(
                pk=row["id"], defaults=defaults
            )
            created += int(was_created)
            updated += int(not was_created)

        stats["admin.LogEntry"] = {
            "source": len(rows),
            "created": created,
            "updated": updated,
        }
        if skipped:
            self.stdout.write(
                self.style.WARNING(
                    f"admin.LogEntry: skipped {skipped} row(s) without a matching "
                    "user or content type."
                )
            )

    def _import_sessions(self, source, tables, stats, dry_run):
        if "django_session" not in tables:
            stats["sessions"] = {"source": 0, "created": 0, "updated": 0}
            return
        _, rows = read_table(source, "django_session")
        expire_field = Session._meta.get_field("expire_date")
        created = 0
        updated = 0
        for row in rows:
            _, was_created = Session.objects.update_or_create(
                session_key=row["session_key"],
                defaults={
                    "session_data": row["session_data"],
                    "expire_date": convert_field_value(
                        expire_field, row["expire_date"]
                    ),
                },
            )
            created += int(was_created)
            updated += int(not was_created)
        stats["sessions"] = {
            "source": len(rows),
            "created": created,
            "updated": updated,
        }

    # ----------------------------------------------------------- verification
    def _verify_user_accounts(self, source, tables, id_maps):
        if "auth_user" not in tables:
            return
        user_model = get_user_model()
        _, rows = read_table(source, "auth_user")
        user_map = id_maps.get(("auth", "user"), {})
        hash_matches = 0
        admin_total = 0
        admin_matches = 0

        for row in rows:
            target_id = user_map.get(row["id"])
            target = user_model._base_manager.filter(pk=target_id).first()
            if target is None:
                continue
            if target.password == row["password"]:
                hash_matches += 1
            expected_flags = (
                bool(row["is_staff"]),
                bool(row["is_superuser"]),
                bool(row["is_active"]),
            )
            actual_flags = (
                target.is_staff,
                target.is_superuser,
                target.is_active,
            )
            if (
                expected_flags == actual_flags
                and target.password == row["password"]
                and row["is_staff"]
            ):
                admin_matches += 1
            if row["is_staff"]:
                admin_total += 1

        self.stdout.write("")
        self.stdout.write(
            f"Password hashes preserved: {hash_matches}/{len(rows)}"
        )
        self.stdout.write(
            f"Staff/admin logins preserved: {admin_matches}/{admin_total}"
        )
        if hash_matches != len(rows) or admin_matches != admin_total:
            self.stdout.write(
                self.style.WARNING(
                    "Some account hashes or flags differ. Check the verification "
                    "report before relying on admin login."
                )
            )
