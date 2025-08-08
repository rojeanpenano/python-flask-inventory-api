import uuid
import time
from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from models import TransactionModel, TransactionPatchModel
from utils.helpers import get_container, get_item_by_name, generate_code, find_document_by_id

transaction_bp = Blueprint('transaction', __name__)

# POST route - creating new transaction
@transaction_bp.route('', methods=['POST'])
def create_transaction():
    try:
        # Validate input
        body = request.get_json()
        validated = TransactionModel(**body)
        items = validated.ItemDetails
        transaction_type = validated.Type

        inventory_container = get_container("Inventory")
        transaction_container = get_container("Transaction")

        # PASS A: Validation and Computation Only
        snapshot_items = [] # For recording transaction line snapshots
        total_price = 0.0
        item_refs = []      # (db_item, partition_key, requested_qty, original_qty)

        for item in items:
            try:
                db_item, partition_key = get_item_by_name(inventory_container, item.ItemName)
            except Exception:
                return jsonify({"error": f"Item '{item.ItemName}' not found."}), 404
            
            # For Stock Out, check sufficiency only
            if transaction_type == "Stock Out" and db_item["quantity"] < item.Quantity:
                return jsonify({"error": f"Not enough stock for '{item.ItemName}'. \nAvailable: {db_item['quantity']} \nNeeded: {item.Quantity}"}), 400
            
            # Build snapshot + compute totals
            snapshot_items.append({
                "ItemName": item.ItemName,
                "Quantity": item.Quantity,
                "ItemPrice": item.ItemPrice
            })
            total_price += item.Quantity * item.ItemPrice

            # Save original qty for rollback later if needed
            item_refs.append((db_item, partition_key, item.Quantity, db_item["quantity"]))

        # Compute discount and final amount (fixed 20% discounted)
        discount_price = round(total_price * 0.20, 2) if validated.isDiscounted else 0.0
        final_amount = round(total_price - discount_price, 2)

        # Enforce payment sufficiency for Stock Out
        if transaction_type == "Stock Out":
            if validated.BuyerPaymentAmount is None or validated.BuyerPaymentAmount < final_amount:
                    return jsonify({"error": "BuyerPaymentAmount must be >= AmountToPay for Stock Out.", "AmountToPay": final_amount}), 400
            
        
        # Pass B: Mutate Inventory
        mutated = []
        try:
            for db_item, partition_key, qty, original_qty in item_refs:
                if transaction_type == "Stock Out":
                    db_item["quantity"] -= qty
                elif transaction_type == "Stock In":
                    db_item["quantity"] += qty
                
                # Save updated item back to Inventory
                inventory_container.replace_item(db_item["id"], db_item, db_item["Code"])
                mutated.append((db_item, partition_key, original_qty)) # record original for rollback

            # Build transaction object
            transaction_data = {
                "id": str(uuid.uuid4()),
                "Code": generate_code(),
                "Type": transaction_type,
                "ItemDetails": snapshot_items,
                "TotalPrice": round(total_price, 2),
                "DiscountPrice": discount_price,
                "AmountToPay": final_amount,
                "isDiscounted": validated.isDiscounted,
                "BuyerName": validated.BuyerName,
                "BuyerPaymentAmount": validated.BuyerPaymentAmount,
                "PaymentMethod": validated.PaymentMethod,
                "Remarks": validated.Remarks,
                "Status": validated.Status,
                "DateTimeCreated": int(time.time())
            }

            # Create the transaction record
            transaction_container.create_item(body=transaction_data)
    
        except Exception as cosmos_error:
            # restore all mutated items to their original quantities
            try:
                for db_item, partition_key, original_qty in mutated:
                    db_item["quantity"] = original_qty
                    inventory_container.replace_item(db_item["id"], db_item, db_item["Code"])
            except Exception as rollback_error:
                return jsonify({
                    "error": "Transaction failed and rollback encountered an error.",
                    "cosmos_error": str(cosmos_error),
                    "rollback_error": str(rollback_error)
                    }), 500
            return jsonify({
                "error": "Transaction failed, but inventory changes were rolled back.",
                "details": str(cosmos_error)
            }), 500
        
        return jsonify({"message": "Transaction recorded.", "transaction": transaction_data}), 201
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# GET route - viewing transactions
@transaction_bp.route('', methods=['GET'])
def get_transactions():
    """
    Filters: status, type, code, date_from, date_to
    """
    try:
        container = get_container("Transaction")

        # Get query params
        status = request.args.get('status', 'active')
        tx_type = request.args.get('type')
        code = request.args.get('code')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')

        # Start query
        query = "SELECT * FROM c WHERE 1=1"
        params = []

        # Apply filters if present
        if status:
            query += " AND c.Status = @status"
            params.append({"name": "@status", "value": status})
        
        if tx_type:
            query += " AND c.Type = @type"
            params.append({"name": "@type", "value": tx_type})
        
        if code:
            query += " AND c.Code = @code"
            params.append({"name": "@code", "value": code})

        if date_from:
            query += " AND c.DateTimeCreated >= @date_from"
            params.append({"name": "@date_from", "value": int(date_from)})

        if date_to:
            query += " AND c.DateTimeCreated <= @date_to"
            params.append({"name": "@date_to", "value": int(date_to)})

        # Sort newest first
        query += " ORDER BY c.DateTimeCreated DESC"

        # Execute query in Cosmos
        results = list(container.query_items(
            query=query,
            parameters=params,
            enable_cross_partition_query=True
        ))

        return jsonify(results), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@transaction_bp.route('/<string:tx_id>', methods=['PATCH'])
def patch_transaction(tx_id):
    """
    Allows updating BuyerName, PaymentMethod, Remarks, Status ONLY
    """
    try:
        container = get_container("Transaction")
        data = request.get_json()

        # Validate input with Pydantic
        validated = TransactionPatchModel(**data)

        # Retrieve transaction doc
        tx_item = find_document_by_id(container, tx_id)
        if not tx_item:
            return jsonify({"error": "Transaction not found."}), 404
        
        # Apply allowed updates only
        update_data = validated.dict(exclude_unset=True)
        if not update_data:
            return jsonify({"error": "No valid fields to update."}), 400
        
        tx_item.update(update_data)

        # Save updated doc
        container.replace_item(tx_item["id"], tx_item, tx_item["Code"])

        return jsonify({"message": "Transaction updated", "transaction": tx_item}), 200
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
# DELETE route - to remove permanently a transaction
@transaction_bp.route('/<string:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id):
    """
    Hard delete: Does NOT modify item stock (no reversal here, per current scope)
    """
    try:
        container = get_container("Transaction")

        # Find the transaction document by id
        tx_item = find_document_by_id(container, tx_id)
        if not tx_item:
            return jsonify({"error": "Transaction not found."}), 404
        
        # Use the partition key /Code from the document
        partition_key = tx_item["Code"]

        # Hard delete the document
        container.delete_item(item=tx_id, partition_key=partition_key)

        return jsonify({"message": f"Transaction '{tx_item['Code']}' deleted."}), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500