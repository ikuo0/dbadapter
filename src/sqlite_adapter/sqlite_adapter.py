from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Generic, Optional, Sequence, Type, TypeVar, cast

from sqlalchemy import (Engine, Integer, String, Table, create_engine, inspect,
                        select)
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            sessionmaker)


class SQLiteConfig:
    DB_PATH: str = "sqlite_database.db"

class SQLiteTableSchema(DeclarativeBase):
    pass

class SQLiteOrderDirection(Enum):
    ASC = "asc"
    DESC = "desc"

@dataclass
class SQLiteOrderSpec:
    column: str
    direction: SQLiteOrderDirection  # 'asc' or 'desc'

@dataclass
class SQLitePageToken:
    orders: tuple[SQLiteOrderSpec, ...]
    last_values: tuple[object, ...]

T = TypeVar("T")

@dataclass
class SQLitePageResult(Generic[T]):
    items: Sequence[T]
    next_token: Optional[SQLitePageToken]

class SQLiteAdapter:
    @staticmethod
    def get_engine(config: SQLiteConfig) -> "Engine":
        engine = create_engine(f"sqlite:///{config.DB_PATH}", echo=False)
        return engine

    @staticmethod
    def get_session_factory(engine: Engine) -> sessionmaker[Session]:
        return sessionmaker(bind=engine, autoflush=True, expire_on_commit=False)

    @staticmethod
    def get_session(engine: Engine) -> Session:
        return SQLiteAdapter.get_session_factory(engine)()

    @staticmethod
    def create_all_table(engine: Engine) -> None:
        SQLiteTableSchema.metadata.create_all(engine)

    @staticmethod
    def create_table(engine: Engine, table_schema: Type[SQLiteTableSchema]) -> None:
        table: Table = cast(Table, table_schema.__table__)
        table.create(engine, checkfirst=True)

    @staticmethod
    def exists_table(engine: Engine, table_schema: Type[SQLiteTableSchema]) -> bool:
        table: Table = cast(Table, table_schema.__table__)
        insp = inspect(engine)
        return insp.has_table(table.name)

    @staticmethod
    def delete_table(engine: Engine, table_schema: Type[SQLiteTableSchema]) -> None:
        table: Table = cast(Table, table_schema.__table__)
        table.drop(engine, checkfirst=True)
