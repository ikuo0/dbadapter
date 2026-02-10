from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import (Any, Generic, Iterator, Optional, Sequence, Type, TypeVar,
                    cast)

from sqlalchemy import (Engine, Integer, String, Table, create_engine, func,
                        inspect, select, text)
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            sessionmaker)
from sqlalchemy.pool import NullPool

@dataclass
class SQLiteConfig:
    DB_PATH: str = "sqlite_database.db"
    echo: bool = False
    busy_timeout_ms: int = 5000  # milliseconds

class SQLiteTableSchema(DeclarativeBase):
    pass

TypeTableSchema = TypeVar("TypeTableSchema", bound=SQLiteTableSchema)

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


@dataclass
class SQLitePageResult(Generic[TypeTableSchema]):
    items: Sequence[TypeTableSchema]
    next_token: Optional[SQLitePageToken]

@dataclass
class SQLiteDBStats:
    db_path: str = ""
    exists: bool = False
    locked: bool = False
    journal_mode: str = ""
    locking_mode: str = ""
    busy_timeout_ms: int = 0
    table_count: int = 0
    file_created_time: Optional[float] = None
    file_modified_time: Optional[float] = None

@dataclass
class SQLiteTableStats:
    table_name: str
    row_count: int
    columns: list[str]
    column_types: list[str]
    column_sizes: list[int]

