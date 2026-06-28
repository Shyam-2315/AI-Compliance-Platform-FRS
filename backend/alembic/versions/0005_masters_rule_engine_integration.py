"""masters rule engine integration

Revision ID: 0005_masters_rule_engine
Revises: 0004_rbac_org_team
Create Date: 2026-06-28 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_masters_rule_engine"
down_revision: str | None = "0004_rbac_org_team"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if not _has_table("bhs_matrix_records"):
        op.create_table(
            "bhs_matrix_records",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("bhs_id", sa.String(length=80), nullable=False),
            sa.Column("service_category", sa.String(length=255), nullable=False),
            sa.Column("service", sa.String(length=255), nullable=False),
            sa.Column("proc_code", sa.String(length=20), nullable=False),
            sa.Column("mod1", sa.String(length=20), nullable=True),
            sa.Column("mod2", sa.String(length=20), nullable=True),
            sa.Column("mod3", sa.String(length=20), nullable=True),
            sa.Column("mod4", sa.String(length=20), nullable=True),
            sa.Column("allowed_places_of_service", sa.Text(), nullable=False),
            sa.Column("icd10", sa.String(length=40), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("bhs_id"),
        )
    _create_index_if_missing("ix_bhs_matrix_records_id", "bhs_matrix_records", ["id"])
    _create_index_if_missing(
        "ix_bhs_matrix_records_bhs_id", "bhs_matrix_records", ["bhs_id"], unique=True
    )
    _create_index_if_missing(
        "ix_bhs_matrix_records_proc_code", "bhs_matrix_records", ["proc_code"]
    )
    _create_index_if_missing("ix_bhs_matrix_records_icd10", "bhs_matrix_records", ["icd10"])

    if not _has_table("cpt_credential_mappings"):
        op.create_table(
            "cpt_credential_mappings",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("license", sa.String(length=80), nullable=False),
            sa.Column("cpt_code", sa.String(length=5), nullable=False),
            sa.Column("service_description", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("license", "cpt_code", name="uq_cpt_credential_license_code"),
        )
    _create_index_if_missing("ix_cpt_credential_mappings_id", "cpt_credential_mappings", ["id"])
    _create_index_if_missing(
        "ix_cpt_credential_mappings_cpt_code", "cpt_credential_mappings", ["cpt_code"]
    )


def downgrade() -> None:
    if _has_table("cpt_credential_mappings"):
        op.drop_table("cpt_credential_mappings")
    if _has_table("bhs_matrix_records"):
        op.drop_table("bhs_matrix_records")


def _inspector() -> sa.Inspector:
    return sa.inspect(op.get_bind())


def _has_table(table_name: str) -> bool:
    return table_name in _inspector().get_table_names()


def _has_index(table_name: str, index_name: str) -> bool:
    return index_name in {index["name"] for index in _inspector().get_indexes(table_name)}


def _create_index_if_missing(
    index_name: str,
    table_name: str,
    columns: list[str],
    unique: bool = False,
) -> None:
    if not _has_index(table_name, index_name):
        op.create_index(index_name, table_name, columns, unique=unique)
