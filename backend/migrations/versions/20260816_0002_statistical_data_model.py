"""Create statistical catalogs, values, branches, and infrastructure.

Revision ID: 20260816_0002
Revises: 20260816_0001
Create Date: 2026-08-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0002"
down_revision: str | None = "20260816_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamp_columns() -> tuple[sa.Column[object], sa.Column[object]]:
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
    )


def upgrade() -> None:
    op.create_table(
        "currencies",
        sa.Column("code", sa.String(length=3), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=False),
        sa.Column("name_am", sa.String(length=100), nullable=True),
        sa.Column("symbol", sa.String(length=12), nullable=True),
        sa.Column("decimal_places", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_currencies")),
    )
    op.create_index(op.f("ix_currencies_code"), "currencies", ["code"], unique=True)
    op.create_index(op.f("ix_currencies_is_active"), "currencies", ["is_active"])

    op.create_table(
        "reporting_periods",
        sa.Column(
            "calendar_system",
            sa.Enum("ETHIOPIAN", "GREGORIAN", name="calendarsystem", native_enum=False, length=20),
            nullable=False,
        ),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=40), nullable=False),
        sa.Column("gregorian_start_year", sa.Integer(), nullable=True),
        sa.Column("gregorian_end_year", sa.Integer(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint(
            "year BETWEEN 1900 AND 2500", name=op.f("ck_reporting_periods_valid_year")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reporting_periods")),
        sa.UniqueConstraint("calendar_system", "year", name="uq_reporting_period_calendar_year"),
    )
    op.create_index(
        op.f("ix_reporting_periods_calendar_system"),
        "reporting_periods",
        ["calendar_system"],
    )
    op.create_index(op.f("ix_reporting_periods_year"), "reporting_periods", ["year"])

    op.create_table(
        "units",
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_am", sa.String(length=120), nullable=True),
        sa.Column("symbol", sa.String(length=30), nullable=True),
        sa.Column(
            "category",
            sa.Enum(
                "MONETARY",
                "COUNT",
                "PERCENTAGE",
                "RATIO",
                "AREA",
                "LENGTH",
                "OTHER",
                name="unitcategory",
                native_enum=False,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("multiplier_to_base", sa.Numeric(precision=24, scale=6), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_units")),
    )
    op.create_index(op.f("ix_units_category"), "units", ["category"])
    op.create_index(op.f("ix_units_code"), "units", ["code"], unique=True)
    op.create_index(op.f("ix_units_is_active"), "units", ["is_active"])

    op.create_table(
        "metric_definitions",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name_en", sa.String(length=160), nullable=False),
        sa.Column("name_am", sa.String(length=160), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column(
            "value_type",
            sa.Enum(
                "MONEY",
                "NUMBER",
                "PERCENTAGE",
                "RATIO",
                name="metricvaluetype",
                native_enum=False,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("default_unit_id", sa.Uuid(), nullable=False),
        sa.Column("default_currency_id", sa.Uuid(), nullable=True),
        sa.Column("is_percentage", sa.Boolean(), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False),
        sa.Column("allow_negative", sa.Boolean(), nullable=False),
        sa.Column("minimum_value", sa.Numeric(precision=30, scale=6), nullable=True),
        sa.Column("maximum_value", sa.Numeric(precision=30, scale=6), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["default_currency_id"],
            ["currencies.id"],
            name=op.f("fk_metric_definitions_default_currency_id_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["default_unit_id"],
            ["units.id"],
            name=op.f("fk_metric_definitions_default_unit_id_units"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_metric_definitions")),
    )
    op.create_index(op.f("ix_metric_definitions_category"), "metric_definitions", ["category"])
    op.create_index(op.f("ix_metric_definitions_code"), "metric_definitions", ["code"], unique=True)
    op.create_index(
        op.f("ix_metric_definitions_default_unit_id"),
        "metric_definitions",
        ["default_unit_id"],
    )
    op.create_index(op.f("ix_metric_definitions_is_active"), "metric_definitions", ["is_active"])
    op.create_index(op.f("ix_metric_definitions_name_en"), "metric_definitions", ["name_en"])
    op.create_index(op.f("ix_metric_definitions_value_type"), "metric_definitions", ["value_type"])

    op.create_table(
        "statistic_sources",
        sa.Column(
            "source_type",
            sa.Enum(
                "DOCX",
                "PDF",
                "EXCEL",
                "CSV",
                "ANNUAL_REPORT",
                "MANUAL_ENTRY",
                "OTHER",
                name="sourcetype",
                native_enum=False,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("organization", sa.String(length=200), nullable=True),
        sa.Column("document_name", sa.String(length=300), nullable=True),
        sa.Column("report_year", sa.Integer(), nullable=True),
        sa.Column("page_or_section", sa.String(length=120), nullable=True),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_statistic_sources_created_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_statistic_sources")),
    )
    op.create_index(
        op.f("ix_statistic_sources_created_by_id"), "statistic_sources", ["created_by_id"]
    )
    op.create_index(op.f("ix_statistic_sources_source_type"), "statistic_sources", ["source_type"])
    op.create_index(op.f("ix_statistic_sources_title"), "statistic_sources", ["title"])

    statistic_status = sa.Enum(
        "DRAFT",
        "VALIDATED",
        "NEEDS_REVIEW",
        "VERIFIED",
        "REJECTED",
        name="statisticstatus",
        native_enum=False,
        length=30,
    )
    op.create_table(
        "statistic_values",
        sa.Column("bank_id", sa.Uuid(), nullable=False),
        sa.Column("reporting_period_id", sa.Uuid(), nullable=False),
        sa.Column("metric_id", sa.Uuid(), nullable=False),
        sa.Column("value", sa.Numeric(precision=30, scale=6), nullable=True),
        sa.Column("is_missing", sa.Boolean(), nullable=False),
        sa.Column("original_value_text", sa.String(length=200), nullable=True),
        sa.Column("original_unit_text", sa.String(length=100), nullable=True),
        sa.Column("unit_id", sa.Uuid(), nullable=False),
        sa.Column("currency_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("status", statistic_status, nullable=False),
        sa.Column(
            "quality_confidence",
            sa.Enum(
                "LOW",
                "MEDIUM",
                "HIGH",
                name="qualityconfidence",
                native_enum=False,
                length=20,
            ),
            nullable=True,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=False),
        sa.Column("approved_by_id", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("is_current_approved", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint(
            "(is_missing AND value IS NULL) OR (NOT is_missing AND value IS NOT NULL)",
            name=op.f("ck_statistic_values_missing_value_consistency"),
        ),
        sa.CheckConstraint("version > 0", name=op.f("ck_statistic_values_positive_version")),
        sa.ForeignKeyConstraint(
            ["approved_by_id"],
            ["users.id"],
            name=op.f("fk_statistic_values_approved_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["bank_id"], ["banks.id"], name=op.f("fk_statistic_values_bank_id_banks")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_statistic_values_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_id"],
            ["currencies.id"],
            name=op.f("fk_statistic_values_currency_id_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["metric_id"],
            ["metric_definitions.id"],
            name=op.f("fk_statistic_values_metric_id_metric_definitions"),
        ),
        sa.ForeignKeyConstraint(
            ["reporting_period_id"],
            ["reporting_periods.id"],
            name=op.f("fk_statistic_values_reporting_period_id_reporting_periods"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["statistic_sources.id"],
            name=op.f("fk_statistic_values_source_id_statistic_sources"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["unit_id"], ["units.id"], name=op.f("fk_statistic_values_unit_id_units")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_statistic_values_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_statistic_values")),
        sa.UniqueConstraint(
            "bank_id",
            "reporting_period_id",
            "metric_id",
            "version",
            name="uq_statistic_version",
        ),
    )
    for column in (
        "approved_by_id",
        "bank_id",
        "created_by_id",
        "currency_id",
        "metric_id",
        "reporting_period_id",
        "source_id",
        "status",
        "unit_id",
        "updated_by_id",
    ):
        op.create_index(op.f(f"ix_statistic_values_{column}"), "statistic_values", [column])
    op.create_index(
        "uq_current_verified_statistic",
        "statistic_values",
        ["bank_id", "reporting_period_id", "metric_id"],
        unique=True,
        postgresql_where=sa.text("status = 'VERIFIED' AND is_current_approved"),
        sqlite_where=sa.text("status = 'VERIFIED' AND is_current_approved = 1"),
    )

    op.create_table(
        "bank_branches",
        sa.Column("bank_id", sa.Uuid(), nullable=False),
        sa.Column("reporting_period_id", sa.Uuid(), nullable=False),
        sa.Column("addis_ababa_branches", sa.Integer(), nullable=False),
        sa.Column("regional_branches", sa.Integer(), nullable=False),
        sa.Column("nationwide_total_branches", sa.Integer(), nullable=False),
        sa.Column("branch_growth_percentage", sa.Numeric(precision=10, scale=4), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("status", statistic_status, nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint(
            "addis_ababa_branches >= 0", name=op.f("ck_bank_branches_nonnegative_addis_branches")
        ),
        sa.CheckConstraint(
            "nationwide_total_branches >= 0",
            name=op.f("ck_bank_branches_nonnegative_total_branches"),
        ),
        sa.CheckConstraint(
            "regional_branches >= 0", name=op.f("ck_bank_branches_nonnegative_regional_branches")
        ),
        sa.ForeignKeyConstraint(
            ["bank_id"], ["banks.id"], name=op.f("fk_bank_branches_bank_id_banks")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_bank_branches_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["reporting_period_id"],
            ["reporting_periods.id"],
            name=op.f("fk_bank_branches_reporting_period_id_reporting_periods"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["statistic_sources.id"],
            name=op.f("fk_bank_branches_source_id_statistic_sources"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_bank_branches_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bank_branches")),
        sa.UniqueConstraint("bank_id", "reporting_period_id", name="uq_bank_branch_period"),
    )
    op.create_index(op.f("ix_bank_branches_bank_id"), "bank_branches", ["bank_id"])
    op.create_index(
        op.f("ix_bank_branches_reporting_period_id"), "bank_branches", ["reporting_period_id"]
    )

    op.create_table(
        "bank_infrastructure",
        sa.Column("bank_id", sa.Uuid(), nullable=False),
        sa.Column(
            "headquarters_ownership",
            sa.Enum(
                "OWNED",
                "RENTED",
                "PURCHASED",
                "UNDER_CONSTRUCTION",
                "OTHER",
                name="infrastructureownership",
                native_enum=False,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("building_name", sa.String(length=200), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("cost", sa.Numeric(precision=30, scale=6), nullable=True),
        sa.Column("currency_id", sa.Uuid(), nullable=True),
        sa.Column("number_of_floors", sa.Integer(), nullable=True),
        sa.Column("basement_floors", sa.Integer(), nullable=True),
        sa.Column("height_meters", sa.Numeric(precision=12, scale=3), nullable=True),
        sa.Column("year_completed", sa.Integer(), nullable=True),
        sa.Column(
            "completion_calendar",
            sa.Enum("ETHIOPIAN", "GREGORIAN", name="calendarsystem", native_enum=False, length=20),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=80), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("updated_by_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["bank_id"], ["banks.id"], name=op.f("fk_bank_infrastructure_bank_id_banks")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_bank_infrastructure_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_id"],
            ["currencies.id"],
            name=op.f("fk_bank_infrastructure_currency_id_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["statistic_sources.id"],
            name=op.f("fk_bank_infrastructure_source_id_statistic_sources"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_bank_infrastructure_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bank_infrastructure")),
    )
    op.create_index(op.f("ix_bank_infrastructure_bank_id"), "bank_infrastructure", ["bank_id"])
    op.create_index(
        op.f("ix_bank_infrastructure_headquarters_ownership"),
        "bank_infrastructure",
        ["headquarters_ownership"],
    )


def downgrade() -> None:
    op.drop_table("bank_infrastructure")
    op.drop_table("bank_branches")
    op.drop_table("statistic_values")
    op.drop_table("statistic_sources")
    op.drop_table("metric_definitions")
    op.drop_table("units")
    op.drop_table("reporting_periods")
    op.drop_table("currencies")
