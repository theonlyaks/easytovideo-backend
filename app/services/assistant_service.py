from typing import Dict, Any
from openai import AsyncOpenAI
import json
from app.utils.logger import get_logger

logger = get_logger(__name__)

async def get_assistant_response(
    api_key: str,
    assistant_id: str,
    input_message: str,
    thread_id: str = None,
    max_retries: int = 5
) -> Dict[str, Any]:
    client = AsyncOpenAI(api_key=api_key)
    
    for attempt in range(max_retries):
        try:
            # Create a new thread if not provided
            if not thread_id:
                thread = await client.beta.threads.create()
                thread_id = thread.id
                logger.info(f"Created new thread: {thread_id}")
            
            # Add message to thread
            await client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=input_message
            )
            
            # Run the assistant
            run = await client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=assistant_id
            )
            
            # Wait for completion
            check_count = 0
            while True:
                check_count += 1
                run_status = await client.beta.threads.runs.retrieve(
                    thread_id=thread_id,
                    run_id=run.id
                )
                logger.info(f"Attempt {attempt + 1}, Check #{check_count} - Run {run.id} status: {run_status.status}")
                
                if run_status.status == 'completed':
                    # Get messages and return response
                    messages = await client.beta.threads.messages.list(thread_id=thread_id)
                    for message in messages.data:
                        if message.role == "assistant":
                            try:
                                response_text = message.content[0].text.value
                                response_json = json.loads(response_text)
                                return {"response": response_json, "thread_id": thread_id}
                            except json.JSONDecodeError:
                                return {"response": response_text, "thread_id": thread_id}
                    
                    return {"error": "No response from assistant", "thread_id": thread_id}
                
                elif run_status.status in ['failed', 'cancelled', 'expired']:
                    logger.error(f"Attempt {attempt + 1}: Run {run.id} ended with status: {run_status.status}")
                    break  # Break inner loop to try again
                    
            if attempt < max_retries - 1:
                logger.info(f"Retrying... ({attempt + 2}/{max_retries})")
                continue
                
        except Exception as e:
            logger.error(f"Attempt {attempt + 1} failed with error: {str(e)}")
            if attempt == max_retries - 1:
                return {"error": str(e), "thread_id": thread_id}
    
    return {"error": "All retry attempts failed", "thread_id": thread_id}
