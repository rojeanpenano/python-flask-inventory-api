import uuid
import os
import random
import string
from flask import Flask, request, jsonify
from azure.cosmos import CosmosClient, PartitionKey
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

# Load environment variables from .env file
load_dotenv()

# Cosmos DB Setup
COSMOS_CONN_STRING = os.getenv("COSMOS_CONN_STRING")
COSMOS_DB_NAME = os.getenv("COSMOS_DB_NAME")
COSMOS_CONTAINER_NAME = os.getenv("COSMOS_CONTAINER_NAME")

client = CosmosClient.from_connection_string(COSMOS_CONN_STRING)
db = client.get_database_client(COSMOS_DB_NAME)
container = db.get_container_client(COSMOS_CONTAINER_NAME)

# Blob Storage Setup
BLOB_CONN_STRING = os.getenv("BLOB_CONN_STRING")
BLOB_CONTAINER_NAME = os.getenv("BLOB_CONTAINER_NAME")

blob_service_client = BlobServiceClient.from_connection_string(BLOB_CONN_STRING)
try:
    blob_container_client = blob_service_client.get_container_client(BLOB_CONTAINER_NAME)
    if not blob_container_client.exists():
        print(f"[INFO] Container '{BLOB_CONTAINER_NAME}' does not exist. Creating...")
        blob_service_client.create_container(BLOB_CONTAINER_NAME)
        print(f"[SUCCESS] Container '{BLOB_CONTAINER_NAME}' created.")
    else:
        print(f"[INFO] Container '{BLOB_CONTAINER_NAME}' already exists.")
except Exception as e:
    print("[CONTAINER ERROR]", str(e))
    raise


# Flask App
app = Flask(__name__)

# Generate 8-char UPPERCASE alphanumeric string
def generate_code(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

# Function to find item and its partition key
def get_item_and_code(item_id):
    query = f"SELECT * FROM c WHERE c.id = '{item_id}'"
    items = list(container.query_items(query=query, enable_cross_partition_query=True))

    if not items:
        raise Exception(f"Item with id {item_id} not found...")

    item = items[0]
    if "Code" not in item:
        raise Exception("Missing 'Code' field...")

    return item, item["Code"]


# ----- ITEM ROUTES ------

# GET route - read all items (from Cosmos DB)
@app.route('/api/items', methods=['GET'])
def get_items():
    try:
        items = list(container.read_all_items())
        return jsonify(items), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# POST route - add new product (to Cosmos DB)
@app.route('/api/items', methods=['POST'])
def create_item():
    try:
        data = request.json
        new_item = {
            "id": str(uuid.uuid4()),
            "name": data.get("name"),
            "price": data.get("price"),
            "quantity": data.get("quantity"),
            "category": data.get("category"),
            "Code": generate_code()
        }
        container.create_item(body=new_item)
        return jsonify(new_item), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# DELETE route - delete product by product_id
@app.route('/api/items/<string:item_id>', methods=['DELETE'])
def delete_item(item_id):
    try:
        item, code = get_item_and_code(item_id)
        container.delete_item(item=item['id'], partition_key=code)
        return jsonify({"message": f"Item '{item['name']}' deleted."}), 200
    except Exception as e:
        print(f"[ERROR] Failed to delete item {item_id}: {str(e)}")
        return jsonify({"error": str(e)}), 500

# PUT route - fully replace product by product_id
@app.route('/api/items/<string:item_id>', methods=['PUT'])
def put_item(item_id):
    try:
        data = request.get_json()
        existing_item, code = get_item_and_code(item_id)
        updated_item = {
            "id": item_id,
            "name": data["name"],
            "price": data["price"],
            "quantity": data["quantity"],
            "category": data["category"],
            "Code": code
        }
        container.replace_item(item_id, updated_item, code)
        return jsonify({"message": "Item updated", "item": updated_item}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PATCH route - partially update product by product_id
@app.route('/api/items/<string:item_id>', methods=['PATCH'])
def patch_item(item_id):
    try:
        patch_data = request.get_json()
        item, code = get_item_and_code(item_id)
        for key, value in patch_data.items():
            item[key] = value
        item["id"] = item_id
        updated = container.replace_item(item_id, item, code)
        return jsonify({"message": "Item updated", "item": updated}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    

# ----- IMAGE ROUTES -----

# POST route - upload image
@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file part in request"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        safe_filename = secure_filename(file.filename)

        blob_client = blob_container_client.get_blob_client(safe_filename)
        blob_client.upload_blob(file.stream, overwrite=True)

        image_url = blob_client.url
        return jsonify({"message": "Upload successful", "url": image_url}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Run the app
if __name__ == '__main__':
    app.run(debug=True)