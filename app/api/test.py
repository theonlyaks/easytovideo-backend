from flask import Blueprint, jsonify
from app.services.firebase import db, bucket
from datetime import datetime

bp = Blueprint('test', __name__)


@bp.route('/test', methods=['GET'])
def test_server():
    return jsonify({"status": "success", "message": "Server is up and running"}), 200


@bp.route('/test/firebase', methods=['GET'])
def test_firebase():
    try:
        # Test Firestore
        collections = []
        for collection in db.collections():
            collections.append(collection.id)

        # Create test document
        test_ref = db.collection('test').document('test_doc')
        test_ref.set({
            'timestamp': datetime.now().isoformat(),
            'message': 'Test document'
        })

        # Test Storage
        blobs = []
        for blob in bucket.list_blobs():
            blobs.append(blob.name)

        # Create test file
        test_blob = bucket.blob('test/test.txt')
        test_blob.upload_from_string('Test content')

        return jsonify({
            "status": "success",
            "firestore": {
                "collections": collections,
                "test_write": "success"
            },
            "storage": {
                "files": blobs,
                "test_write": "success"
            }
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e),
            "type": type(e).__name__
        }), 500


@bp.route('/test/cleanup', methods=['GET'])
def cleanup_test():
    try:
        # Clean up test document
        db.collection('test').document('test_doc').delete()

        # Clean up test file
        bucket.blob('test/test.txt').delete()

        return jsonify({
            "status": "success",
            "message": "Test files cleaned up"
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@bp.route('/test/firestore', methods=['GET'])
def test_firestore():
    try:
        # Get and print all collections
        collections = []
        for collection in db.collections():
            collections.append({
                'id': collection.id,
                'documents': [doc.id for doc in collection.limit(5).stream()]  # Show first 5 docs
            })

        return jsonify({
            "status": "success",
            "firestore": {
                "collections": collections,
                "total_collections": len(collections)
            }
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e),
            "type": type(e).__name__
        }), 500