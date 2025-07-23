import uuid
import os
from flask import Flask, request, jsonify
from azure.cosmos import CosmosClient, PartitionKey
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Cosmos DB Setup
COSMOS_CONN_STRING = os.getenv("COSMOS_CONN_STRING")
COSMOS_DB_NAME = os.getenv("COSMOS_DB_NAME")
COSMOS_CONTAINER_NAME = os.getenv("COSMOS_CONTAINER_NAME")

client = CosmosClient.from_connection_string(COSMOS_CONN_STRING)
db = client.get_database_client(COSMOS_DB_NAME)
container = db.get_container_client(COSMOS_CONTAINER_NAME)

# Flask App
app = Flask(__name__)

# Function to find item and its category
def get_item_and_category(item_id):
    query = f"SELECT * FROM c WHERE c.id = '{item_id}'"
    items = list(container.query_items(query=query, enable_cross_partition_query=True))

    if not items:
        raise Exception(f"Item with id {item_id} not found...")
    
    item = items[0]
    if "category" not in item:
        raise Exception("Missing 'category' field...")
    
    return item, item["category"]


# ----- ROUTES ------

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
            "category": data.get("category")
        }
        container.create_item(body=new_item)
        return jsonify(new_item), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# DELETE route - delete product by product_id
@app.route('/api/items/<string:item_id>', methods=['DELETE'])
def delete_item(item_id):
    try:
        item, partition_key = get_item_and_category(item_id)
        print(f"[DEBUG] Deleting item: id={item['id']} | category={partition_key} ({type(partition_key)})")
        
        container.delete_item(item=item['id'], partition_key=partition_key)
        
        return jsonify({"message": f"Item {item_id} deleted."}), 200
    except Exception as e:
        print(f"[ERROR] Failed to delete item {item_id}: {str(e)}")
        return jsonify({"error": str(e)}), 500

# PUT route - fully replace product by product_id
@app.route('/api/items/<string:item_id>', methods=['PUT'])
def put_item(item_id):
    try:
        data = request.get_json()
        updated_item = {
            "id": item_id,
            "name": data["name"],
            "price": data["price"],
            "quantity": data["quantity"],
            "category": data["category"]
        }
        container.replace_item(item_id, updated_item, updated_item["category"])
        return jsonify({"message": "Item updated", "item": updated_item}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PATCH route - partially update product by product_id
@app.route('/api/items/<string:item_id>', methods=['PATCH'])
def patch_item(item_id):
    try:
        patch_data = request.get_json()
        item, category = get_item_and_category(item_id)
        for key, value in patch_data.items():
            item[key] = value
        item["id"] = item_id
        updated = container.replace_item(item_id, item, category)
        return jsonify({"message": "Item updated", "item": updated}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Run the app
if __name__ == '__main__':
    app.run(debug=True)