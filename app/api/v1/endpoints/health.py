from fastapi import APIRouter, HTTPException
from typing import Dict, List
from datetime import datetime
from app.db.firebase import db, bucket

router = APIRouter()  # Remove prefix here since it's handled in api.py

@router.get("/server")  # Now will be accessed as /api/v1/health/server
async def check_server() -> Dict:
    try:
        return {
            "status": "success",
            "message": "Server is running"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/firebase")
async def check_firebase() -> Dict:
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

        return {
            "status": "success",
            "firestore": {
                "collections": collections,
                "test_write": "success"
            },
            "storage": {
                "files": blobs,
                "test_write": "success"
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": str(e), "type": type(e).__name__}
        )

@router.get("/cleanup")
async def cleanup_test_data() -> Dict:
    try:
        # Clean up test document
        db.collection('test').document('test_doc').delete()

        # Clean up test file
        bucket.blob('test/test.txt').delete()

        return {
            "status": "success",
            "message": "Test files cleaned up"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/firestore")
async def check_firestore() -> Dict:
    try:
        collections = []
        for collection in db.collections():
            collections.append({
                'id': collection.id,
                'documents': [doc.id for doc in collection.limit(5).stream()]
            })

        return {
            "status": "success",
            "firestore": {
                "collections": collections,
                "total_collections": len(collections)
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": str(e), "type": type(e).__name__}
        )
