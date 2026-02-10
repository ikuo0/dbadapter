from src.sqlite_adapter.sqlite_adapter import SQLiteAdapter, SQLiteConfig, SQLiteTableSchema
import os
from contextlib import contextmanager
from sqlalchemy import inspect, Table
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from typing import Iterator, Type, cast
from dataclasses import dataclass, asdict, field
from typing import Any, Optional, Union, TypeVar
from enum import Enum

class FieldType(Enum):
    UNKNOWN = "unknown"
    # STRING = "string"
    TEXT = "text"
    INTEGER = "integer"
    REAL = "real"
    # FLOAT = "float"
    BOOLEAN = "boolean"
    BLOB = "blob"

FieldTypeToPythonType = {
    # FieldType.STRING: str, --- STRINGはTEXTに統一 ---
    FieldType.TEXT: str,
    FieldType.INTEGER: int,
    FieldType.REAL: float,
    # FieldType.FLOAT: float, REALと同じ
    FieldType.BOOLEAN: bool,
    FieldType.BLOB: bytes,
}

@dataclass(frozen=True)
class CommonOptions:
    type: FieldType = FieldType.UNKNOWN
    nullable: bool = True
    pk: bool = False
    sk: bool = False

@dataclass(frozen=True)
class TextOptions(CommonOptions):
    type: FieldType = FieldType.TEXT
    allow_empty: bool = True
    max_length: int = 256
    # max_bytes: Optional[int] = None   # 必要なら TEXTでもバイト制限できる

@dataclass(frozen=True)
class BlobOptions(CommonOptions):
    type: FieldType = FieldType.BLOB
    allow_empty: bool = True
    max_bytes: int = 1024 * 1024      # 1MB

@dataclass(frozen=True)
class IntegerOptions(CommonOptions):
    type: FieldType = FieldType.INTEGER
    pass

@dataclass(frozen=True)
class RealOptions(CommonOptions):
    type: FieldType = FieldType.REAL

@dataclass(frozen=True)
class BoolOptions(CommonOptions):
    type: FieldType = FieldType.BOOLEAN

TypeValidationOptions = TypeVar("TypeValidationOptions", CommonOptions, TextOptions, BlobOptions, IntegerOptions, RealOptions)


@dataclass
class ErrorItem:
    is_error: bool = False
    message: str = ""

@dataclass
class ValidationError:
    field_name: str = ""
    skip_due_to_null: bool = False
    is_error: bool = False
    error_count: int = 0
    errors: list[ErrorItem] = field(default_factory=list)


def validation_meta(validation_option: CommonOptions) -> dict[str, Any]:
    return {"validation_option": validation_option}

"""
バリデーションの例（SQLiteAdapterの実装には直接関係ないが、スキーマ定義のmetadataを活用する例として）
dataclass デコレータを使って、フィールドのメタデータにバリデーションルールを定義し、validation関数でそれを参照してバリデーションを行う。

クラス作成例:
@dataclass
class UserData:
    id: str = field(metadata=validation_meta(pk=True, type="string", max_length=256)) # pk
    name: str = field(metadata=validation_meta(type="string", max_length=256))
    email: str = field(metadata=validation_meta(type="string", max_length=256))

"""
def validation_common_options(field_name: str, value: Any, validation_options: CommonOptions) -> ValidationError:
    result = ValidationError(field_name=field_name)
    errors: list[ErrorItem] = []

    # Noneチェック
    if validation_options.nullable and value is None:
        result.skip_due_to_null = True
        return result

    if not validation_options.nullable and value is None:
        errors.append(ErrorItem(
            is_error=True,
            message="Value is required but is None"
        ))
        result.errors.extend(errors)
        result.is_error = True
        result.error_count = len(result.errors)
        return result  # Noneの場合、以降のチェックは無意味なので終了

    # 型チェック
    python_type = FieldTypeToPythonType[validation_options.type]
    if not isinstance(value, python_type):
        errors.append(ErrorItem(
            is_error=True,
            message=f"Type mismatch: expected {python_type.__name__}, got {type(value).__name__}"
        ))
        result.errors.extend(errors)
        result.is_error = True
        result.error_count = len(result.errors)
        return result  # 型が違う場合、以降のチェックは無意味なので終了

    return result

"""
validation_common_options の後に実行することを想定
Noneチェック, 型チェックは済んでいる前提
"""
def validation_text_options(value: Any, validation_options: TextOptions) -> list[ErrorItem]:
    errors: list[ErrorItem] = []

    # 文字列長チェック
    str_value = str(value)
    length = len(str_value)
    if length > validation_options.max_length:
        errors.append(ErrorItem(
            is_error=True,
            message=f"String length {length} exceeds maximum {validation_options.max_length}"
        ))

    # 空文字許容チェック
    if validation_options.pk is True or validation_options.sk is True:
        # 主キー、ソートキーは allow_empty に関係無く空文字不可
        if length == 0:
            errors.append(ErrorItem(
                is_error=True,
                message="Empty string is not allowed for primary key or sort key"
            ))
    else:
        if not validation_options.allow_empty and length == 0:
            errors.append(ErrorItem(
                is_error=True,
                message="Empty string is not allowed"
            ))

    return errors

