from __future__ import annotations

import os
import sqlite3
import sys
from dataclasses import dataclass, asdict, field
from enum import Enum
from pathlib import Path
from typing import Any, Generic, Optional, Sequence, Type, TypeVar, cast

from sqlalchemy import (Engine, Integer, String, Table, create_engine, inspect,
                        select)
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            sessionmaker)

from src.sqlite_adapter.sqlite_adapter import (SQLiteAdapter, SQLiteConfig,
                                               SQLitePageResult,
                                               SQLitePageToken,
                                               SQLiteTableSchema)

HITS_FILE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
OUT_DIRECTORY = os.path.join(HITS_FILE_DIRECTORY, "tmp")
SQLITE_DB_PATH = os.path.join(OUT_DIRECTORY, "test_sqlite_adapter.db")
os.makedirs(OUT_DIRECTORY, exist_ok=True)

def get_config() -> SQLiteConfig:
    return SQLiteConfig(DB_PATH=SQLITE_DB_PATH)

def meta(**kwargs):
    return kwargs

"""
テスト用テーブルスキーマ等
"""
@dataclass
class UserData:
    id: str = field(metadata=meta(pk=True, type="string", max_length=256)) # pk
    name: str = field(metadata=meta(type="string", max_length=256))
    email: str = field(metadata=meta(type="string", max_length=256))

@dataclass
class UserDataEx:
    id: str = field(metadata=meta(pk=True, type="string", max_length=256)) # pk
    touch_time: int = field(metadata=meta(sk=True, type="integer")) # sk
    name: str = field(metadata=meta(type="string", max_length=256))
    email: str = field(metadata=meta(type="string", max_length=256))

class UserDataSchema(SQLiteTableSchema):
    __tablename__ = "user_data"
    id: Mapped[str] = mapped_column(String(256), primary_key=True)
    name: Mapped[str] = mapped_column(String(256))
    email: Mapped[str] = mapped_column(String)
    __primary_key__ = ("id",)

class UserDataExSchema(SQLiteTableSchema):
    __tablename__ = "user_data_ex"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    touch_time: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String)
    __primary_key__ = ("id", "touch_time")


Schemas = {
    UserData: UserDataSchema,
    UserDataEx: UserDataExSchema
}

def delete_test_tables(session: Session) -> None:
    adapter = SQLiteAdapter()
    for schema in Schemas.values():
        adapter.delete_table(session, schema)

"""
戻り値クラスの試験
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_adapter_test.py::test_sqlite_page_result
"""
def test_sqlite_page_result() -> None:
    result = SQLitePageResult[int](items=[1, 2, 3], next_token=None)
    assert result.items == [1, 2, 3]
    assert result.next_token is None
    result_with_token = SQLitePageResult[int](items=[4, 5, 6], next_token=SQLitePageToken(orders=(), last_values=()))    
    assert result_with_token.items == [4, 5, 6]
    assert result_with_token.next_token is not None
    assert result_with_token.next_token.orders == ()
    assert result_with_token.next_token.last_values == ()

"""
DB作成と削除のテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_adapter_test.py::test_create_and_delete
"""
def test_create_and_delete() -> None:
    config = get_config()
    adapter = SQLiteAdapter()

    # DBファイルが存在しないことを確認
    adapter.delete_db_file_if_exists(config)
    assert not os.path.exists(config.DB_PATH)

    # DBファイル作成
    adapter.create_db_file_if_not_exists(config)
    assert os.path.exists(config.DB_PATH)

    # file stats
    stats_before = os.stat(config.DB_PATH)
    assert stats_before.st_size >= 0
    print("#" * 100)
    print(f"DB file created: {config.DB_PATH}, size: {stats_before.st_size} bytes")
    print(stats_before)
    print("#" * 100)

    # DBファイル削除
    adapter.delete_db_file_if_exists(config)
    assert not os.path.exists(config.DB_PATH)

"""
テーブル作成と削除のテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_adapter_test.py::test_create_and_delete_table
"""
def test_create_and_delete_table() -> None:
    config = get_config()
    with SQLiteAdapter.sqlite_adapter_engine(config) as engine:
        with SQLiteAdapter.session_scope(engine) as session:
            delete_test_tables(session)
            session.commit()

            adapter = SQLiteAdapter()

            # DB統計の取得、表示
            db_stats = adapter.diagonosis_db_file(config)
            print("#" * 100)
            print("DB Stats:")
            print(db_stats)
            print("#" * 100)

            # DBファイル作成
            adapter.create_db_file_if_not_exists(config)
            assert os.path.exists(config.DB_PATH)

            # テーブルが存在しないことを確認
            assert "user_data" not in adapter.table_list(session)
            assert "user_data_ex" not in adapter.table_list(session)

            # テーブル作成
            adapter.create_table(session, UserDataSchema)
            adapter.create_table(session, UserDataExSchema)
            session.commit()

            # テーブルが存在することを確認
            assert "user_data" in adapter.table_list(session)
            assert "user_data_ex" in adapter.table_list(session)

            # 統計取得
            stats_user_data = adapter.table_stats(session, UserDataSchema)
            assert stats_user_data.table_name == "user_data"
            assert stats_user_data.row_count == 0
            assert stats_user_data.columns == ["id", "name", "email"]
            assert stats_user_data.column_types == ["VARCHAR(256)", "VARCHAR(256)", "VARCHAR"]
            assert stats_user_data.column_sizes == [0, 0, 0]
            print("#" * 100)
            print(stats_user_data)

            # テーブル削除
            adapter.delete_table(session, UserDataSchema)
            adapter.delete_table(session, UserDataExSchema)
            session.commit()

            # テーブルが存在しないことを確認
            assert "user_data" not in adapter.table_list(session)
            assert "user_data_ex" not in adapter.table_list(session)

            # DBファイル削除
            adapter.delete_db_file_if_exists(config)
            assert not os.path.exists(config.DB_PATH)

"""
文字列長オーバーのテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_adapter_test.py::test_over_size_string_convert
"""
def test_over_size_string_convert() -> None:
    user = UserData(id="user1", name="Alice" + "#" * 300, email="alice@example.com")
    user_record: UserDataSchema = UserDataSchema(**asdict(user))

"""
レコードを１件追加、取得のテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_adapter_test.py::test_insert_record_and_get_record
"""
def test_insert_record_and_get_record() -> None:
    config = get_config()
    with SQLiteAdapter.sqlite_adapter_engine(config) as engine:
        with SQLiteAdapter.session_scope(engine) as session:
            delete_test_tables(session)
            session.commit()

            adapter = SQLiteAdapter()

            # DBファイル作成
            adapter.create_db_file_if_not_exists(config)
            assert os.path.exists(config.DB_PATH)

            # テーブル作成
            adapter.create_table(session, UserDataSchema)
            session.commit()

            # レコード追加
            user = UserData(id="user1", name="Alice", email="alice@example.com")
            user_record: UserDataSchema = UserDataSchema(**asdict(user))
            adapter.insert_record(session, user_record)
            session.commit()

            # レコード取得
            retrieved_record = adapter.get_record_by_pk(session, UserDataSchema, ("user1",))
            assert retrieved_record is not None
            assert retrieved_record.id == "user1"
            assert retrieved_record.name == "Alice"
            assert retrieved_record.email == "alice@example.com"
            print("#" * 100)
            print("Retrieved Record:")
            print(retrieved_record)
            print("#" * 100)