class SQLiteAdapter:
    @staticmethod
    def create_db_file_if_not_exists(config: SQLiteConfig) -> None:
        db_file = Path(config.DB_PATH)
        if not db_file.exists():
            # SQLiteのDBファイルを作成
            conn = sqlite3.connect(config.DB_PATH, timeout=config.busy_timeout_ms / 1000)
            conn.close()

    @staticmethod
    def delete_db_file_if_exists(config: SQLiteConfig) -> None:
        db_file = Path(config.DB_PATH)
        if db_file.exists():
            db_file.unlink()

    @staticmethod
    def diagonosis_db_file(config: SQLiteConfig) -> SQLiteDBStats:
        result = SQLiteDBStats()
        db_file = Path(config.DB_PATH)
        db_file_exists = db_file.exists()
        if not db_file_exists:
            return result
        result.db_path = str(db_file.resolve())
        result.exists = True
        stats = os.stat(config.DB_PATH)
        result.file_created_time = stats.st_ctime
        result.file_modified_time = stats.st_mtime
        try:
            conn = sqlite3.connect(config.DB_PATH, timeout=config.busy_timeout_ms / 1000)
            cursor = conn.cursor()
            # PRAGMA journal_mode
            cursor.execute("PRAGMA journal_mode;")
            row = cursor.fetchone()
            if row:
                result.journal_mode = row[0]
            # PRAGMA locking_mode
            cursor.execute("PRAGMA locking_mode;")
            row = cursor.fetchone()
            if row:
                result.locking_mode = row[0]
            # PRAGMA busy_timeout_ms
            cursor.execute("PRAGMA busy_timeout_ms;")
            row = cursor.fetchone()
            if row:
                result.busy_timeout_ms = row[0]
            # テーブル数の取得
            cursor.execute("SELECT count(name) FROM sqlite_master WHERE type='table';")
            row = cursor.fetchone()
            if row:
                result.table_count = row[0]
            conn.close()
        except sqlite3.OperationalError:
            result.locked = True
        return result

    @staticmethod
    def get_engine(config: SQLiteConfig) -> "Engine":
        engine = create_engine(f"sqlite:///{config.DB_PATH}", poolclass=NullPool, echo=config.echo)
        return engine

    @staticmethod
    @contextmanager
    def sqlite_adapter_engine(config: SQLiteConfig) -> Iterator[Engine]:
        SQLiteAdapter.create_db_file_if_not_exists(config)
        engine = SQLiteAdapter.get_engine(config)
        try:
            yield engine
        finally:
            engine.dispose()

    @staticmethod
    def get_session_factory(engine: Engine) -> sessionmaker[Session]:
        return sessionmaker(bind=engine, autoflush=True, expire_on_commit=False)

    @staticmethod
    @contextmanager
    def session_scope(engine: Engine, commit: bool = True, rollback: bool = True) -> Iterator[Session]:
        session = Session(engine)
        try:
            yield session
            if commit:
                session.commit()
        except Exception:
            if rollback:
                session.rollback()
            raise
        finally:
            session.close()

    # @staticmethod
    # def get_session(engine: Engine) -> Session:
    #     return SQLiteAdapter.get_session_factory(engine)()


    @staticmethod
    def create_all_table(engine: Engine) -> None:
        SQLiteTableSchema.metadata.create_all(engine)

    @staticmethod
    def create_table(session: Session, table_schema: Type[SQLiteTableSchema]) -> None:
        table: Table = cast(Table, table_schema.__table__)
        table.create(session.get_bind(), checkfirst=True)

    @staticmethod
    def exists_table(session: Session, table_schema: Type[SQLiteTableSchema]) -> bool:
        table: Table = cast(Table, table_schema.__table__)
        insp = inspect(session.get_bind())
        return insp.has_table(table.name)

    @staticmethod
    def delete_table(session: Session, table_schema: Type[SQLiteTableSchema]) -> None:
        table: Table = cast(Table, table_schema.__table__)
        table.drop(session.get_bind(), checkfirst=True)

    """
    テーブル内の全レコード削除
    返却値は削除したレコード数
    例）deleted_count = SQLiteAdapter.clear_table(engine, MyTableSchema)
    """
    @staticmethod
    def clear_table(session: Session, table_schema: Type[SQLiteTableSchema]) -> int:
        table: Table = cast(Table, table_schema.__table__)
        result = session.execute(table.delete())
        return result.rowcount or 0

    @staticmethod
    def table_list(session: Session) -> list[str]:
        with session.begin():
            names = session.execute(text(
                "SELECT name FROM sqlite_master WHERE type='table';"
            )).all()
        return [name[0] for name in names]

    @staticmethod
    def table_column_list(session: Session, table_schema: Type[SQLiteTableSchema]) -> list[str]:
        table: Table = cast(Table, table_schema.__table__)
        with session.begin():
            result = session.execute(text(f"PRAGMA table_info('{table.name}');")).all()
        return [row[1] for row in result]

    @staticmethod
    def table_stats(session: Session, table_schema: Type[SQLiteTableSchema]) -> SQLiteTableStats:
        table: Table = cast(Table, table_schema.__table__)
        with session.begin():
            row_count = session.execute(
                select(func.count()).select_from(table)
            ).scalar_one()
        with session.begin():
            insp = inspect(session.get_bind())
        columns_info = insp.get_columns(table.name)
        columns = [col["name"] for col in columns_info]
        column_types = [str(col["type"]) for col in columns_info]
        column_sizes = [col.get("length", 0) or 0 for col in columns_info]
        return SQLiteTableStats(
            table_name=table.name,
            row_count=row_count,
            columns=columns,
            column_types=column_types,
            column_sizes=column_sizes
        )

    @staticmethod
    def insert_record(
        session: Session,
        record: SQLiteTableSchema
    ) -> None:
        session.add(record)

    @staticmethod
    def insert_records(
        session: Session,
        records: Sequence[SQLiteTableSchema],
    ) -> None:
        session.add_all(records)

    """
    レコード１件取得
    pk は主キーの値、定義順にタプルで渡す
    例）主キーが (id, sub_id) の場合、 pk=(1, 2) のように渡す
    返却値は該当レコード、存在しない場合は None
    例）record = SQLiteAdapter.get_record_by_pk(engine, MyTableSchema, pk=(1, 2))
    主キーが一つの場合は、タプルでなく単一の値を渡すことも可能
    例）主キーが id の場合、 pk=1 のように渡す
    例）record = SQLiteAdapter.get_record_by_pk(engine, MyTableSchema, pk=1)
    返却値は該当レコード、存在しない場合は None
    例）record = SQLiteAdapter.get_record_by_pk(engine, MyTableSchema, pk=1)
    """
    @staticmethod
    def get_record_by_pk(
        session: Session,
        table_schema: Type[TypeTableSchema],
        pk: Any
    ) -> Optional[TypeTableSchema]:
        record = session.get(table_schema, pk)
        return record

    """
    レコード１件削除
    pk は主キーの値、定義順にタプルで渡す
    例）主キーが (id, sub_id) の場合、 pk=(1, 2) のように渡す
    主キーが一つの場合は、タプルでなく単一の値を渡すことも可能
    例）主キーが id の場合、 pk=1 のように渡す
    返却値は削除成功時に True、該当レコードが存在しない場合は False
    例）success = SQLiteAdapter.delete_record(engine, MyTableSchema, pk=(1, 2))
    例）success = SQLiteAdapter.delete_record(engine, MyTableSchema, pk=1)
    """
    @staticmethod
    def delete_record(
        session: Session,
        record: SQLiteTableSchema,
        pk: Any,
    ) -> bool:
        obj = session.get(type(record), pk)
        if obj:
            session.delete(obj)
            return True
        return False
