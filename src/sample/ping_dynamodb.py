

def ping_dynamodb():
    print("Pinging DynamoDB local instance...")
    import boto3
    from botocore.exceptions import EndpointConnectionError, NoCredentialsError

    try:
        path_local_host1 = "127.0.0.1"
        path_local_host2 = "host.docker.internal"  # For Docker container access
        path_local_host3 = "192.168.10.153"  # ホストマシンのIPアドレス
        path_local_host = path_local_host3
        endpoint_url = f"http://{path_local_host}:8000"
        # Create a DynamoDB client pointing to the local instance
        dynamodb = boto3.client(
            'dynamodb',
            region_name='us-west-2',
            endpoint_url=endpoint_url,  # Local DynamoDB endpoint
            aws_access_key_id='fakeMyKeyId',       # Dummy credentials for local use
            aws_secret_access_key='fakeSecretAccessKey'
        )

        # List tables to check connectivity
        response = dynamodb.list_tables()
        print("Connected to DynamoDB local instance successfully.")
        print("Existing tables:", response.get('TableNames', []))

    except EndpointConnectionError:
        print("Failed to connect to DynamoDB local instance. Is it running?")
    except NoCredentialsError:
        print("Credentials not found. Ensure you have provided valid AWS credentials.")
    except Exception as e:
        print(f"An error occurred: {e}")

def main():
    ping_dynamodb()

if __name__ == "__main__":
    main()

# python /workspaces/pj0020_ddb_adapter/src/sample/ping_dynamodb.py
