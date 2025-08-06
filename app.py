from flask import Flask
from routes.items import item_bp
from routes.images import image_bp
from routes.categories import category_bp
from routes.suppliers import supplier_bp
from routes.transactions import transaction_bp

# Flask App
app = Flask(__name__)

# --- Register Blueprints ---

# Item Module
app.register_blueprint(item_bp, url_prefix='/api/items')
# Image Upload Module
app.register_blueprint(image_bp, url_prefix='/api')
# Category Module
app.register_blueprint(category_bp, url_prefix='/api/categories')
# Suppliers Module
app.register_blueprint(supplier_bp, url_prefix='/api/suppliers')
# Transaction Module
app.register_blueprint(transaction_bp, url_prefix='/api/transactions')

# Run the app
if __name__ == '__main__':
    app.run(debug=True)