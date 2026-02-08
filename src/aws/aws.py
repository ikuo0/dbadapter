from dataclasses import asdict, dataclass, field, is_dataclass
from typing import Any, Dict, Optional

@dataclass
class AWSCredential:
    aws_profile: str | None
    aws_secret_access_key: str | None
    aws_access_key_id: str | None
    """
    boto3.Session 用の引数辞書を生成する
    """
    @staticmethod
    def make_kwargs(credential: 'AWSCredential') -> Dict[str, Any]:
        kwargs: Dict[str, Any] = {}
        if credential.aws_profile is not None:
            kwargs['profile_name'] = credential.aws_profile
        if credential.aws_secret_access_key is not None:
            kwargs['aws_secret_access_key'] = credential.aws_secret_access_key
        if credential.aws_access_key_id is not None:
            kwargs['aws_access_key_id'] = credential.aws_access_key_id
        return kwargs

@dataclass
class AWSResourceEndPoint:
    region_name: str
    endpoint_url: Optional[str] = None

    """
    boto3.Session 用の引数辞書を生成する
    """
    @staticmethod
    def make_kwargs(endpoint: 'AWSResourceEndPoint') -> Dict[str, Any]:
        kwargs: Dict[str, Any] = {}
        if endpoint.region_name is not None:
            kwargs['region_name'] = endpoint.region_name
        if endpoint.endpoint_url is not None:
            kwargs['endpoint_url'] = endpoint.endpoint_url
        return kwargs

