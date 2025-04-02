from app.services.firebase_service import FirebaseService
from app.utils.logger import get_logger
import time

logger = get_logger(__name__)

class SubscriptionService:
    def __init__(self):
        self.firebase_service = FirebaseService()
    
    async def check_subscription_status(self, user_id: str) -> bool:
        """
        Check if user has an active subscription
        Returns: True if user has an active subscription, False otherwise
        
        Queries the razorpay_subscriptions collection for active, authenticated,
        or cancelled subscriptions for the user.
        For cancelled subscriptions, checks if chargeAt timestamp has not expired.
        """
        try:
            # Query for active subscriptions
            subscription = await self.firebase_service.query_collection(
                collection_name="razorpay_subscriptions",
                filters=[
                    {"field": "userId", "op": "==", "value": user_id},
                    {"field": "status", "op": "in", "value": ["active", "authenticated", "cancelled"]}
                ],
                order_by=[{"field": "createdAt", "direction": "desc"}],
                limit=1
            )
            
            # If no subscription found, return False
            if not subscription or len(subscription) == 0:
                return False
            
            # Get the subscription data
            sub_data = subscription[0].get("data", {})
            
            # If status is cancelled, check if chargeAt has expired
            if sub_data.get("status") == "cancelled":
                charge_at = sub_data.get("chargeAt", 0)
                current_time = int(time.time())
                
                # If chargeAt is less than current time, subscription has expired
                if charge_at < current_time:
                    logger.info(f"User {user_id} has cancelled subscription that expired at {charge_at}")
                    return False
                    
                logger.info(f"User {user_id} has cancelled subscription that expires at {charge_at}")
            
            # Subscription is valid
            return True
            
        except Exception as e:
            logger.error(f"Error checking subscription status for user {user_id}: {str(e)}")
            # Default to no active subscription in case of error
            return False
