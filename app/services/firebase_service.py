from typing import Optional, Dict, Any
from fastapi import HTTPException
from app.db.firebase import db
from firebase_admin import firestore

class FirebaseService:
    @staticmethod
    async def get_doc_by_id(collection_name: str, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a document by its ID from a specific collection
        """
        try:
            doc_ref = db.collection(collection_name).document(doc_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                raise HTTPException(
                    status_code=404,
                    detail=f"Document {doc_id} not found in collection {collection_name}"
                )
            
            return {
                'id': doc.id,
                'data': doc.to_dict()
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error retrieving document: {str(e)}"
            )

    @staticmethod
    async def create_doc(collection_name: str, data: Dict[str, Any], doc_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new document in a collection with optional document ID
        """
        try:
            if doc_id:
                doc_ref = db.collection(collection_name).document(doc_id)
            else:
                doc_ref = db.collection(collection_name).document()
            
            doc_ref.set(data)
            return {
                'id': doc_ref.id,
                'data': data
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error creating document: {str(e)}"
            )

    @staticmethod
    async def update_doc(
        collection_name: str, 
        doc_id: str, 
        data: Dict[str, Any],
        check_exists: bool = True
    ) -> Dict[str, Any]:
        """
        Update an existing document
        Args:
            collection_name: Name of the collection
            doc_id: Document ID
            data: Data to update
            check_exists: Whether to check if document exists before updating (default: True)
        """
        try:
            doc_ref = db.collection(collection_name).document(doc_id)
            
            # Only check existence if required
            if check_exists and not doc_ref.get().exists:
                raise HTTPException(
                    status_code=404,
                    detail=f"Document {doc_id} not found in collection {collection_name}"
                )
            
            doc_ref.update(data)
            updated_doc = doc_ref.get()
            return {
                'id': updated_doc.id,
                'data': updated_doc.to_dict()
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error updating document: {str(e)}"
            )

    @staticmethod
    async def delete_doc(collection_name: str, doc_id: str) -> Dict[str, str]:
        """
        Delete a document from a collection
        """
        try:
            doc_ref = db.collection(collection_name).document(doc_id)
            if not doc_ref.get().exists:
                raise HTTPException(
                    status_code=404,
                    detail=f"Document {doc_id} not found in collection {collection_name}"
                )
            
            doc_ref.delete()
            return {
                'status': 'success',
                'message': f'Document {doc_id} deleted successfully'
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error deleting document: {str(e)}"
            )

    @staticmethod
    async def update_progress(
        collection_name: str,
        doc_id: str, 
        status: str, 
        progress: int, 
        message: str = None
    ) -> Dict[str, Any]:
        """
        Update document progress in Firebase
        Args:
            collection_name: Name of the collection
            doc_id: Document ID
            status: Current status
            progress: Progress percentage (0-100)
            message: Optional status message
        """
        try:
            doc_ref = db.collection(collection_name).document(doc_id)
            
            if not doc_ref.get().exists:
                return {
                    'status': 'error',
                    'error': f'Document {doc_id} not found in collection {collection_name}'
                }

            update_data = {
                'status': status,
                'progress': progress,
                'updatedAt': firestore.SERVER_TIMESTAMP
            }
            if message:
                update_data['statusMessage'] = message

            doc_ref.update(update_data)
            return {
                'status': 'success',
                'message': f'Progress updated for {collection_name}/{doc_id}: {progress}%'
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }

    @staticmethod
    async def get_docs_by_field(collection_name: str, field: str, value: Any) -> list:
        """
        Get all documents from a collection where field equals value
        """
        try:
            docs = db.collection(collection_name).where(field, "==", value).stream()
            result = []
            for doc in docs:
                result.append({
                    'id': doc.id,
                    'data': doc.to_dict()
                })
            return result
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error querying collection: {str(e)}"
            )
