"""SQLAlchemy ORM models mirroring the single Alembic revision.

The schema centres on ``search_configurations`` as the parent owning one chat
transcript (``chat_messages``) and one mutable ``criterias`` row, with an immutable
``criteria_versions`` history hanging off the criteria.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ENUM, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    CHAT_ROLE_ENUM,
    CRITERIA_VERSION_SOURCE_ENUM,
    Base,
    ChatRole,
    CriteriaVersionSource,
)

# create_type=False: the enum types are created/dropped by the Alembic migration, not
# implicitly by table DDL. This keeps all schema authority in one place.
chat_role_enum = ENUM(ChatRole, name=CHAT_ROLE_ENUM, create_type=False)
criteria_version_source_enum = ENUM(
    CriteriaVersionSource, name=CRITERIA_VERSION_SOURCE_ENUM, create_type=False
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    org_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class SearchConfiguration(Base):
    __tablename__ = "search_configurations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    org_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    created_by_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        # Serves cursor pagination: WHERE sc_id = ? AND id > ? ORDER BY id LIMIT n.
        Index("ix_chat_messages_sc_id_id", "search_configuration_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    search_configuration_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("search_configurations.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[ChatRole] = mapped_column(chat_role_enum, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    msg_metadata: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Criteria(Base):
    __tablename__ = "criterias"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    search_configuration_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("search_configurations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,  # 1-1 with the parent config.
    )
    content: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_by_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )


class CriteriaVersion(Base):
    __tablename__ = "criteria_versions"
    __table_args__ = (
        # Enforces Invariant 3: dense, monotonic, gap-free versions per criteria.
        UniqueConstraint("criteria_id", "version", name="uq_criteria_versions_criteria_version"),
        Index("ix_criteria_versions_criteria_id_version", "criteria_id", "version"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    criteria_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("criterias.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    diff: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    editor_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    source: Mapped[CriteriaVersionSource] = mapped_column(
        criteria_version_source_enum, nullable=False
    )
    caused_by_message_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("chat_messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
