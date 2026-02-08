from typing import Dict, Type

from src.dynamodb_adapter.dynamodb_adapter import (BillingMode,
                                                   DynamoDBKeySchema,
                                                   DynamoDBKeyType,
                                                   DynamoDBTableSchema,
                                                   generate_capacity_config)
from src.sample.test1 import UserData

UserDataTableSchema = DynamoDBTableSchema(
    table_name="UserData",
    pk=DynamoDBKeySchema(name="id", key_type=DynamoDBKeyType.HASH, value_type="S"),
    sk=None,
    capacity_config=generate_capacity_config(BillingMode.BILLING_MODE_PAY_PER_REQUEST)
)

Schemas: Dict[Type[object], DynamoDBTableSchema] = {
    UserData: UserDataTableSchema
}
