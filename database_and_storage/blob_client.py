from azure.storage.blob import BlobServiceClient
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Blob Storage Setup
BLOB_CONN_STRING = os.getenv("BLOB_CONN_STRING")
BLOB_CONTAINER_NAME = os.getenv("BLOB_CONTAINER_NAME")

blob_service_client = BlobServiceClient.from_connection_string(BLOB_CONN_STRING)
blob_container_client = blob_service_client.get_container_client(BLOB_CONTAINER_NAME)

# Create container if not exists
try:
    if not blob_container_client.exists():
        print(f"[INFO] Container '{BLOB_CONTAINER_NAME}' does not exist. Creating...")
        blob_service_client.create_container(BLOB_CONTAINER_NAME)
        print(f"[SUCCESS] Container '{BLOB_CONTAINER_NAME}' created.")
    else:
        print(f"[INFO] Container '{BLOB_CONTAINER_NAME}' already exists.")
except Exception as e:
    print("[CONTAINER ERROR]", str(e))
    raise