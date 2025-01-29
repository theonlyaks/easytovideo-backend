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

@router.get("/plans/insert-basic")
async def insert_basic_plan() -> Dict:
    try:
        professional_plan = {
    "id": "enterprise-monthly-v2",
    "name": "Enterprise",
    "displayName": "Enterprise Plan",
    "description": "For teams and large scale projects",
    "type": "monthly",
    "status": "active",
    "version": 1,
    "sortOrder": 3,
    "isPopular": False,

    "price": {
        "amount": 99900,    # $99.00
        "currency": "USD",
        "interval": "month",
        "pgPlanId": "price_enterprise_monthly_v2"
    },

    "limits": {
        "audioGenerations": -1,  # unlimited
        "savedGenerations": -1,  # unlimited
        "audioQuality": "8k",
        "storageGB": -1,    # unlimited
        "maxProjects": -1   # unlimited
    },

    "features": {
        "core": [
            {
                "id": "unlimited-audio",
                "text": "Unlimited Audio Generations",
                "included": True,
                "value": "unlimited"
            },
            {
                "id": "enterprise-effects",
                "text": "Enterprise Sound Effects",
                "included": True
            },
            {
                "id": "8k-quality",
                "text": "8K Audio Quality",
                "included": True,
                "value": "8k"
            },
            {
                "id": "unlimited-everything",
                "text": "Unlimited Everything",
                "included": True,
                "value": "unlimited"
            }
        ],
        "advanced": [
            {
                "id": "adv-effects-suite",
                "text": "Advanced Effects Suite",
                "included": True,
                "isPro": True
            },
            {
                "id": "dedicated-processing",
                "text": "Dedicated Processing",
                "included": True
            },
            {
                "id": "custom-lib",
                "text": "Custom Sound Library",
                "included": True
            }
        ],
        "support": [
            {
                "id": "dedicated-support",
                "text": "Dedicated Support",
                "included": True
            },
            {
                "id": "24-7-priority",
                "text": "24/7 Priority Support",
                "included": True
            },
            {
                "id": "enterprise-api",
                "text": "Enterprise API Access",
                "included": True
            }
        ]
    },

    "metadata": {
        "createdAt": datetime.now().isoformat(),
        "updatedAt": datetime.now().isoformat(),
        "validFrom": datetime.now().isoformat(),
        "validUntil": None
    }
}
        # Insert plan into Firestore
        plan_ref = db.collection('plans').document(professional_plan["id"])
        plan_ref.set(professional_plan)

        return {
            "status": "success",
            "message": "Basic plan inserted successfully",
            "planId": professional_plan["id"]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": str(e), "type": type(e).__name__}
        )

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
