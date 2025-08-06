import random
import string
from database_and_storage.db_client import db

# Generate 8-char UPPERCASE alphanumeric string
def generate_code(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

# Function to find item and its partition key
def get_item_and_code(container, item_id):
    query = f"SELECT * FROM c WHERE c.id = '{item_id}'"
    items = list(container.query_items(query=query, enable_cross_partition_query=True))

    if not items:
        raise Exception(f"Item with id {item_id} not found.")

    item = items[0]
    if "Code" not in item:
        raise Exception("Missing 'Code' field.")

    return item, item["Code"]

# Function to find document
def find_document_by_id(container, doc_id):
    query = f"SELECT * FROM c WHERE c.id = '{doc_id}'"
    results= list(container.query_items(query=query, enable_cross_partition_query=True))
    return results[0] if results else None

# Function to access a container
def get_container(container_name: str):
    return db.get_container_client(container_name)

# Function to find supplier by ID and return item + its Name (partition key)
def get_supplier_and_name(container, supplier_id):
    query = f"SELECT * FROM c WHERE c.id = '{supplier_id}'"
    results = list(container.query_items(query=query, enable_cross_partition_query=True))

    if not results:
        raise Exception(f"Supplier with id {supplier_id} not found.")

    item = results[0]
    if "Name" not in item:
        raise Exception("Missing 'Name' field.")

    return item, item["Name"]

# Function to find item by name
def get_item_by_name(container, name):
    query = f"SELECT * FROM c WHERE c.name = '{name}'"
    results = list(container.query_items(query=query, enable_cross_partition_query=True))

    if not results:
        raise Exception(F"Item with name '{name}' not found.")
    
    item = results[0]
    if "Code" not in item:
        raise Exception("Missing 'Code' field.")
    
    return item, item["Code"]

# Function to enforce item name uniqueness
def item_name_exists(container, name):
    query = f"SELECT * FROM c WHERE c.name = '{name}'"
    results = list(container.query_items(query=query, enable_cross_partition_query=True))
    return len(results) > 0