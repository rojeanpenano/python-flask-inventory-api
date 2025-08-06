import uuid
import time
from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from models import TransactionModel
from utils.helpers import get_container, get_item_by_name, generate_code

transaction_bp = Blueprint('transaction', __name__)

@transaction_bp.route('', methods=['POST'])
def create_transaction():
    try:
        # 1. Validate input using Pydantic
        validated = TransactionModel(**request.get_json())
        items = validated.ItemDetails
        transaction_type = validated.Type

        inventory_container = get_container("Inventory")
        transaction_container = get_container("Transaction")

        snapshot_items = []
        total_price = 0

        # 2. Loop through each item and adjust stock
        for item in items:
            db_item, partition_key = get_item_by_name(inventory_container, item.ItemName)

            if transaction_type == "Stock Out":
                if db_item["quantity"] < item.Quantity:
                    return jsonify({"error": f"Not enough stock for '{item.ItemName}'. Available: {db_item['quantity']}, Needed: {item.Quantity}"}), 400
                db_item["quantity"] -= item.Quantity

            elif transaction_type == "Stock In":
                db_item["quantity"] += item.Quantity
            
            # Save updated item back to Inventory
            inventory_container.replace_item(db_item["id"], db_item, db_item["Code"])

            # Add to transaction snapshot and price calculation
            snapshot_items.append({
                "ItemName": item.ItemName,
                "Quantity": item.Quantity,
                "ItemPrice": item.ItemPrice
            })
            total_price += item.Quantity * item.ItemPrice

        # 3. Compute discount if applicable
        discount_price = round(total_price * 0.20, 2) if validated.isDiscounted else 0
        final_amount = round(total_price - discount_price, 2)

        # 4. Build transaction object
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

        # 5. Store in Transaction container
        try:
            transaction_container.create_item(body=transaction_data)
    
        except Exception as cosmos_error:
            print("[ERROR] Failed to create transaction:", cosmos_error)
            return jsonify({"error": f"Cosmos DB error: {str(cosmos_error)}"}), 500

        return jsonify({"message": "Transaction recorded.", "transaction": transaction_data}), 201
    
    except ValidationError as ve:
        return jsonify({"errors": ve.errors()}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500