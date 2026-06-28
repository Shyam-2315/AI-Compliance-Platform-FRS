"""ai findings ocr hardening

Revision ID: 0007_ai_findings_ocr
Revises: 0006_reports_notifications
Create Date: 2026-06-28 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_ai_findings_ocr"
down_revision: str | None = "0006_reports_notifications"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    _add_column_if_missing("claim_documents", sa.Column("ocr_confidence", sa.Float()))
    _add_column_if_missing(
        "claim_documents", sa.Column("extraction_source", sa.String(length=40))
    )
    if not _has_table("claim_ai_findings"):
        op.create_table(
            "claim_ai_findings",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organization_id", sa.Integer(), nullable=False),
            sa.Column("claim_id", sa.Integer(), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("red_flags", sa.Text(), nullable=False),
            sa.Column("missing_documentation", sa.Text(), nullable=False),
            sa.Column("compliance_risks", sa.Text(), nullable=False),
            sa.Column("recommended_actions", sa.Text(), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["claim_id"], ["claims.id"]),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("claim_id"),
        )
    _create_index_if_missing("ix_claim_ai_findings_id", "claim_ai_findings", ["id"])


def downgrade() -> None:
    if _has_table("claim_ai_findings"):
        op.drop_table("claim_ai_findings")
    for column in ["extraction_source", "ocr_confidence"]:
        if _has_column("claim_documents", column):
            op.drop_column("claim_documents", column)


def _inspector() -> sa.Inspector:
    return sa.inspect(op.get_bind())


def _has_table(table_name: str) -> bool:
    return table_name in _inspector().get_table_names()


def _has_column(table_name: str, column_name: str) -> bool:
    return column_name in {column["name"] for column in _inspector().get_columns(table_name)}


def _has_index(table_name: str, index_name: str) -> bool:
    return index_name in {index["name"] for index in _inspector().get_indexes(table_name)}


def _add_column_if_missing(table_name: str, column: sa.Column) -> None:
    if not _has_column(table_name, column.name):
        op.add_column(table_name, column)


def _create_index_if_missing(
    index_name: str,
    table_name: str,
    columns: list[str],
    unique: bool = False,
) -> None:
    if not _has_index(table_name, index_name):
        op.create_index(index_name, table_name, columns, unique=unique)
