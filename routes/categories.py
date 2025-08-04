from flask import Blueprint, request, jsonify
from pydantic import ValidationError
import uuid
import time

from models import CategoryModel, CategoryPatchModel
from utils.helpers import generate_code, get_container, find_document_by_id

category_bp = Blueprint('category', __name__)


# ---- CATEGORY ROUTES -----

# POST route - create a category
@category_bp.route('', methods=['POST'])
def create_category():
    try:
        # 1. Validate incoming data using Pydantic
        validated = CategoryModel(**request.get_json())

        # 2. Prepare full data object to store
        new_category = {
            "id": str(uuid.uuid4()),
            "Code": generate_code(),
            "Name": validated.Name,
            "Description": validated.Description,
            "Status": validated.Status,
            "DateTimeCreated": int(time.time())
        }

        # 3. Connect to the container
        category_container = get_container("Categories")
        category_container.create_item(body=new_category)

        return jsonify(new_category), 201
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# GET route - fetch all categories
@category_bp.route('', methods=['GET'])
def get_categories():
    try:
        # 1. Get the container
        category_container = get_container("Categories")

        # 2. Read all items
        all_categories = list(category_container.read_all_items())

        # 3. Filter only active categories
        active_categories = [c for c in all_categories if c.get("Status") == "active"]

        return jsonify(active_categories), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PATCH route - partial update of a category
@category_bp.route('/<string:category_id>', methods=['PATCH'])
def patch_category(category_id):
    try:
        # 1. Get the container and existing item
        category_container = get_container("Categories")

        category = find_document_by_id(category_container, category_id)
        if not category:
            return jsonify({"error": "Category not found."}), 404
        
        partition_key = category["Code"]

        # 2. Merge updates into existing data
        patch_data = request.get_json()
        validated = CategoryPatchModel(**patch_data)
        protected = {"id", "Code", "DateTimeCreated"}

        for key, value in validated.dict(exclude_unset=True).items():
            if key not in protected:
                category[key] = value

        # 3. Replace item in DB
        # Clean out None values first
        category = {k: v for k,v in category.items() if v is not None}

        updated = category_container.replace_item(category_id, category, partition_key)

        return jsonify({"message": "Category updated", "item": updated}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PUT route - replace the entire category
@category_bp.route('/<string:category_id>', methods=['PUT'])
def put_category(category_id):
    try:
        # 1. Query the category from Cosmos
        category_container = get_container("Categories")

        original = find_document_by_id(category_container, category_id)
        if not original:
            return jsonify({"error": "Category not found."}), 404
        
        partition_key = original["Code"]

        # 2. Validate new input
        validated = CategoryModel(**request.get_json())

        # 3. Write updated document
        updated_category = {
            "id": category_id,
            "Code": partition_key,
            "Name": validated.Name,
            "Description": validated.Description,
            "Status": validated.Status,
            "DateTimeCreated": original["DateTimeCreated"]
        }

        # 4. Replace in Cosmos DB
        updated_category = {k: v for k, v in updated_category.items() if v is not None}

        result = category_container.replace_item(category_id, updated_category, partition_key)

        return jsonify({"message": "Category replaced", "item": result}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# DELETE route - delete a category
@category_bp.route('/<string:category_id>', methods=['DELETE'])
def delete_category(category_id):
    try:
        # 1. Get container and locate item
        category_container = get_container("Categories")

        item = find_document_by_id(category_container, category_id)
        if not item:
            return jsonify({"error": "Category not found."}), 404

        partition_key = item["Code"]

        # 2. Delete item using partition key
        category_container.delete_item(item=category_id, partition_key=partition_key)

        return jsonify({"message": f"Category '{item['Name']}' deleted."}), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500