import uuid
import time
from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from models import SupplierModel, SupplierPatchModel, SupplierPutModel
from utils.helpers import generate_code, get_container, find_document_by_id, get_supplier_and_name

supplier_bp = Blueprint('supplier', __name__)


# ---- SUPPLIER ROUTES -----

# POST route - add new supplier
@supplier_bp.route('', methods=['POST'])
def create_supplier():
    try:
        # 1. Validate input
        validated = SupplierModel(**request.get_json())

        # 2. Prepare document
        new_supplier = {
            "id": str(uuid.uuid4()),
            "Code": generate_code(),
            "Name": validated.Name,
            "Type": validated.Type,
            "Address": validated.Address,
            "Mobile": validated.Mobile,
            "Status": validated.Status,
            "DateTimeCreated": int(time.time())
        }

        # 3. Store in 'Supplier' container
        supplier_container = get_container("Supplier")
        supplier_container.create_item(body=new_supplier)

        return jsonify(new_supplier), 201
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
# GET route - fetch only active suppliers
@supplier_bp.route('', methods=['GET'])
def get_suppliers():
    try:
        # 1. Connect to Supplier container
        supplier_container = get_container("Supplier")

        # 2. Read all supplier documents
        all_suppliers = list(supplier_container.read_all_items())

        # 3. Filter only 'active' ones
        active_suppliers = [s for s in all_suppliers if s.get("Status") == "active"]

        return jsonify(active_suppliers), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
# PATCH route - update specific fields of a supplier
@supplier_bp.route('/<string:supplier_id>', methods=['PATCH'])
def patch_supplier(supplier_id):
    try:
        # 1. Connect to the container
        supplier_container = get_container("Supplier")

        # 2. Get the original supplier + partition key
        supplier, partition_key = get_supplier_and_name(supplier_container, supplier_id)

        # 3. Apply patch (skip protected fields)
        patch_data = request.get_json()
        validated = SupplierPatchModel(**patch_data)

        # 4. Reject attempt to update Name (partition key)
        if "Name" in validated.dict(exclude_unset=True):
            return jsonify({"error": "Updating 'Name' is not allowed. It is used as the partition key."}), 400

        protected = {"id", "Code", "DateTimeCreated", "Name"}
        
        for key, value in validated.dict(exclude_unset=True).items():
            if key not in protected:
                supplier[key] = value

        # 5. Save updated supplier
        updated = supplier_container.replace_item(supplier_id, supplier, partition_key)

        return jsonify({"message": "Supplier updated", "item": updated}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# PUT route - replace the entire supplier object
@supplier_bp.route('/<string:supplier_id>', methods=['PUT'])
def put_supplier(supplier_id):
    try:
        # 1. Connect to container
        supplier_container = get_container("Supplier")

        # 2. Find the original supplier and partition key
        original, partition_key = get_supplier_and_name(supplier_container, supplier_id)

        # 3. Validate full update data
        validated = SupplierPutModel(**request.get_json())
    
        # 4. Construct the updated object
        updated_supplier = {
            "id": supplier_id,
            "Code": original["Code"],
            "Name": partition_key, # Name cannot change
            "Type": validated.Type,
            "Address": validated.Address,
            "Mobile": validated.Mobile,
            "Status": validated.Status,
            "DateTimeCreated": original["DateTimeCreated"]
        }

        # Replace in Cosmos
        result = supplier_container.replace_item(supplier_id, updated_supplier, partition_key)

        return jsonify({"message": "Supplier replaced", "item": result}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# DELETE route - remove a supplier record
@supplier_bp.route('/<string:supplier_id>', methods=['DELETE'])
def delete_supplier(supplier_id):
    try:
        # 1. Connect to container
        supplier_container = get_container("Supplier")

        # 2. Find the supplier
        item = find_document_by_id(supplier_container, supplier_id)
        if not item:
            return jsonify({"error": "Supplier not found."}), 404
        
        partition_key = item["Name"]

        # 3. Delete from Cosmos DB
        supplier_container.delete_item(item=supplier_id, partition_key=partition_key)

        return jsonify({"message": f"Supplier '{item['Name']}' deleted."}), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500