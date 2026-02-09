import sys
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar, Dict, Literal, Optional, Protocol

import boto3
from boto3.resources.base import ServiceResource
from boto3.session import Session
from botocore.client import BaseClient
from mypy_boto3_dynamodb import DynamoDBServiceResource
from mypy_boto3_dynamodb.client import DynamoDBClient
from mypy_boto3_dynamodb.service_resource import Table

from src.aws.aws import AWSCredential, AWSResourceEndPoint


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

    @classmethod
    def to_key_schema_dict(cls, key_schema: 'DynamoDBKeySchema') -> Dict[str, str]:
        return {
            'AttributeName': key_schema.name,
            'KeyType': key_schema.key_type.value
        }

    @classmethod
    def to_attribute_definition_dict(cls, key_schema: 'DynamoDBKeySchema') -> Dict[str, str]:
        return {
            'AttributeName': key_schema.name,
            'AttributeType': key_schema.value_type
        }

@dataclass
class CapacityConfig:
    mode: BillingMode = BillingMode.BILLING_MODE_PAY_PER_REQUEST
    provisioned: Optional[Dict[str, int]] = None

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
class DynamoDBTableSchema:
    table_name: str = ""
    pk: DynamoDBKeySchema = field(default_factory=DynamoDBKeySchema)
    sk: Optional[DynamoDBKeySchema] = None  # Optional sort key
    capacity_config: CapacityConfig = field(default_factory=lambda: CapacityConfig(mode=BillingMode.BILLING_MODE_PAY_PER_REQUEST))

class DataclassInstance(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Any]]

@dataclass
class DynamoDBPageResult:
    items: list[Dict[str, Any]]
    next_token: Optional[Any] = None

