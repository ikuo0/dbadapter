from dataclasses import dataclass

import boto3
from boto3.resources.base import ServiceResource
from botocore.client import BaseClient
from mypy_boto3_dynamodb import DynamoDBServiceResource
from mypy_boto3_dynamodb.client import DynamoDBClient
from mypy_boto3_dynamodb.service_resource import Table

from src.aws.aws import AWSCredential, AWSResourceEndPoint
from src.dynamodb_adapter import dynamodb_adapter

# Windowsホストの場合は host.docker.internal 又は ホストのIPアドレスを指定
LOCAL_ENDPOINT = "http://192.168.10.153:8000"

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_get_session
"""
def test_get_session():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key=None,
        aws_access_key_id=None,
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    assert isinstance(session, boto3.Session)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_get_resource
"""
def test_get_resource():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key=None,
        aws_access_key_id=None,
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    resource = dynamodb_adapter.DynamoDBAdapter.get_resource(session, end_point)
    assert isinstance(resource, ServiceResource)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_get_client
"""
def test_get_client():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key=None,
        aws_access_key_id=None,
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    client = dynamodb_adapter.DynamoDBAdapter.get_client(session, end_point)
    assert isinstance(client, BaseClient)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_create_and_delete_table

ローカルエンドポイントの場合に aws_secret_access_key と aws_access_key_id にダミー値を設定する必要があります
"""
def test_create_and_delete_table():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )

    # Create table
    create_response = dynamodb_adapter.DynamoDBAdapter.create_table(session, end_point, table_schema)
    assert create_response['TableDescription']['TableName'] == "TestTable"

    # Delete table
    delete_response = dynamodb_adapter.DynamoDBAdapter.delete_table(session, end_point, table_schema)
    assert delete_response['TableDescription']['TableName'] == "TestTable"

def _delete_and_create_table_for_test(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: dynamodb_adapter.DynamoDBTableSchema):
    client = dynamodb_adapter.DynamoDBAdapter.get_client(session, end_point)
    tables = client.list_tables()
    exists_table: bool = table_schema.table_name in tables["TableNames"]
    if exists_table:
        dynamodb_adapter.DynamoDBAdapter.delete_table(session, end_point, table_schema)
    dynamodb_adapter.DynamoDBAdapter.create_table(session, end_point, table_schema)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_put_and_get_item
"""
def test_put_and_get_item():
    @dataclass
    class TestItem:
        id: str
        name: str
        age: int

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestItemTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )

    _delete_and_create_table_for_test(session, end_point, table_schema)

    # Put item
    item = TestItem(id="item1", name="Test Name", age=30)
    dynamodb_adapter.DynamoDBAdapter.put_item(session, end_point, table_schema, item)

    # Get item
    key_dict = {"id": "item1"}
    retrieved_item = dynamodb_adapter.DynamoDBAdapter.get_item(session, end_point, table_schema, key_dict)
    assert retrieved_item is not None
    assert retrieved_item["id"] == "item1"
    assert retrieved_item["name"] == "Test Name"
    assert retrieved_item["age"] == 30
    print("#" * 100)
    print(retrieved_item)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_put_item_list
"""
def test_put_item_list():
    @dataclass
    class TestItem:
        id: str
        name: str
        age: int

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestItemListTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )

    _delete_and_create_table_for_test(session, end_point, table_schema)

    # Put item list
    item_list = [
        TestItem(id="item1", name="Name1", age=25),
        TestItem(id="item2", name="Name2", age=30),
        TestItem(id="item3", name="Name3", age=35),
    ]
    dynamodb_adapter.DynamoDBAdapter.put_item_list(session, end_point, table_schema, item_list)

    # Get and verify items
    for item in item_list:
        key_dict = {"id": item.id}
        retrieved_item = dynamodb_adapter.DynamoDBAdapter.get_item(session, end_point, table_schema, key_dict)
        assert retrieved_item is not None
        assert retrieved_item["id"] == item.id
        assert retrieved_item["name"] == item.name
        assert retrieved_item["age"] == item.age
        print("#" * 100)
        print(retrieved_item)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_put_and_get_item_with_sk