"""
validation_common_options の後に実行することを想定
Noneチェック, 型チェックは済んでいる前提
"""
def validation_blob_options(value: Any, validation_options: BlobOptions) -> list[ErrorItem]:
    errors: list[ErrorItem] = []

    # バイト長チェック
    bytes_value = bytes(value)
    length = len(bytes_value)
    if length > validation_options.max_bytes:
        errors.append(ErrorItem(
            is_error=True,
            message=f"Blob size {length} exceeds maximum {validation_options.max_bytes}"
        ))

    # 空バイト列許容チェック
    if not validation_options.allow_empty and length == 0:
        errors.append(ErrorItem(
            is_error=True,
            message="Empty blob is not allowed"
        ))

    return errors

"""
validation_common_options の後に実行することを想定
Noneチェック, 型チェックは済んでいる前提
"""
def validation_integer_options(value: Any, validation_options: IntegerOptions) -> list[ErrorItem]:
    errors: list[ErrorItem] = []
    # 整数型の追加チェックは不要
    return errors

"""
validation_common_options の後に実行することを想定
Noneチェック, 型チェックは済んでいる前提
"""
def validation_real_options(value: Any, validation_options: RealOptions) -> list[ErrorItem]:
    errors: list[ErrorItem] = []
    # 浮動小数点型の追加チェックは不要
    return errors

"""
validation_common_options の後に実行することを想定
Noneチェック, 型チェックは済んでいる前提
"""
def validation_bool_options(value: Any, validation_options: BoolOptions) -> list[ErrorItem]:
    errors: list[ErrorItem] = []
    # ブール型の追加チェックは不要
    return errors

def validation_item(validation_options: TypeValidationOptions, field_name: str, value: Any) -> ValidationError:
    # 共通チェック
    result = validation_common_options(field_name, value, validation_options)
    if result.skip_due_to_null:
        return result

    errors: list[ErrorItem] = []
    if isinstance(validation_options, TextOptions):
        errors.extend(validation_text_options(value, validation_options))
    elif isinstance(validation_options, BlobOptions):
        errors.extend(validation_blob_options(value, validation_options))
    elif isinstance(validation_options, IntegerOptions):
        errors.extend(validation_integer_options(value, validation_options))
    elif isinstance(validation_options, RealOptions):
        errors.extend(validation_real_options(value, validation_options))
    elif isinstance(validation_options, BoolOptions):
        errors.extend(validation_bool_options(value, validation_options))
    else:
        errors.append(ErrorItem(
            is_error=True,
            message="Unknown validation options type"
        ))

    result.errors.extend(errors)
    result.is_error = len(result.errors) > 0
    result.error_count = len(result.errors)

    return result

"""
@dataclass デコレータで作成されたクラスインスタンスを引数にして、フィールドのメタデータからバリデーションルールを参照し、バリデーションを行う
"""
def validation(value: Any) -> dict[str, ValidationError]:
    validation_errors: dict[str, ValidationError] = {}
    # 項目ループ、キー、値、メタデータを取得
    for field_name, field_value in value.__dataclass_fields__.items():
        field_meta = field_value.metadata
        field_actual_value = getattr(value, field_name)

        validation_option = field_meta.get("validation_option")
        if validation_option is None:
            continue  # バリデーションオプションが無い場合はスキップ

        validation_error = validation_item(validation_option, field_name, field_actual_value)
        validation_errors[field_name] = validation_error
    return validation_errors

def is_error(validation_errors: dict[str, ValidationError]) -> bool:
    for ve in validation_errors.values():
        if ve.is_error:
            return True
    return False

def error_count(validation_errors: dict[str, ValidationError]) -> int:
    count = 0
    for ve in validation_errors.values():
        count += ve.error_count
    return count

def dump_error(validation_error: ValidationError) -> str:
    lines = []
    lines.append(f"Field: {validation_error.field_name}")
    lines.append(f"Is Error: {validation_error.is_error}")
    lines.append(f"Error Count: {validation_error.error_count}")
    for error in validation_error.errors:
        lines.append(f"{validation_error.field_name}  - {error.message}")
    return "\n".join(lines)

def dump_errors(validation_errors: dict[str, ValidationError]) -> str:
    lines = []
    for ve in validation_errors.values():
        lines.append(dump_error(ve))
    return "\n".join(lines)
