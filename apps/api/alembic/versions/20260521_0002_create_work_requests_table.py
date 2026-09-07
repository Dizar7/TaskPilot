"""create work requests table

Revision ID: 20260521_0002
Revises: 20260521_0001
Create Date: 2026-05-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260521_0002"
down_revision: str | None = "20260521_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    request_type_enum = postgresql.ENUM(
        "PURCHASE",
        "VACATION",
        "EQUIPMENT",
        "GENERAL",
        name="request_type",
    )
    request_status_enum = postgresql.ENUM(
        "DRAFT",
        "PENDING",
        "APPROVED",
        "REJECTED",
        "CANCELLED",
        name="request_status",
    )
    request_type_enum.create(op.get_bind(), checkfirst=True)
    request_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "work_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requester_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "request_type",
            postgresql.ENUM(name="request_type", create_type=False),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM(name="request_status", create_type=False),
            server_default="DRAFT",
            nullable=False,
        ),
        sa.Column("ai_generated", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["requester_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_work_requests_requester_id", "work_requests", ["requester_id"])


def downgrade() -> None:
    op.drop_index("ix_work_requests_requester_id", table_name="work_requests")
    op.drop_table("work_requests")
    postgresql.ENUM(name="request_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="request_type").drop(op.get_bind(), checkfirst=True)
