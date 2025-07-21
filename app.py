from flask import Flask, request, jsonify

app = Flask(__name__)

# in-memory data store 
data_store = []

# GET route - read all products
@app.route('/api/products', methods=['GET'])
def get_products():
    return jsonify(data_store)

# POST route - add new product
@app.route('/api/products', methods=['POST'])
def add_product():
    product = request.json
    data_store.append(product)
    return jsonify(product), 201

# DELETE route - delete product by product_id
@app.route('/api/products/<string:product_id>', methods=['DELETE'])
def delete_product(product_id):
    for product in data_store:
        if product["product_id"] == product_id:
            data_store.remove(product)
            return jsonify({"message": "Product Deleted"}), 200
    return jsonify({"error": "Product Not Found"}), 404

# PUT route - fully replace product by product_id
@app.route('/api/products/<string:product_id>', methods=['PUT'])
def put_product(product_id):
    new_data = request.get_json()
    for i, product in enumerate(data_store):
        if product["product_id"] == product_id:
            new_data["product_id"] = product_id  # enforce same ID
            data_store[i] = new_data
            return jsonify({"message": "Product Replaced", "product": new_data}), 200
    return jsonify({"error": "Product Not Found"}), 404

# PATCH route - partially update product by product_id
@app.route('/api/products/<string:product_id>', methods=['PATCH'])
def patch_product(product_id):
    updated_data = request.get_json()
    for product in data_store:
        if product["product_id"] == product_id:
            product.update(updated_data)
            return jsonify({"patched": product}), 200
    return jsonify({"error": "Product not found"}), 404


# Run the app
if __name__ == '__main__':
    app.run(debug=True)