"""
def test_put_and_get_item_with_sk():
    @dataclass
    class TestItem:
        pk_id: str
        sk_date: str
        name: str

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestItemWithSKTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="pk_id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=dynamodb_adapter.DynamoDBKeySchema(name="sk_date", key_type=dynamodb_adapter.DynamoDBKeyType.RANGE, value_type="S"),
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )
    _delete_and_create_table_for_test(session, end_point, table_schema)
    # Put item
    item = TestItem(pk_id="user1", sk_date="2023-01-01", name="Test User")
    dynamodb_adapter.DynamoDBAdapter.put_item(session, end_point, table_schema, item)
    # Get item
    key_dict = {"pk_id": "user1", "sk_date": "2023-01-01"}
    retrieved_item = dynamodb_adapter.DynamoDBAdapter.get_item(session, end_point, table_schema, key_dict)
    assert retrieved_item is not None
    assert retrieved_item["pk_id"] == "user1"
    assert retrieved_item["sk_date"] == "2023-01-01"
    assert retrieved_item["name"] == "Test User"
    print("#" * 100)
    print(retrieved_item)


"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_scan
"""
def test_scan():
    @dataclass
    class TestItem:
        id: str
        name: str
        age: int

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestScanTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )
    _delete_and_create_table_for_test(session, end_point, table_schema)
    # Put item list
    item_list = [
        TestItem(id="item1", name="Name1", age=25),
        TestItem(id="item2", name="Name2", age=30),
        TestItem(id="item3", name="Name3", age=35),
    ]
    dynamodb_adapter.DynamoDBAdapter.put_item_list(session, end_point, table_schema, item_list)
    # Scan table
    page_result = dynamodb_adapter.DynamoDBAdapter.scan(session, end_point, table_schema)
    scanned_items = page_result.items
    assert len(scanned_items) == len(item_list)
    for item in scanned_items:
        print("#" * 100)
        print(item)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_scan_and_condition
"""
def test_scan_and_condition():
    @dataclass
    class TestItem:
        id: str
        name: str
        age: int

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestScanConditionTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )
    _delete_and_create_table_for_test(session, end_point, table_schema)
    # Put item list
    item_list = [
        TestItem(id="item1", name="Name1", age=25),
        TestItem(id="item2", name="Name2", age=30),
        TestItem(id="item3", name="Name3", age=35),
    ]
    dynamodb_adapter.DynamoDBAdapter.put_item_list(session, end_point, table_schema, item_list)
    # Scan table with condition (age >= 30)
    from boto3.dynamodb.conditions import Attr
    condition = Attr('age').gte(30)
    page_result = dynamodb_adapter.DynamoDBAdapter.scan(session, end_point, table_schema, filter_expression=condition)
    scanned_items = page_result.items
    assert len(scanned_items) == 2
    for item in scanned_items:
        print("#" * 100)
        print(item)

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_adapter_test.py::test_query
"""
def test_query():
    @dataclass
    class TestItem:
        pk_id: str
        sk_date: str
        name: str

    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    session = dynamodb_adapter.DynamoDBAdapter.get_session(credential)
    end_point = AWSResourceEndPoint(region_name="us-west-2", endpoint_url=LOCAL_ENDPOINT)
    table_schema = dynamodb_adapter.DynamoDBTableSchema(
        table_name="TestQueryTable",
        pk=dynamodb_adapter.DynamoDBKeySchema(name="pk_id", key_type=dynamodb_adapter.DynamoDBKeyType.HASH, value_type="S"),
        sk=dynamodb_adapter.DynamoDBKeySchema(name="sk_date", key_type=dynamodb_adapter.DynamoDBKeyType.RANGE, value_type="S"),
        capacity_config=dynamodb_adapter.generate_capacity_config(dynamodb_adapter.BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )
    _delete_and_create_table_for_test(session, end_point, table_schema)
    # Put item list
    item_list = [
        TestItem(pk_id="user1", sk_date="2023-01-01", name="User One - Day 1"),
        TestItem(pk_id="user1", sk_date="2023-01-02", name="User One - Day 2"),
        TestItem(pk_id="user2", sk_date="2023-01-01", name="User Two - Day 1"),
    ]
    dynamodb_adapter.DynamoDBAdapter.put_item_list(session, end_point, table_schema, item_list)
    # Query items for pk_id = "user1"
    from boto3.dynamodb.conditions import Key
    key_condition = Key('pk_id').eq("user1")
    page_result = dynamodb_adapter.DynamoDBAdapter.query(session, end_point, table_schema, key_condition_expression=key_condition)
    queried_items = page_result.items
    assert len(queried_items) == 2
    for item in queried_items:
        print("#" * 100)
        print(item)
