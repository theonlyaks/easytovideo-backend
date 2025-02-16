import json
import asyncio
from app.utils.logger import get_logger
from app.utils.segments import get_segment_context

logger = get_logger(__name__)

async def process_single_segment(segment: dict, get_completion_fn, model: str, api_key: str, context: dict) -> dict:
    """Helper function to process a single segment with context"""
    system_prompt = """Act as a Viral Video Neuroscientist specializing in short-form content. Analyze each video segment through 5 lenses (all fields must be in English):

1. **Psychological Hook Analysis** 
2. **Cross-Platform Trend Alignment**
3. **Emotional Story Arc Mapping**
4. **Sensory Impact Optimization**
5. **Retention Flow Engineering**


Generate COMPLETE assets for video editors with strict JSON format. (all fields must be in English):
{
  "duration": "<SEGMENT_DURATION_IN_SECONDS>",
  "intent": "<PREDEFINED_INTENT>",
  "sentiment": "<PREDEFINED_	>",
  "tone": ["<PREDEFINED_TONE>", ...],
  "pacing": "<PREDEFINED_PACING>",
  "hook_score": "<PREDEFINED_HOOK_SCORE>",
  "search_keywords": ["keyword1", "keyword2","keyword3","keyword4"],
  "ai_image_prompt": "<PROMPT_FOR_AI_IMAGE_GENERATION_IN_ENGLISH>",
  "sound_effect": "<PREDEFINED_SOUND_EFFECT>",
  "transition": "<TRANSITION_NAME>"
}

Rules:
1. **Duration**: Calculate as `end` - `start` from the segment input. Add to output.
3. **search_keywords**: Mix concrete & abstract terms for stock search. Provide 3–5 keywords to avoid repetition.
4. **AI Image Prompt**: Generate a vivid, context-aware description for AI tools like DALL·E. Must comply with DALL-E content policy.
5. Use neighboring segments (previous 2 and next 2) for context.
6. **Sound Effects**: Choose the most appropriate sound effect based on the segment content and context
7. **Transition**: Select the most appropriate transition based on scene content, mood, and pacing. Create visual rhythm
8. **Language:** All output fields must be in English regardless of input language



Predefined Values:
- Intent: ["fact", "story", "question", "opinion", "joke", "howto", "inspirational", "cta"]
- Sentiment: ["positive", "neutral", "negative"]
- Tone: ["urgent", "humorous", "technical", "emotional", "casual", "authoritative"]
- Pacing: ["slow", "moderate", "fast"]
- Hook Score: ["low", "medium", "high"]
- Sound Effects: ["bubble_pop", "flash_whoosh_swoosh", "mouse_click", "shine_ding"]
- Transitions: ["page_turn", "pixel_dissolve", "light_leak", "ripple", "wipe", "zoom", "glitch", "split_reveal", "dolly_zoom", "curtain"]

Example Segment:
Text: "The Great Molasses Flood occurred in Boston on January 15th, 1919."
Context:
- Previous Segments: "A massive tank holding 2.3 million gallons of molasses..."
- Next Segments: "The disaster killed 21 people and injured 150."
Output:
{
  "duration": 6.72,
  "intent": "fact",
  "sentiment": "neutral",
  "tone": ["urgent"],
  "pacing": "moderate",
  "hook_score": "medium",
  "search_keywords": ["industrial disaster", "molasses flood", "Boston history"],
"ai_image_prompt": "A massive tank bursting, flooding a historic Boston street with molasses, people running in panic, early 20th-century setting, dramatic lighting",
  "sound_effect": "bubble_pop",
"transition": "ripple"
} 
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"""
Please analyze this segment in its narrative context:

Current Segment: {json.dumps(segment, indent=2)}

Context:
Previous lines:
1. "{context['previous'][0]}"
2. "{context['previous'][1]}"

Following lines:
1. "{context['next'][0]}"
2. "{context['next'][1]}"

Consider how this segment fits into the overall narrative flow, using both previous and upcoming context.
Provide complete analysis in JSON format.
"""}
    ]
    
    logger.info(f"Sending prompt for segment {segment['id']}:\n{messages[1]['content']}")
    
    response = await get_completion_fn(
        api_key=api_key,
        messages=messages,
        model=model
    )
    
    logger.info(f"Received response for segment {segment['id']}: {response.get('response', '')}")
    
    if isinstance(response.get('response'), dict):
        response_data = response['response']
        for key, value in response_data.items():
            segment[key] = value
    else:
        segment['ai_effects'] = response.get('response', '')
    
    return segment

async def process_segments_with_assistant(
    segments: list,
    get_completion_fn,
    model: str,
    api_key: str
) -> list:
    """Process segments in parallel with chat completion"""
    tasks = []
    
    for i, segment in enumerate(segments):
        context = get_segment_context(segments, i)
        tasks.append(
            process_single_segment(
                segment=segment,
                get_completion_fn=get_completion_fn,
                model=model,
                api_key=api_key,
                context=context
            )
        )
    
    processed_segments = await asyncio.gather(*tasks)
    return processed_segments
