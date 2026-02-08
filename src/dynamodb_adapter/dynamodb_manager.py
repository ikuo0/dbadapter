from src.dynamodb_adapter.dynamodb_adapter import (
    DataclassInstance,
    DynamoDBAdapter,
    DynamoDBTableSchema,
)
from src.aws.aws import AWSCredential, AWSResourceEndPoint
from typing import Any, Dict, Optional


class DynamoDBManager:
    def __init__(
            self,
            credential: AWSCredential,
            endpoint: AWSResourceEndPoint
        ):
        self.endpoint = endpoint
        self.session = DynamoDBAdapter.get_session(credential)
        self.resource = DynamoDBAdapter.get_resource(self.session, endpoint)
        self.client = DynamoDBAdapter.get_client(self.session, endpoint)

    def create_table(self, table_schema: DynamoDBTableSchema):
        return DynamoDBAdapter.create_table(self.session, self.endpoint, table_schema)

    def delete_table(self, table_schema: DynamoDBTableSchema):
        return DynamoDBAdapter.delete_table(self.session, self.endpoint, table_schema)

    def put_item(self, table_schema: DynamoDBTableSchema, item: DataclassInstance):
        return DynamoDBAdapter.put_item(self.session, self.endpoint, table_schema, item)

    def get_item(self, table_schema: DynamoDBTableSchema, key_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return DynamoDBAdapter.get_item(self.session, self.endpoint, table_schema, key_dict)

