"""rbac organizations team management

Revision ID: 0004_rbac_org_team
Revises: 0003_beta_auth_hardening
Create Date: 2026-06-28 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_rbac_org_team"
down_revision: str | None = "0003_beta_auth_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    _add_column_if_missing("organizations", sa.Column("code", sa.String(length=40), nullable=True))
    _add_column_if_missing(
        "organizations", sa.Column("email", sa.String(length=320), nullable=True)
    )
    _add_column_if_missing(
        "organizations", sa.Column("contact_number", sa.String(length=40), nullable=True)
    )
    _add_column_if_missing(
        "organizations",
        sa.Column("contact_person_first_name", sa.String(length=100), nullable=True),
    )
    _add_column_if_missing(
        "organizations",
        sa.Column("contact_person_last_name", sa.String(length=100), nullable=True),
    )
    _add_column_if_missing("organizations", sa.Column("state", sa.String(length=80), nullable=True))
    _add_column_if_missing("organizations", sa.Column("city", sa.String(length=120), nullable=True))
    _add_column_if_missing(
        "organizations", sa.Column("zip_code", sa.String(length=20), nullable=True)
    )
    _add_column_if_missing(
        "organizations", sa.Column("address", sa.String(length=255), nullable=True)
    )
    _add_column_if_missing(
        "organizations",
        sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
    )
    _add_column_if_missing(
        "organizations",
        sa.Column(
            "invitation_status",
            sa.String(length=20),
            nullable=False,
            server_default="ACCEPTED",
        ),
    )
    _create_index_if_missing("ix_organizations_code", "organizations", ["code"], unique=True)

    if not _has_table("roles"):
        op.create_table(
            "roles",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organization_id", sa.Integer(), nullable=True),
            sa.Column("name", sa.String(length=80), nullable=False),
            sa.Column("description", sa.String(length=255), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("is_system_role", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("organization_id", "name", name="uq_role_org_name"),
        )
    _create_index_if_missing("ix_roles_id", "roles", ["id"])

    if not _has_table("permissions"):
        op.create_table(
            "permissions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("module", sa.String(length=80), nullable=False),
            sa.Column("action", sa.String(length=20), nullable=False),
            sa.Column("code", sa.String(length=120), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("module", "action", name="uq_permission_module_action"),
            sa.UniqueConstraint("code"),
        )
    _create_index_if_missing("ix_permissions_id", "permissions", ["id"])

    if not _has_table("role_permissions"):
        op.create_table(
            "role_permissions",
            sa.Column("role_id", sa.Integer(), nullable=False),
            sa.Column("permission_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"]),
            sa.ForeignKeyConstraint(["role_id"], ["roles.id"]),
            sa.PrimaryKeyConstraint("role_id", "permission_id"),
        )

    _add_column_if_missing("users", sa.Column("role_id", sa.Integer(), nullable=True))
    _add_column_if_missing(
        "users", sa.Column("contact_number", sa.String(length=40), nullable=True)
    )

    _add_column_if_missing("audit_logs", sa.Column("actor_user_id", sa.Integer(), nullable=True))
    _add_column_if_missing(
        "audit_logs", sa.Column("actor_email", sa.String(length=320), nullable=True)
    )
    _add_column_if_missing("audit_logs", sa.Column("module", sa.String(length=80), nullable=True))
    _add_column_if_missing(
        "audit_logs", sa.Column("ip_address", sa.String(length=80), nullable=True)
    )
    if _has_column("audit_logs", "organization_id"):
        with op.batch_alter_table("audit_logs", recreate="auto") as batch_op:
            batch_op.alter_column("organization_id", nullable=True)


def downgrade() -> None:
    for column in ["ip_address", "module", "actor_email", "actor_user_id"]:
        if _has_column("audit_logs", column):
            op.drop_column("audit_logs", column)
    for column in ["contact_number", "role_id"]:
        if _has_column("users", column):
            op.drop_column("users", column)
    if _has_table("role_permissions"):
        op.drop_table("role_permissions")
    if _has_table("permissions"):
        op.drop_table("permissions")
    if _has_table("roles"):
        op.drop_table("roles")
    for column in [
        "invitation_status",
        "status",
        "address",
        "zip_code",
        "city",
        "state",
        "contact_person_last_name",
        "contact_person_first_name",
        "contact_number",
        "email",
        "code",
    ]:
        if _has_column("organizations", column):
            op.drop_column("organizations", column)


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
