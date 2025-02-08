from typing import Dict, Any, Optional
from fastapi import HTTPException
from pathlib import Path
import os
from app.db.firebase import bucket
from app.utils.logger import get_logger
from app.utils.config import settings
from firebase_admin import storage

logger = get_logger(__name__)

class StorageService:
    @staticmethod
    async def download_file(storage_folder: str, filename: str) -> Dict[str, Any]:
        """
        Download a file from Firebase Storage
        Args:
            storage_folder: Folder path in Firebase Storage (e.g. 'videos/raw')
            filename: Name of the file to download
        Returns:
            Dictionary containing status and file path
        """
        try:
            # Create downloads directory if it doesn't exist
            downloads_dir = Path(settings.DOWNLOADS_DIR)
            downloads_dir.mkdir(parents=True, exist_ok=True)
            
            # Construct storage path and local path
            storage_path = f"{storage_folder}/{filename}"
            local_path = downloads_dir / filename
            
            # Get blob from storage
            blob = bucket.blob(storage_path)
            
            # Check if file exists in storage
            if not blob.exists():
                return {
                    "status": "error",
                    "error": f"File {storage_path} not found in storage",
                    "file_path": None
                }
            
            # Download the file
            blob.download_to_filename(str(local_path))
            
            return {
                "status": "success",
                "file_path": str(local_path),
                "storage_path": storage_path,
                "message": f"File downloaded successfully to {local_path}"
            }
            
        except Exception as e:
            logger.error(f"Error downloading file: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "file_path": None
            }

    @staticmethod
    async def upload_file(file_path: str, destination_path: str) -> Dict[str, Any]:
        """
        Upload a file to Firebase Storage with improved handling for large files
        """
        try:
            blob = bucket.blob(destination_path)

            # Set chunk size to 5MB for resumable uploads
            blob.chunk_size = 5 * 1024 * 1024  # 5MB

            # Use the standard retry object from google.api_core
            from google.api_core import retry

            # Upload with extended timeout
            blob.upload_from_filename(
                file_path,
                timeout=600,  # 10 minutes
                retry=retry.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retry.if_transient_error
                )
            )

            return {
                "status": "success",
                "storage_path": destination_path,
                "public_url": blob.public_url
            }

        except Exception as e:
            logger.error(f"Error uploading file: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def delete_file(file_path: str) -> Dict[str, Any]:
        """
        Delete a file from Firebase Storage
        """
        try:
            blob = bucket.blob(file_path)
            if not blob.exists():
                return {
                    "status": "error",
                    "error": f"File {file_path} not found in storage"
                }
                
            blob.delete()
            return {
                "status": "success",
                "message": f"File {file_path} deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting file: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def delete_local_file(file_path: str | Path) -> Dict[str, Any]:
        """
        Delete a file from any local directory
        Args:
            file_path: Full path to the file (can be string or Path object)
        Returns:
            Dictionary containing status and message
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return {
                    "status": "error",
                    "error": f"File not found at path: {file_path}",
                    "file_path": str(file_path)
                }
            
            os.remove(file_path)
            return {
                "status": "success",
                "message": f"File deleted successfully from: {file_path}",
                "file_path": str(file_path)
            }
            
        except Exception as e:
            logger.error(f"Error deleting local file: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "file_path": str(file_path) if 'file_path' in locals() else None
            }

    async def get_permanent_url(self, storage_path: str) -> str:
        """Generate a permanent (non-expiring) URL for a file in storage."""
        try:
            logger.info(f"Generating permanent URL for: {storage_path}")
            
            # Get bucket reference
            bucket = storage.bucket()
            blob = bucket.blob(storage_path)
            
            if not blob.exists():
                logger.error(f"Blob does not exist: {storage_path}")
                return None
            
            # Generate direct public URL without modifying ACL
            # Format: https://storage.googleapis.com/BUCKET_NAME/OBJECT_PATH
            bucket_name = bucket.name
            encoded_path = storage_path.replace("/", "%2F")
            public_url = f"https://storage.googleapis.com/{bucket_name}/{encoded_path}"
            
            logger.info(f"Generated public URL: {public_url}")
            return public_url
            
        except Exception as e:
            logger.error(f"Error generating permanent URL: {str(e)}", exc_info=True)
            return None
