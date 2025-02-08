from app.services.firebase_service import FirebaseService
from app.utils.logger import get_logger
from google.cloud import firestore as firestore_types

logger = get_logger(__name__)

class CreditService:
    def __init__(self):
        self.firebase_service = FirebaseService()

    async def check_credits(self, user_id: str) -> bool:
        """
        Check if user has enough credits (at least 1)
        Returns: True if user has enough credits, False otherwise
        """
        try:
            user_doc = await self.firebase_service.get_doc_by_id(
                collection_name="credits",
                doc_id=user_id
            )
            
            if user_doc:
                current_credits = user_doc.get("data", {}).get("credit", 0)
                return current_credits >= 1
            return False
        except Exception as credit_error:
            logger.error(f"Failed to check credits for user {user_id}: {str(credit_error)}")
            return False

    async def restore_credit_on_failure(self, user_id: str) -> None:
        """
        Restore one credit to user account when a project fails
        Only restores if current credits is not 0 (prevents negative credits)
        """
        try:
            user_doc = await self.firebase_service.get_doc_by_id(
                collection_name="credits",
                doc_id=user_id
            )
            
            if user_doc:
                current_credits = user_doc.get("data", {}).get("credit", 0)
                # Only restore credit if it's not already 0

                await self.firebase_service.update_doc(
                    collection_name="credits",
                    doc_id=user_id,
                    data={
                        "credit": current_credits + 1,
                        "updatedAt": firestore_types.SERVER_TIMESTAMP
                    }
                )
                logger.info(f"Restored 1 credit to user {user_id} due to project failure")

        except Exception as credit_error:
            logger.error(f"Failed to restore credit for user {user_id}: {str(credit_error)}")
