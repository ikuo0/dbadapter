import pytest
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Type, Union

from src.sqlite_adapter.sqlite_adapter import (SQLiteAdapter, SQLiteConfig,
                                               SQLiteTableSchema)
from src.sqlite_adapter.sqlite_schema_validation import (BlobOptions,
                                                         BoolOptions,
                                                         FieldType,
                                                         IntegerOptions,
                                                         RealOptions,
                                                         TextOptions,
                                                         validation_meta,
                                                         validation,
                                                         dump_errors)


# @dataclass
# class ValidationTestClass:
#     id: str = field(
#         metadata=validation_meta(TextOptions(pk=True, max_length=128))
#     )
#     data: bytes = field(
#         metadata=validation_meta(BlobOptions(max_bytes=2048))
#     )
#     count: int = field(
#         metadata=validation_meta(IntegerOptions())
#     )
#     ratio: float = field(
#         metadata=validation_meta(RealOptions())
#     )
#     flag: bool = field(metadata=validation_meta(BoolOptions()))


"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_common_options_nullable_false
"""
def test_common_options_nullable_false():
    @dataclass
    class NullAbleFalse:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True, nullable=False, allow_empty=True))
        )

    # nullable = False and value is not None -> OK
    case1 = NullAbleFalse(id="123")
    validation_errors = validation(case1)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # nullable = False and value is None -> NG
    case2 = NullAbleFalse(id=None)  # type: ignore
    validation_errors = validation(case2)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Value is required but is None"

    # allow_empty に関係なく pk、sk の空文字はNG
    case3 = NullAbleFalse(id="")  # type: ignore
    validation_errors = validation(case3)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Empty string is not allowed for primary key or sort key"


"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_common_options_nullable_true
"""
def test_common_options_nullable_true():
    @dataclass
    class NullAbleTrue:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True, nullable=True, allow_empty=True))
        )
    # nullable = True and value is not None -> OK
    case1 = NullAbleTrue(id="123")
    validation_errors = validation(case1)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # nullable = True and value is None -> OK (skip other validations)
    case2 = NullAbleTrue(id=None)  # type: ignore
    validation_errors = validation(case2)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False
    assert validation_error.skip_due_to_null is True

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_text_options_allow_empty
"""
def test_text_options_allow_empty():
    @dataclass
    class NullAbleFalse:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True, nullable=False, allow_empty=True))
        )
        text_allow_empty: str = field(
            metadata=validation_meta(TextOptions(nullable=False, allow_empty=True))
        )
        text_not_allow_empty: str = field(
            metadata=validation_meta(TextOptions(nullable=False, allow_empty=False))
        )
    # allow_empty = True and value is not empty -> OK
    case1 = NullAbleFalse(id="123", text_allow_empty="hoge", text_not_allow_empty="piyo")  # type: ignore
    validation_errors = validation(case1)
    validation_error = validation_errors["text_not_allow_empty"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # allow_empty = True and value is empty -> OK
    case2 = NullAbleFalse(id="123", text_allow_empty="", text_not_allow_empty="piyo")  # type: ignore
    validation_errors = validation(case2)
    validation_error = validation_errors["text_not_allow_empty"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # allow_empty = False and value is empty -> NG
    case3 = NullAbleFalse(id="123", text_allow_empty="hoge", text_not_allow_empty="")  # type: ignore
    validation_errors = validation(case3)
    validation_error = validation_errors["text_not_allow_empty"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Empty string is not allowed"

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_text_options_max_length
"""
def test_text_options_max_length():
    @dataclass
    class TextMaxLength:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True, max_length=5))
        )
    # length <= max_length -> OK
    case1 = TextMaxLength(id="12345")
    validation_errors = validation(case1)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # length > max_length -> NG
    case2 = TextMaxLength(id="123456")
    validation_errors = validation(case2)
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "String length 6 exceeds maximum 5"

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_blob_options_allow_empty
"""
def test_blob_options_allow_empty():
    @dataclass
    class BlobAllowEmpty:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True))
        )
        blob_allow_empty: bytes = field(
            metadata=validation_meta(BlobOptions(allow_empty=True))
        )
        blob_not_allow_empty: bytes = field(
            metadata=validation_meta(BlobOptions(allow_empty=False))
        )
    # allow_empty = True and value is not empty -> OK
    case1 = BlobAllowEmpty(id="123", blob_allow_empty=b"hoge", blob_not_allow_empty=b"piyo")  # type: ignore
    validation_errors = validation(case1)
    validation_error = validation_errors["blob_not_allow_empty"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # allow_empty = True and value is empty -> OK
    case2 = BlobAllowEmpty(id="123", blob_allow_empty=b"", blob_not_allow_empty=b"piyo")  # type: ignore
    validation_errors = validation(case2)
    validation_error = validation_errors["blob_not_allow_empty"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # allow_empty = False and value is empty -> NG
    case3 = BlobAllowEmpty(id="123", blob_allow_empty=b"hoge", blob_not_allow_empty=b"")  # type: ignore
    validation_errors = validation(case3)
    validation_error = validation_errors["blob_not_allow_empty"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Empty blob is not allowed"

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_blob_options_max_length
"""
def test_blob_options_max_length():
    @dataclass
    class BlobMaxLength:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True))
        )
        data: bytes = field(
            metadata=validation_meta(BlobOptions(max_bytes=5))
        )
    # length <= max_bytes -> OK
    case1 = BlobMaxLength(id="123", data=b"12345")
    validation_errors = validation(case1)
    validation_error = validation_errors["data"]
    assert len(validation_error.errors) == 0
    assert validation_error.is_error is False

    # length > max_bytes -> NG
    case2 = BlobMaxLength(id="123", data=b"123456")
    validation_errors = validation(case2)
    validation_error = validation_errors["data"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Blob size 6 exceeds maximum 5"

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/sqlite_adapter/sqlite_schema_validation_test.py::test_options_type_mismatch
"""
def test_options_type_mismatch():
    @dataclass
    class TypeMismatch:
        id: str = field(
            metadata=validation_meta(TextOptions(pk=True))
        )
        flag: bool = field(
            metadata=validation_meta(BoolOptions())
        )
        count: int = field(
            metadata=validation_meta(IntegerOptions())
        )
        real_number: float = field(
            metadata=validation_meta(RealOptions())
        )
    # type match -> OK
    case1 = TypeMismatch(id="123", flag=True, count=10, real_number=3.14)
    validation_errors = validation(case1)
    for field_name in ["id", "flag", "count", "real_number"]:
        validation_error = validation_errors[field_name]
        assert len(validation_error.errors) == 0
        assert validation_error.is_error is False

    # type mismatch -> NG
    case2 = TypeMismatch(id=123, flag="true", count="ten", real_number="pi")  # type: ignore
    validation_errors = validation(case2)
    # id
    validation_error = validation_errors["id"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Type mismatch: expected str, got int"
    # flag
    validation_error = validation_errors["flag"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Type mismatch: expected bool, got str"
    # count
    validation_error = validation_errors["count"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Type mismatch: expected int, got str"
    # real_number
    validation_error = validation_errors["real_number"]
    assert len(validation_error.errors) == 1
    assert validation_error.is_error is True
    assert validation_error.errors[0].message == "Type mismatch: expected float, got str"

    dump_string = dump_errors(validation_errors)
    print("#" * 100)
    print("Dumped Errors:\n", dump_string)
