"""beta auth hardening

Revision ID: 0003_beta_auth_hardening
Revises: 0002_ocr_rule_hardening
Create Date: 2026-06-28 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_beta_auth_hardening"
down_revision: str | None = "0002_ocr_rule_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if not _has_column("users", "first_name"):
        op.add_column("users", sa.Column("first_name", sa.String(length=100), nullable=True))
    if not _has_column("users", "last_name"):
        op.add_column("users", sa.Column("last_name", sa.String(length=100), nullable=True))
    if not _has_column("users", "password_hash"):
        op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    if not _has_column("users", "role"):
        op.add_column(
            "users",
            sa.Column("role", sa.String(length=50), nullable=False, server_default="ADMIN"),
        )
    if not _has_column("users", "status"):
        op.add_column(
            "users",
            sa.Column("status", sa.String(length=20), nullable=False, server_default="ACTIVE"),
        )
    if not _has_column("users", "is_first_login"):
        op.add_column(
            "users",
            sa.Column("is_first_login", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
    if not _has_column("users", "invitation_status"):
        op.add_column(
            "users",
            sa.Column(
                "invitation_status",
                sa.String(length=20),
                nullable=False,
                server_default="ACCEPTED",
            ),
        )
    if not _has_column("users", "last_login_at"):
        op.add_column(
            "users",
            sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        )
    op.execute("UPDATE users SET password_hash = hashed_password WHERE password_hash IS NULL")

    if not _has_table("mfa_codes"):
        op.create_table(
            "mfa_codes",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("code_hash", sa.String(length=255), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    _create_index_if_missing("ix_mfa_codes_id", "mfa_codes", ["id"])
    _create_index_if_missing("ix_mfa_codes_user_id", "mfa_codes", ["user_id"])

    if not _has_table("password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("token_hash", sa.String(length=255), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    _create_index_if_missing("ix_password_reset_tokens_id", "password_reset_tokens", ["id"])
    _create_index_if_missing(
        "ix_password_reset_tokens_user_id",
        "password_reset_tokens",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_password_reset_tokens_user_id"), table_name="password_reset_tokens")
    op.drop_index(op.f("ix_password_reset_tokens_id"), table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
    op.drop_index(op.f("ix_mfa_codes_user_id"), table_name="mfa_codes")
    op.drop_index(op.f("ix_mfa_codes_id"), table_name="mfa_codes")
    op.drop_table("mfa_codes")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "invitation_status")
    op.drop_column("users", "is_first_login")
    op.drop_column("users", "status")
    op.drop_column("users", "role")
    op.drop_column("users", "password_hash")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")


def _inspector() -> sa.Inspector:
    return sa.inspect(op.get_bind())


def _has_table(table_name: str) -> bool:
    return table_name in _inspector().get_table_names()


def _has_column(table_name: str, column_name: str) -> bool:
    return column_name in {column["name"] for column in _inspector().get_columns(table_name)}


def _has_index(table_name: str, index_name: str) -> bool:
    return index_name in {index["name"] for index in _inspector().get_indexes(table_name)}


def _create_index_if_missing(index_name: str, table_name: str, columns: list[str]) -> None:
    if not _has_index(table_name, index_name):
        op.create_index(index_name, table_name, columns, unique=False)
