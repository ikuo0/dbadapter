from src.dynamodb_adapter.dynamodb_manager import DynamoDBManager, DynamoDBTableManager, DynamoDBTableSchema
from src.dynamodb_adapter.dynamodb_adapter import DynamoDBKeySchema, CapacityConfig, DynamoDBKeyType, BillingMode, generate_capacity_config
from src.aws.aws import AWSCredential, AWSResourceEndPoint
from dataclasses import dataclass, asdict

# Windowsホストの場合は host.docker.internal 又は ホストのIPアドレスを指定
LOCAL_ENDPOINT = "http://192.168.10.153:8000"

@dataclass
class UserData:
    id: str # pk
    name: str
    email: str
    phone1: str

@dataclass
class UserDataEx:
    id: str # pk
    unixtime: int # sk
    name: str
    email: str
    phone1: str

Schemas = {
    UserData: DynamoDBTableSchema(
        table_name="UserData",
        pk=DynamoDBKeySchema(name="id", key_type=DynamoDBKeyType.HASH, value_type="S"),
        sk=None,
        capacity_config=generate_capacity_config(BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    ),
    UserDataEx: DynamoDBTableSchema(
        table_name="UserDataEx",
        pk=DynamoDBKeySchema(name="id", key_type=DynamoDBKeyType.HASH, value_type="S"),
        sk=DynamoDBKeySchema(name="unixtime", key_type=DynamoDBKeyType.RANGE, value_type="N"),
        capacity_config=generate_capacity_config(BillingMode.BILLING_MODE_PAY_PER_REQUEST)
    )
}


def get_dynamodb_manager(credential: AWSCredential, endpoint: AWSResourceEndPoint, data_class: type) -> DynamoDBManager:
    return DynamoDBManager(credential, endpoint)

def create_user_data_manager(ddb_manager: DynamoDBManager) -> DynamoDBTableManager:
    return ddb_manager.manager(Schemas[UserData])

def create_user_data_ex_manager(ddb_manager: DynamoDBManager) -> DynamoDBTableManager:
    return ddb_manager.manager(Schemas[UserDataEx])

def generate_user_data(id: str, name: str, email: str, phone1: str) -> UserData:
    return UserData(
        id=id,
        name=name,
        email=email,
        phone1=phone1
    )

def generate_user_data_ex(id: str, unixtime: int, name: str, email: str, phone1: str) -> UserDataEx:
    return UserDataEx(
        id=id,
        unixtime=unixtime,
        name=name,
        email=email,
        phone1=phone1
    )

def delete_all_tables(ddb_manager: DynamoDBManager):
    for class_type in Schemas:
        table_schema = Schemas[class_type]
        table_manager = ddb_manager.manager(table_schema)
        table_manager.delete_if_exists_table()

"""
テーブル作成と削除のテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_manager_test.py::test_create_and_delete_table
"""
def test_create_and_delete_table():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    endpoint = AWSResourceEndPoint(
        region_name="us-west-2",
        endpoint_url=LOCAL_ENDPOINT
    )
    ddb_manager = get_dynamodb_manager(credential, endpoint, UserData)
    user_data_manager = create_user_data_manager(ddb_manager)
    user_data_ex_manager = create_user_data_ex_manager(ddb_manager)

    # Clean up existing tables
    delete_all_tables(ddb_manager)

    # Create tables
    user_data_manager.create_table()
    user_data_ex_manager.create_table()

    # scan tables
    table_list = ddb_manager.table_list()
    assert "UserData" in table_list
    assert "UserDataEx" in table_list

    # Delete tables
    user_data_manager.delete_if_exists_table()
    user_data_ex_manager.delete_if_exists_table()

"""
データを１つ登録して取得、削除のテスト
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_manager_test.py::test_put_get_delete_item
"""
def test_put_get_delete_item():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    endpoint = AWSResourceEndPoint(
        region_name="us-west-2",
        endpoint_url=LOCAL_ENDPOINT
    )
    ddb_manager = get_dynamodb_manager(credential, endpoint, UserData)
    user_data_manager = create_user_data_manager(ddb_manager)
    # Clean up existing tables
    delete_all_tables(ddb_manager)
    # Create table
    user_data_manager.ensure_table()
    # Put item
    user = generate_user_data("user001", "Taro Yamada", "taro@example.com", "123-456-7890")
    user_data_manager.put_item(user)
    # Get item
    key_dict = {"id": "user001"}
    retrieved_item = user_data_manager.get_item(key_dict)
    assert retrieved_item is not None
    assert retrieved_item["name"] == "Taro Yamada"
    assert retrieved_item["email"] == "taro@example.com"
    assert retrieved_item["phone1"] == "123-456-7890"
    # Delete item
    user_data_manager.delete_item(key_dict)
    deleted_item = user_data_manager.get_item(key_dict)
    assert deleted_item is None
    # Clean up
    user_data_manager.delete_if_exists_table()

"""
データを１つ登録して取得、削除のテスト、PK, SK 有り版
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
pytest -s -vv src/dynamodb_adapter/dynamodb_manager_test.py::test_put_get_delete_item_with_sk
"""
def test_put_get_delete_item_with_sk():
    credential = AWSCredential(
        aws_profile=None,
        aws_secret_access_key="dummySecretAccessKey",
        aws_access_key_id="dummyAccessKeyId",
    )
    endpoint = AWSResourceEndPoint(
        region_name="us-west-2",
        endpoint_url=LOCAL_ENDPOINT
    )
    ddb_manager = get_dynamodb_manager(credential, endpoint, UserDataEx)
    user_data_ex_manager = create_user_data_ex_manager(ddb_manager)

    # Clean up existing tables
    delete_all_tables(ddb_manager)

    # Create table
    user_data_ex_manager.ensure_table()

    # Put item
    user_ex = generate_user_data_ex("user001", 1625079600, "Taro Yamada", "taro@example.com", "123-456-7890")
    user_data_ex_manager.put_item(user_ex)

    # Get item
    key_dict = {"id": "user001", "unixtime": 1625079600}
    retrieved_item = user_data_ex_manager.get_item(key_dict)
    assert retrieved_item is not None
    assert retrieved_item["name"] == "Taro Yamada"
    assert retrieved_item["email"] == "taro@example.com"
    assert retrieved_item["phone1"] == "123-456-7890"

    # Delete item
    user_data_ex_manager.delete_item(key_dict)
    deleted_item = user_data_ex_manager.get_item(key_dict)
    assert deleted_item is None

    # Clean up
    user_data_ex_manager.delete_if_exists_table()
