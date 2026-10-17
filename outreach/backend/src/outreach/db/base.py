"""Declarative base, constraint naming convention, and shared column types."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, Any

from sqlalchemy import BigInteger, DateTime, Integer, MetaData
from sqlalchemy import Enum as SaEnum
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
}

# BIGINT UNSIGNED on MySQL; INTEGER on SQLite so autoincrement PKs work in tests.
_big_int = (
    BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql").with_variant(Integer, "sqlite")
)

IntPk = Annotated[int, mapped_column(_big_int, primary_key=True, autoincrement=True)]


def utc_now_naive() -> datetime:
    """UTC timestamp without tzinfo, suitable for MySQL DATETIME storage."""
    return datetime.now(UTC).replace(tzinfo=None)


def fk_column_type() -> Any:
    """Column type matching the primary-key type for foreign keys."""
    return _big_int


def enum_column(enum_cls: type[Enum]) -> SaEnum:
    """Store a str enum as VARCHAR(32) by its value (e.g. "discovered").

    ``native_enum=False`` avoids a MySQL ENUM; ``values_callable`` stores the
    member value rather than its name.
    """
    return SaEnum(
        enum_cls,
        native_enum=False,
        length=32,
        values_callable=lambda enum: [member.value for member in enum],
    )


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map = {dict[str, Any]: JSON, list[Any]: JSON}


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, onupdate=utc_now_naive, nullable=False
    )
