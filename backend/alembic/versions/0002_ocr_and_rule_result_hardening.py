"""ocr and rule result hardening

Revision ID: 0002_ocr_rule_hardening
Revises: 0001_initial_schema
Create Date: 2026-06-26 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_ocr_rule_hardening"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "claims",
        sa.Column("ai_status", sa.String(length=20), nullable=False, server_default="PENDING"),
    )
    op.add_column(
        "claims",
        sa.Column("review_status", sa.String(length=20), nullable=False, server_default="PENDING"),
    )
    op.add_column("claim_documents", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("claim_documents", sa.Column("ocr_status", sa.String(length=32), nullable=True))
    op.add_column("claim_documents", sa.Column("ocr_error", sa.Text(), nullable=True))
    op.add_column(
        "claim_documents",
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "rule_results",
        sa.Column("rule_name", sa.String(length=255), nullable=False, server_default=""),
    )
    op.add_column(
        "rule_results",
        sa.Column("status", sa.String(length=10), nullable=False, server_default="FAIL"),
    )
    op.add_column(
        "rule_results",
        sa.Column("priority", sa.String(length=10), nullable=False, server_default="LOW"),
    )
    op.add_column(
        "rule_results",
        sa.Column("score_awarded", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column("rule_results", sa.Column("failure_reason", sa.Text(), nullable=True))
    op.add_column("rule_results", sa.Column("evidence", sa.Text(), nullable=True))
    op.add_column("rule_results", sa.Column("recommendation", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("rule_results", "recommendation")
    op.drop_column("rule_results", "evidence")
    op.drop_column("rule_results", "failure_reason")
    op.drop_column("rule_results", "score_awarded")
    op.drop_column("rule_results", "priority")
    op.drop_column("rule_results", "status")
    op.drop_column("rule_results", "rule_name")
    op.drop_column("claim_documents", "uploaded_at")
    op.drop_column("claim_documents", "ocr_error")
    op.drop_column("claim_documents", "ocr_status")
    op.drop_column("claim_documents", "extracted_text")
    op.drop_column("claims", "review_status")
    op.drop_column("claims", "ai_status")
