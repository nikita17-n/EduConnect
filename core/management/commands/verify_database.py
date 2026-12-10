"""Verify PostgreSQL data, relationships and account integrity."""

from __future__ import annotations

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Count

from core.management.sqlite_data import (
    SYNC_MODELS,
    connect_readonly,
    count_table,
    list_tables,
    read_table,
    resolve_sqlite_path,
)


class Command(BaseCommand):
    help = (
        "Check courses, users, admin accounts, foreign-key relationships and "
        "optional row-by-row parity with the legacy SQLite database."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--compare-sqlite",
            action="store_true",
            help="Compare source and target row counts and user password hashes.",
        )
        parser.add_argument(
            "--source",
            default=None,
            help="SQLite file used with --compare-sqlite (default: db.sqlite3).",
        )

    def handle(self, *args, **options):
        issues: list[str] = []
        compare = options["compare_sqlite"]
        source = None
        source_tables: set[str] = set()

        if compare:
            source_path = resolve_sqlite_path(options["source"])
            if not source_path.exists():
                raise CommandError(f"SQLite database not found: {source_path}")
            source = connect_readonly(source_path)
            source_tables = set(list_tables(source))
            self.stdout.write(f"Comparisons against: {source_path}")

        try:
            self.stdout.write(f"Target database: {connection.vendor}")
            self.stdout.write("")
            self.stdout.write("Record counts")
            self.stdout.write("-------------")

            for spec in SYNC_MODELS:
                model = apps.get_model(spec.app_label, spec.model_name)
                label = f"{spec.app_label}.{spec.model_name}"
                target_count = model._base_manager.count()
                if compare and model._meta.db_table in source_tables:
                    source_count = count_table(source, model._meta.db_table)
                    status = "OK" if source_count == target_count else "MISMATCH"
                    if source_count != target_count:
                        issues.append(
                            f"{label}: SQLite={source_count}, PostgreSQL={target_count}"
                        )
                    self.stdout.write(
                        f"  {label}: source={source_count} target={target_count} [{status}]"
                    )
                else:
                    self.stdout.write(f"  {label}: {target_count}")

            if compare:
                self._compare_user_accounts(source, source_tables, issues)

            self._check_auth(issues)
            self._check_relationships(issues)
            self._check_uniqueness(issues)
            self._check_courses(issues)
        finally:
            if source is not None:
                source.close()

        self.stdout.write("")
        if issues:
            self.stdout.write(self.style.ERROR("Verification found problems:"))
            for issue in issues:
                self.stdout.write(self.style.ERROR(f"  - {issue}"))
            raise CommandError("Database verification failed.")

        self.stdout.write(self.style.SUCCESS("Verification passed."))

    # ------------------------------------------------------------------ users
    def _compare_user_accounts(self, source, source_tables, issues):
        if "auth_user" not in source_tables:
            return
        user_model = get_user_model()
        _, source_users = read_table(source, "auth_user")
        hash_matches = 0
        flag_matches = 0
        for row in source_users:
            target = user_model._base_manager.filter(
                username=row["username"]
            ).first()
            if target is None:
                issues.append(f"User {row['username']!r} is missing from PostgreSQL")
                continue
            if target.password == row["password"]:
                hash_matches += 1
            else:
                issues.append(
                    f"Password hash differs for {row['username']!r}"
                )
            if (
                target.is_staff == bool(row["is_staff"])
                and target.is_superuser == bool(row["is_superuser"])
                and target.is_active == bool(row["is_active"])
            ):
                flag_matches += 1
            else:
                issues.append(
                    f"Admin/staff flags differ for {row['username']!r}"
                )

        self.stdout.write("")
        self.stdout.write(
            f"User password hashes: {hash_matches}/{len(source_users)} matched"
        )
        self.stdout.write(
            f"User account flags: {flag_matches}/{len(source_users)} matched"
        )

    def _check_auth(self, issues):
        user_model = get_user_model()
        total = user_model._base_manager.count()
        staff = user_model._base_manager.filter(is_staff=True, is_active=True).count()
        superusers = user_model._base_manager.filter(
            is_superuser=True, is_active=True
        ).count()
        unusable = user_model._base_manager.filter(
            is_active=True
        ).exclude(password__startswith="!").count()

        self.stdout.write("")
        self.stdout.write(
            f"Auth: users={total} active_staff={staff} "
            f"active_superusers={superusers} usable_passwords={unusable}"
        )
        if total == 0:
            issues.append("No users exist in PostgreSQL")
        if staff == 0:
            issues.append("No active staff account can access Django admin")
        if superusers == 0:
            issues.append("No active superuser account exists")

    # ------------------------------------------------------------ relationships
    def _check_relationships(self, issues):
        relation_specs = (
            ("courses", "Course", "category"),
            ("courses", "Course", "instructor"),
            ("courses", "CourseModule", "course"),
            ("courses", "LearningOutcome", "course"),
            ("core", "Testimonial", "course"),
            ("admissions", "AdmissionEnquiry", "course"),
            ("accounts", "StudentProfile", "user"),
            ("accounts", "StudentProfile", "interested_course"),
        )
        self.stdout.write("")
        self.stdout.write("Relationship checks")
        self.stdout.write("-------------------")
        for app_label, model_name, field_name in relation_specs:
            model = apps.get_model(app_label, model_name)
            field = model._meta.get_field(field_name)
            related_model = field.related_model
            label = f"{app_label}.{model_name}.{field_name}"
            if field.null:
                orphan_count = (
                    model._base_manager.filter(
                        **{f"{field_name}__isnull": False}
                    )
                    .exclude(**{f"{field_name}__in": related_model._base_manager.all()})
                    .count()
                )
            else:
                orphan_count = model._base_manager.filter(
                    **{f"{field_name}__isnull": True}
                ).count()
            self.stdout.write(f"  {label}: orphans={orphan_count}")
            if orphan_count:
                issues.append(f"{label} has {orphan_count} orphaned row(s)")

    def _check_uniqueness(self, issues):
        checks = (
            ("courses", "CourseCategory", ("name",)),
            ("courses", "CourseCategory", ("slug",)),
            ("courses", "Course", ("code",)),
            ("courses", "Course", ("slug",)),
            ("faculty", "Faculty", ("slug",)),
            ("admissions", "AdmissionEnquiry", ("reference",)),
        )
        self.stdout.write("")
        self.stdout.write("Uniqueness checks")
        self.stdout.write("-----------------")
        for app_label, model_name, fields in checks:
            model = apps.get_model(app_label, model_name)
            duplicates = (
                model._base_manager.values(*fields)
                .annotate(rows=Count("id"))
                .filter(rows__gt=1)
            )
            count = len(list(duplicates))
            label = f"{app_label}.{model_name}({', '.join(fields)})"
            self.stdout.write(f"  {label}: duplicate_groups={count}")
            if count:
                issues.append(f"{label} has {count} duplicate group(s)")

    def _check_courses(self, issues):
        course_model = apps.get_model("courses", "Course")
        category_model = apps.get_model("courses", "CourseCategory")
        total = course_model._base_manager.count()
        active = course_model._base_manager.filter(is_active=True).count()
        categories = category_model._base_manager.count()
        settings_model = apps.get_model("core", "SiteSettings")

        self.stdout.write("")
        self.stdout.write("Catalogue checks")
        self.stdout.write("----------------")
        self.stdout.write(
            f"  courses={total} active_courses={active} categories={categories}"
        )
        for category in category_model._base_manager.order_by("order", "name"):
            self.stdout.write(
                f"  {category.name}: {category.courses.filter(is_active=True).count()} "
                "active course(s)"
            )
        if total == 0:
            issues.append("No courses exist in PostgreSQL")
        if categories == 0:
            issues.append("No course categories exist in PostgreSQL")
        if not settings_model._base_manager.filter(pk=1).exists():
            issues.append("SiteSettings singleton (pk=1) is missing")
