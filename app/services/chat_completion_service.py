from typing import Dict, Any
from openai import AsyncOpenAI
import json
from app.utils.logger import get_logger

logger = get_logger(__name__)

async def get_chat_completion(
    api_key: str,
    messages: list,
    max_retries: int = 5,
    model: str = "gpt-4-1106-preview"
) -> Dict[str, Any]:
    """Get completion from OpenAI Chat API"""
    client = AsyncOpenAI(api_key=api_key)
    
    for attempt in range(max_retries):
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={ "type": "json_object" }
            )
            
            try:
                response_json = json.loads(response.choices[0].message.content)
                return {"response": response_json}
            except json.JSONDecodeError:
                return {"response": response.choices[0].message.content}
                
        except Exception as e:
            logger.error(f"Attempt {attempt + 1} failed with error: {str(e)}")
            if attempt == max_retries - 1:
                return {"error": str(e)}
    
    return {"error": "All retry attempts failed"}