class DynamoDBAdapter:
    @staticmethod
    def get_session(
        credential: AWSCredential
    ) -> boto3.Session:
        kwargs = AWSCredential.make_kwargs(credential)
        session: boto3.Session = boto3.Session(**kwargs)
        return session

    @staticmethod
    def get_resource(session: boto3.Session, endpoint: AWSResourceEndPoint) -> DynamoDBServiceResource:
        return session.resource('dynamodb', region_name=endpoint.region_name, endpoint_url=endpoint.endpoint_url)

    @staticmethod
    def get_client(
        session: boto3.Session, endpoint: AWSResourceEndPoint
    ) -> DynamoDBClient:
        return session.client('dynamodb', region_name=endpoint.region_name, endpoint_url=endpoint.endpoint_url)

    @staticmethod
    def create_table(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema):
        pk_key_schema = table_schema.pk.to_key_schema_dict(table_schema.pk)
        pk_attribute_definitions = table_schema.pk.to_attribute_definition_dict(table_schema.pk)

        key_schema = [pk_key_schema]
        attribute_definitions = [pk_attribute_definitions]
        if table_schema.sk:
            sk_key_schema = table_schema.sk.to_key_schema_dict(table_schema.sk)
            sk_attribute_definitions = table_schema.sk.to_attribute_definition_dict(table_schema.sk)
            key_schema.append(sk_key_schema)
            attribute_definitions.append(sk_attribute_definitions)

        params = {
            'TableName': table_schema.table_name,
            'KeySchema': key_schema,
            'AttributeDefinitions': attribute_definitions,
            'BillingMode': table_schema.capacity_config.mode.value
        }

        if table_schema.capacity_config.mode == BillingMode.BILLING_MODE_PROVISIONED and table_schema.capacity_config.provisioned:
            params['ProvisionedThroughput'] = table_schema.capacity_config.provisioned
        client = DynamoDBAdapter.get_client(session, end_point)
        response = client.create_table(**params)
        return response

    @staticmethod
    def exists_table(session: boto3.Session, end_point: AWSResourceEndPoint, table_name: str) -> bool:
        client = DynamoDBAdapter.get_client(session, end_point)
        try:
            client.describe_table(TableName=table_name)
            return True
        except client.exceptions.ResourceNotFoundException:
            return False

    @staticmethod
    def delete_table(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema):
        client = DynamoDBAdapter.get_client(session, end_point)
        response = client.delete_table(TableName=table_schema.table_name)
        return response

    @staticmethod
    def table_list(session: boto3.Session, end_point: AWSResourceEndPoint) -> list[str]:
        client = DynamoDBAdapter.get_client(session, end_point)
        paginator = client.get_paginator('list_tables')
        table_names: list[str] = []
        for page in paginator.paginate():
            names = page.get('TableNames', [])
            table_names.extend(names)
        return table_names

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
    def put_item(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema, item: DataclassInstance):
        if not DynamoDBAdapter.is_item_object(item):
            raise Exception(f"Item must be a dataclass instance, but got {type(item)}, {str(item)}")
        dict_data = asdict(item)
        ddb_compatible_data = DynamoDBAdapter._to_ddb_compatible(dict_data)
        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)
        table.put_item(
            Item=ddb_compatible_data
        )

    @staticmethod
    def put_item_list(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema, item_list: list[DataclassInstance]):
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

        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)
        with table.batch_writer() as batch:
            for item in write_data:
                batch.put_item(Item=item)

    @staticmethod
    def get_item(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema, key_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        key = {k: DynamoDBAdapter._to_ddb_compatible(v) for k, v in key_dict.items()}

        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)
        response = table.get_item(
            Key=key
        )
        return response.get('Item', None)

    @staticmethod
    def delete_item(session: boto3.Session, end_point: AWSResourceEndPoint, table_schema: DynamoDBTableSchema, key_dict: Dict[str, Any]):
        key = {k: DynamoDBAdapter._to_ddb_compatible(v) for k, v in key_dict.items()}

        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)
        response = table.delete_item(
            Key=key
        )
        return response

    @staticmethod
    def scan(
            session: boto3.Session,
            end_point: AWSResourceEndPoint,
            table_schema: DynamoDBTableSchema,
            filter_expression: Any = None,
            limit: int | None = None,
            next_token: Any = None
        ) -> DynamoDBPageResult:
        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)

        scan_kwargs: Dict[str, Any] = {}
        if filter_expression is not None:
            scan_kwargs['FilterExpression'] = filter_expression

        done = False
        start_key = next_token
        items: list[Dict[str, Any]] = []

        counter = 0
        while not done:
            if start_key:
                scan_kwargs['ExclusiveStartKey'] = start_key
            response = table.scan(**scan_kwargs)
            tmp_items = response.get('Items', [])
            items.extend(tmp_items)
            start_key = response.get('LastEvaluatedKey', None)
            done = start_key is None
            if limit is not None:
                counter += len(tmp_items)
                if counter >= limit:
                    break

        return DynamoDBPageResult(items=items, next_token=start_key)

    @staticmethod
    def query(
            session: boto3.Session,
            end_point: AWSResourceEndPoint,
            table_schema: DynamoDBTableSchema,
            key_condition_expression: Any,
            filter_expression: Any = None,
            limit: int | None = None,
            next_token: Any = None
        ) -> DynamoDBPageResult:
        resource = DynamoDBAdapter.get_resource(session, end_point)
        table = resource.Table(table_schema.table_name)

        query_kwargs: Dict[str, Any] = {
            'KeyConditionExpression': key_condition_expression
        }
        if filter_expression is not None:
            query_kwargs['FilterExpression'] = filter_expression

        done = False
        start_key = next_token
        items: list[Dict[str, Any]] = []

        counter = 0
        while not done:
            if start_key:
                query_kwargs['ExclusiveStartKey'] = start_key
            response = table.query(**query_kwargs)
            tmp_items = response.get('Items', [])
            items.extend(tmp_items)
            start_key = response.get('LastEvaluatedKey', None)
            done = start_key is None
            if limit is not None:
                counter += len(tmp_items)
                if counter >= limit:
                    break

        return DynamoDBPageResult(items=items, next_token=start_key)
