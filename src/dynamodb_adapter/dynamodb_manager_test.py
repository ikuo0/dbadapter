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
    table_list = ddb_manager.table_list()
    for table_name in table_list:
        table_schema = DynamoDBTableSchema(
            table_name=table_name,
            pk=DynamoDBKeySchema(name="id", key_type=DynamoDBKeyType.HASH, value_type="S") # ダミー
        )
        table_manager = ddb_manager.manager(table_schema)
        table_manager.delete_table()

"""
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
    user_data_manager.delete_table()
    user_data_ex_manager.delete_table()
