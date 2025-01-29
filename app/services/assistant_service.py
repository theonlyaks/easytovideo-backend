from typing import Dict, Any
from openai import AsyncOpenAI
import json

async def get_assistant_response(
    api_key: str,
    assistant_id: str,
    input_message: str,
    thread_id: str = None,
) -> Dict[str, Any]:
    client = AsyncOpenAI(api_key=api_key)

    # Create a new thread if not provided
    if not thread_id:
        thread = await client.beta.threads.create()
        thread_id = thread.id
    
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
    while True:
        run_status = await client.beta.threads.runs.retrieve(
            thread_id=thread_id,
            run_id=run.id
        )
        if run_status.status == 'completed':
            break
    
    # Get messages
    messages = await client.beta.threads.messages.list(
        thread_id=thread_id
    )
    
    # Return the latest assistant response
    for message in messages.data:
        if message.role == "assistant":
            try:
                # Parse the response as JSON
                response_text = message.content[0].text.value
                response_json = json.loads(response_text)
                return {
                    "response": response_json,
                    "thread_id": thread_id
                }
            except json.JSONDecodeError:
                # Fallback to raw text if not valid JSON
                return {
                    "response": response_text,
                    "thread_id": thread_id
                }
    
    return {"error": "No response from assistant", "thread_id": thread_id}
