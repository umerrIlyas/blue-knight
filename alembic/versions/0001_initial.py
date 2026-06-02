"""initial schema: users, search_configurations, chat_messages, criterias, criteria_versions

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-02

The entire schema lives in this single revision. ``downgrade`` drops everything
(tables + enum types). Enum creation uses ``checkfirst`` and table creation is guarded
so a replay does not error.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CHAT_ROLE = postgresql.ENUM(
    "user", "agent", "system", name="chat_role", create_type=False
)
VERSION_SOURCE = postgresql.ENUM(
    "initial", "agent_edit", "manual_revert", name="criteria_version_source", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    # Enum types — checkfirst makes re-creation a no-op on replay.
    CHAT_ROLE.create(bind, checkfirst=True)
    VERSION_SOURCE.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("org_id", sa.BigInteger(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False, unique=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_users_org_id", "users", ["org_id"], if_not_exists=True)

    op.create_table(
        "search_configurations",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("org_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_by_user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        if_not_exists=True,
    )
    op.create_index(
        "ix_search_configurations_org_id", "search_configurations", ["org_id"], if_not_exists=True
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "search_configuration_id",
            sa.BigInteger(),
            sa.ForeignKey("search_configurations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", CHAT_ROLE, nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        if_not_exists=True,
    )
    op.create_index(
        "ix_chat_messages_sc_id_id",
        "chat_messages",
        ["search_configuration_id", "id"],
        if_not_exists=True,
    )

    op.create_table(
        "criterias",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "search_configuration_id",
            sa.BigInteger(),
            sa.ForeignKey("search_configurations.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_by_user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        if_not_exists=True,
    )

    op.create_table(
        "criteria_versions",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "criteria_id",
            sa.BigInteger(),
            sa.ForeignKey("criterias.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        sa.Column("diff", postgresql.JSONB(), nullable=True),
        sa.Column("editor_user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("source", VERSION_SOURCE, nullable=False),
        sa.Column(
            "caused_by_message_id",
            sa.BigInteger(),
            sa.ForeignKey("chat_messages.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ts", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "criteria_id", "version", name="uq_criteria_versions_criteria_version"
        ),
        if_not_exists=True,
    )
    op.create_index(
        "ix_criteria_versions_criteria_id_version",
        "criteria_versions",
        ["criteria_id", "version"],
        if_not_exists=True,
    )


def downgrade() -> None:
    bind = op.get_bind()
    op.drop_table("criteria_versions", if_exists=True)
    op.drop_table("criterias", if_exists=True)
    op.drop_table("chat_messages", if_exists=True)
    op.drop_table("search_configurations", if_exists=True)
    op.drop_table("users", if_exists=True)
    VERSION_SOURCE.drop(bind, checkfirst=True)
    CHAT_ROLE.drop(bind, checkfirst=True)
