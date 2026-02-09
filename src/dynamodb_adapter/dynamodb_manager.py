from src.dynamodb_adapter.dynamodb_adapter import (
    DataclassInstance,
    DynamoDBAdapter,
    DynamoDBTableSchema,
    DynamoDBPageResult
)
from src.aws.aws import AWSCredential, AWSResourceEndPoint
from typing import Any, Dict, Optional

"""
DynamoDB 操作用マネージャークラス
１クラス：１テーブルの想定
リレーション等を考慮しなくて良いのでDynamoDBの場合は１クラス：１テーブル設計で充分
"""
class DynamoDBTableManager:
    def __init__(
            self,
            credential: AWSCredential,
            endpoint: AWSResourceEndPoint,
            table_schema: DynamoDBTableSchema
        ):
        self.endpoint = endpoint
        self.table_schema = table_schema
        self.session = DynamoDBAdapter.get_session(credential)

    def create_table(self):
        return DynamoDBAdapter.create_table(self.session, self.endpoint, self.table_schema)

    def exists_table(self) -> bool:
        return DynamoDBAdapter.exists_table(self.session, self.endpoint, self.table_schema.table_name)

    def delete_table(self):
        return DynamoDBAdapter.delete_table(self.session, self.endpoint, self.table_schema)

    def delete_if_exists_table(self):
        if self.exists_table():
            self.delete_table()

    def ensure_table(self):
        if not self.exists_table():
            self.create_table()

    def put_item(self, item: DataclassInstance):
        return DynamoDBAdapter.put_item(self.session, self.endpoint, self.table_schema, item)

    def put_item_list(self, items: list[DataclassInstance]):
        return DynamoDBAdapter.put_item_list(self.session, self.endpoint, self.table_schema, items)

    def get_item(self, key_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return DynamoDBAdapter.get_item(self.session, self.endpoint, self.table_schema, key_dict)

    def delete_item(self, key_dict: Dict[str, Any]):
        return DynamoDBAdapter.delete_item(self.session, self.endpoint, self.table_schema, key_dict)

    def scan(self, filter_expression: Any = None, limit: int | None = None, next_token: Any = None) -> DynamoDBPageResult:
        return DynamoDBAdapter.scan(self.session, self.endpoint, self.table_schema, filter_expression, limit, next_token)

    def query(self, key_condition_expression: Any, filter_expression: Any = None, limit: int | None = None, next_token: Any = None) -> DynamoDBPageResult:
        return DynamoDBAdapter.query(self.session, self.endpoint, self.table_schema, key_condition_expression, filter_expression, limit, next_token)

class DynamoDBManager:
    def __init__(
            self,
            credential: AWSCredential,
            endpoint: AWSResourceEndPoint
        ):
        self.credential = credential
        self.endpoint = endpoint
        self.session = DynamoDBAdapter.get_session(credential)

    def manager(self, table_schema: DynamoDBTableSchema) -> DynamoDBTableManager:
        return DynamoDBTableManager(
            credential=self.credential,
            endpoint=self.endpoint,
            table_schema=table_schema
        )

    def table_list(self) -> list[str]:
        return DynamoDBAdapter.table_list(self.session, self.endpoint)
