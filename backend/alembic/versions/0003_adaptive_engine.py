"""Add adaptive planning engine tables (Phase 3).

Revision ID: 0003_adaptive_engine
Revises: 0002_core_life_management
Create Date: 2026-12-25 00:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_adaptive_engine"
down_revision: str | None = "0002_core_life_management"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_VARIANT = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "adaptation_events",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="medium"),
        sa.Column("payload", JSON_VARIANT, nullable=False),
        sa.Column("impact_summary", JSON_VARIANT, nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="detected"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_adaptation_events_event_type"), "adaptation_events", ["event_type"])
    op.create_index(op.f("ix_adaptation_events_user_id"), "adaptation_events", ["user_id"])

    op.create_table(
        "schedule_proposals",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("adaptation_event_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("summary", sa.String(length=280), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("score_breakdown", JSON_VARIANT, nullable=False),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["adaptation_event_id"],
            ["adaptation_events.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_schedule_proposals_adaptation_event_id"),
        "schedule_proposals",
        ["adaptation_event_id"],
    )
    op.create_index(op.f("ix_schedule_proposals_user_id"), "schedule_proposals", ["user_id"])

    op.create_table(
        "schedule_changes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("proposal_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("change_type", sa.String(length=24), nullable=False),
        sa.Column("target_type", sa.String(length=24), nullable=False),
        sa.Column("target_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("original_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("original_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("proposed_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("proposed_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("commitment_type", sa.String(length=16), nullable=False, server_default="flexible"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["proposal_id"], ["schedule_proposals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_schedule_changes_proposal_id"), "schedule_changes", ["proposal_id"])
    op.create_index(op.f("ix_schedule_changes_user_id"), "schedule_changes", ["user_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_schedule_changes_user_id"), table_name="schedule_changes")
    op.drop_index(op.f("ix_schedule_changes_proposal_id"), table_name="schedule_changes")
    op.drop_table("schedule_changes")

    op.drop_index(op.f("ix_schedule_proposals_user_id"), table_name="schedule_proposals")
    op.drop_index(op.f("ix_schedule_proposals_adaptation_event_id"), table_name="schedule_proposals")
    op.drop_table("schedule_proposals")

    op.drop_index(op.f("ix_adaptation_events_user_id"), table_name="adaptation_events")
    op.drop_index(op.f("ix_adaptation_events_event_type"), table_name="adaptation_events")
    op.drop_table("adaptation_events")
