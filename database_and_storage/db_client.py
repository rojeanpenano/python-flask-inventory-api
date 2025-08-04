from azure.cosmos import CosmosClient
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Cosmos DB Setup
COSMOS_CONN_STRING = os.getenv("COSMOS_CONN_STRING")
COSMOS_DB_NAME = os.getenv("COSMOS_DB_NAME")

client = CosmosClient.from_connection_string(COSMOS_CONN_STRING)
db = client.get_database_client(COSMOS_DB_NAME)