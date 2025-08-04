from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
from database_and_storage.blob_client import blob_container_client

image_bp = Blueprint('image', __name__)


# ----- IMAGE ROUTES -----

# POST route - upload image
@image_bp.route('/upload-image', methods=['POST'])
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