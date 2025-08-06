import uuid
import time
from flask import Blueprint, request, jsonify
from utils.helpers import get_container, generate_code, get_item_and_code, item_name_exists
from models import ItemModel, ItemPatchModel
from pydantic import ValidationError

item_bp = Blueprint('item', __name__)


# ----- ITEM ROUTES ------

# GET route - read all items (from Cosmos DB)
@item_bp.route('', methods=['GET'])
def get_items():
    try:
        container = get_container("Inventory")
        items = list(container.read_all_items())
        return jsonify(items), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# POST route - add new item (to Cosmos DB)
@item_bp.route('', methods=['POST'])
def create_item():
    try:
        # 1. Connect to container
        container = get_container("Inventory")
        
        # 2. Validate input using Pydantic
        validated = ItemModel(**request.get_json())

        # 3. Check for duplicate name
        if item_name_exists(container, validated.name):
            return jsonify({"error": f"Item with name '{validated.name}' already exists."}), 400

        # 4. Prepare new item
        new_item = {
            "id": str(uuid.uuid4()),
            "Code": generate_code(),
            "DateTimeCreated": int(time.time()),
            "name": validated.name,
            "price": validated.price,
            "quantity": validated.quantity,
            "category": validated.category
        }

        # 4. Insert into Cosmos DB
        container.create_item(body=new_item)
        
        return jsonify(new_item), 201
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# DELETE route - delete item by item_id
@item_bp.route('/<string:item_id>', methods=['DELETE'])
def delete_item(item_id):
    try:
        container = get_container("Inventory")
        item, code = get_item_and_code(container, item_id)
        container.delete_item(item=item['id'], partition_key=code)
        return jsonify({"message": f"Item '{item['name']}' deleted."}), 200
    except Exception as e:
        print(f"[ERROR] Failed to delete item {item_id}: {str(e)}")
        return jsonify({"error": str(e)}), 500

# PUT route - fully replace item by item_id
@item_bp.route('/<string:item_id>', methods=['PUT'])
def put_item(item_id):
    try:
        container = get_container("Inventory")
        existing_item, code = get_item_and_code(container, item_id)

        # 1. Validate new input using ItemModel
        validated = ItemModel(**request.get_json())

        # 2. Construct full updated object (preserve protected fields)
        updated_item = {
            "id": item_id,
            "Code": code,
            "DateTimeCreated": existing_item.get("DateTimeCreated", int(time.time())),
            "name": validated.name,
            "price": validated.price,
            "quantity": validated.quantity,
            "category": validated.category
        }

        # Replace in Cosmos
        container.replace_item(item_id, updated_item, code)
        return jsonify({"message": "Item updated", "item": updated_item}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PATCH route - partially update item by item_id
@item_bp.route('/<string:item_id>', methods=['PATCH'])
def patch_item(item_id):
    try:
        container = get_container("Inventory")
        item, code = get_item_and_code(container, item_id)

        patch_data = request.get_json()
        validated = ItemPatchModel(**patch_data)
        protected = {"id", "Code", "DateTimeCreated"}

        # Update only non-protected fields
        for key, value in validated.dict(exclude_unset=True).items():
            if key not in protected:
                item[key] = value

        updated = container.replace_item(item_id, item, code)
        return jsonify({"message": "Item updated", "item": updated}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500