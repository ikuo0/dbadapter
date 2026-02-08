import sys
from dataclasses import asdict

from mypy_boto3_dynamodb import DynamoDBServiceResource
from mypy_boto3_dynamodb.client import DynamoDBClient

from src.dynamodb_adapter.dynamodb_adapter import DynamoDBAdapter
from src.sample.test1 import UserData
from src.sample.test1_schemas import Schemas

# LOCAL_ENDPOINT = "http://host.docker.internal:8000"
LOCAL_ENDPOINT = "http://192.168.10.153:8000"


def get_client() -> DynamoDBClient:
    client = DynamoDBAdapter.get_client(
        aws_profile=None,
        region_name="us-west-2",
        aws_secret_access_key=None,
        aws_access_key_id=None,
        endpoint_url=LOCAL_ENDPOINT
    )
    print("endpoint =", client.meta.endpoint_url)
    return client

def get_resource() -> DynamoDBServiceResource:
    resource = DynamoDBAdapter.get_resource(
        aws_profile=None,
        region_name="us-west-2",
        aws_secret_access_key=None,
        aws_access_key_id=None,
        endpoint_url=LOCAL_ENDPOINT
    )
    print("endpoint =", resource.meta.client.meta.endpoint_url)
    return resource

def execute_delete_table():
    table_schema = Schemas[UserData]
    client = get_client()
    tables = client.list_tables()
    exists_table: bool = table_schema.table_name in tables["TableNames"]
    if exists_table:
        DynamoDBAdapter.delete_table(client, table_schema)
        print(f"Table {table_schema.table_name} deleted.")
    else:
        print(f"Table {table_schema.table_name} does not exist, skipping deletion.")
    return

def execute_create_table():
    table_schema = Schemas[UserData]
    client = get_client()
    DynamoDBAdapter.create_table(client, table_schema)
    print(f"Table {table_schema.table_name} created.")
    exists_table = client.list_tables()["TableNames"]
    print(f"Existing tables: {exists_table}")
    return

def execute_put_item1():
    user_data = UserData(
        id="user1",
        name="Alice",
        email="a@a.com",
        phone1="123-456-7890"
    )
    
    table_schema = Schemas[UserData]
    resource = get_resource()
    DynamoDBAdapter.put_item(resource, table_schema, user_data)
    print(f"Item inserted: {user_data}")
    get_data = DynamoDBAdapter.get_item(resource, table_schema, {'id': 'user1'})
    print(f"Item retrieved: {get_data}")
    return

def print_title(title: str):
    print("\n" + "=" * 20)
    print(title)
    print("=" * 20)

def print_footer():
    print("#" * 10 + " END " + "#" * 10 + "\n")

def main():
    print_title("Delete Table Test")
    execute_delete_table()
    print_footer()

    print_title("Create Table Test")
    execute_create_table()
    print_footer()

    print_title("Put Item Test")
    execute_put_item1()
    print_footer()

    return

if __name__ == "__main__":
    main()

"""
export PYTHONPATH=/workspaces/pj0020_ddb_adapter
# ダミーのAWS_ACCESS_KEY_IDとAWS_SECRET_ACCESS_KEYを設定
export AWS_ACCESS_KEY_ID=dummy_key_id
export AWS_SECRET_ACCESS_KEY=dummy_secret_key

python src/sample/test1_execute.py
"""