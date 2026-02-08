import boto3
from decimal import Decimal
from datetime import datetime
from mypy_boto3_dynamodb.client import DynamoDBClient
from mypy_boto3_dynamodb import DynamoDBServiceResource
from mypy_boto3_dynamodb.service_resource import Table
from typing import Dict, Any, Optional, Literal
from dataclasses import dataclass, is_dataclass, asdict
from typing import Any, ClassVar, Protocol
from enum import Enum


class BillingMode(Enum):
    BILLING_MODE_PROVISIONED = "PROVISIONED"
    BILLING_MODE_PAY_PER_REQUEST = "PAY_PER_REQUEST"

class DynamoDBKeyType(Enum):
    HASH = "HASH"
    RANGE = "RANGE"

@dataclass
class DynamoDBKeySchema:
    name: str = "pk"
    key_type: DynamoDBKeyType = DynamoDBKeyType.HASH
    value_type: str = "S" # 'S', 'N', 'B'

def generate_provisioned_throughput_parameter(read_capacity: int, write_capacity: int, extensions: dict | None = None) -> Dict[str, int]:
    base_data = {
        "ReadCapacityUnits": read_capacity,
        "WriteCapacityUnits": write_capacity
    }
    if extensions is None:
        extensions = {}
    return {**base_data, **extensions}

def generate_capacity_config(billing_mode: BillingMode, read_capacity: int | None = None, write_capacity: int | None = None, extensions: dict | None = None) -> CapacityConfig:
    if billing_mode == BillingMode.BILLING_MODE_PROVISIONED:
        if read_capacity is None or write_capacity is None:
            raise ValueError("Read and write capacity must be set when billing mode is PROVISIONED")
        provisioned = generate_provisioned_throughput_parameter(read_capacity, write_capacity, extensions)
        return CapacityConfig(mode=billing_mode, provisioned=provisioned)
    else:
        if not read_capacity is None or not write_capacity is None:
            raise ValueError("Read and write capacity should not be set when billing mode is PAY_PER_REQUEST")
        return CapacityConfig(mode=billing_mode)

@dataclass
class CapacityConfig:
    mode: BillingMode = BillingMode.BILLING_MODE_PAY_PER_REQUEST
    provisioned: Optional[Dict[str, int]] = None

@dataclass
class DynamoDBTableSchema:
    table_name: str = ""
    pk: DynamoDBKeySchema = DynamoDBKeySchema()
    sk: Optional[DynamoDBKeySchema] = None  # Optional sort key
    capacity_config: CapacityConfig = CapacityConfig()

class DataclassInstance(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Any]]

class DynamoDBAdapter:
    @staticmethod
    def get_resource(
        aws_profile: str | None,
        region_name: str | None,
        aws_secret_access_key: str | None,
        aws_access_key_id: str | None
    ) -> DynamoDBServiceResource:
        session: boto3.Session = boto3.Session(
            profile_name=aws_profile,
            region_name=region_name,
            aws_secret_access_key=aws_secret_access_key,
            aws_access_key_id=aws_access_key_id
        )
        return session.resource('dynamodb')

    @staticmethod
    def get_client(
        aws_profile: str | None,
        region_name: str | None,
        aws_secret_access_key: str | None,
        aws_access_key_id: str | None
    ) -> DynamoDBClient:
        session: boto3.Session = boto3.Session(
            profile_name=aws_profile,
            region_name=region_name,
            aws_secret_access_key=aws_secret_access_key,
            aws_access_key_id=aws_access_key_id
        )
        return session.client('dynamodb')

    @staticmethod
    def create_table(client: DynamoDBClient, table_schema: DynamoDBTableSchema):
        key_schema = [
            {'AttributeName': table_schema.pk.name, 'KeyType': table_schema.pk.key_type}
        ]
        attribute_definitions = [
            {'AttributeName': table_schema.pk.name, 'AttributeType': table_schema.pk.value_type}
        ]

        if table_schema.sk:
            key_schema.append({'AttributeName': table_schema.sk.name, 'KeyType': table_schema.sk.key_type})
            attribute_definitions.append({'AttributeName': table_schema.sk.name, 'AttributeType': table_schema.sk.value_type})

        params = {
            'TableName': table_schema.table_name,
            'KeySchema': key_schema,
            'AttributeDefinitions': attribute_definitions,
            'BillingMode': table_schema.capacity_config.mode.value
        }

        if table_schema.capacity_config.mode == BillingMode.BILLING_MODE_PROVISIONED and table_schema.capacity_config.provisioned:
            params['ProvisionedThroughput'] = table_schema.capacity_config.provisioned
        response = client.create_table(**params)
        return response

    @staticmethod
    def delete_table(table_schema: DynamoDBTableSchema, client: DynamoDBClient):
        response = client.delete_table(TableName=table_schema.table_name)
        return response

    @staticmethod
    def is_item_object(item: Any) -> bool:
        return is_dataclass(item)

    @staticmethod
    def _to_ddb_compatible(obj: Any) -> Any:
        if obj is None:
            return None

        if isinstance(obj, datetime):
            return obj.timestamp()

        if isinstance(obj,Decimal) or isinstance(obj, float):
            return float(obj)

        if isinstance(obj, (str, int, bool, bytes)):
            return obj

        if isinstance(obj, list):
            arr = []
            for item in obj:
                arr.append(DynamoDBAdapter._to_ddb_compatible(item))
            return arr

        if isinstance(obj, dict):
            return {k: DynamoDBAdapter._to_ddb_compatible(v) for k, v in obj.items()}

        # other
        return str(obj)

    @staticmethod
    def put_item(client: DynamoDBClient, table_schema: DynamoDBTableSchema, item: Any):
        if not DynamoDBAdapter.is_item_object(item):
            raise Exception(f"Item must be a dataclass instance, but got {type(item)}, {str(item)}")
        dict_data = asdict(item)
        ddb_compatible_data = DynamoDBAdapter._to_ddb_compatible(dict_data)
        client.put_item(
            TableName=table_schema.table_name,
            Item=ddb_compatible_data
        )

    @staticmethod
    def put_item_list(resource: DynamoDBServiceResource, table_schema: DynamoDBTableSchema, item_list: list[Any]):
        errors = {}
        write_data = []
        for i, item in enumerate(item_list):
            if not DynamoDBAdapter.is_item_object(item):
                errors[str(i)] = item
            else:
                dict_data = asdict(item)
                ddb_compatible_data = DynamoDBAdapter._to_ddb_compatible(dict_data)
                write_data.append(ddb_compatible_data)

        if len(errors) > 0:
            raise Exception(f"Some items are not dataclass instances: {errors}")

        table = resource.Table(table_schema.table_name)
        with table.batch_writer() as batch:
            for item in write_data:
                batch.put_item(Item=item)
