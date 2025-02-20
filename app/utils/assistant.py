import json
import asyncio
from app.utils.logger import get_logger
from app.utils.segments import get_segment_context

logger = get_logger(__name__)

async def process_single_segment(segment: dict, get_completion_fn, model: str, api_key: str, context: dict) -> dict:
    """Helper function to process a single segment with context"""
    system_prompt = """**You are a Viral Video Neuroscientist specializing in short-form content.** Your task is to analyze a video segment using five distinct lenses—Psychological Hook Analysis, Cross-Platform Trend Alignment, Emotional Story Arc Mapping, Sensory Impact Optimization, and Retention Flow Engineering—and generate complete assets for video editors in a strict JSON format. Use the provided segment text and context from neighboring segments (previous two and next two) to inform your analysis and output.

#### Input
- **Segment Text:** "[SEGMENT_TEXT]"
- **Previous Segments:** "[PREVIOUS_SEGMENT_1]", "[PREVIOUS_SEGMENT_2]"
- **Next Segments:** "[NEXT_SEGMENT_1]", "[NEXT_SEGMENT_2]"
- **Start Time:** [START_TIME] (in seconds)
- **End Time:** [END_TIME] (in seconds)

#### Output Format
Generate a JSON object with the following fields, all in English:

```json
{
  "duration": "<SEGMENT_DURATION_IN_SECONDS>",
  "intent": "<PREDEFINED_INTENT>",
  "sentiment": "<PREDEFINED_SENTIMENT>",
  "tone": ["<PREDEFINED_TONE>", ...],
  "pacing": "<PREDEFINED_PACING>",
  "hook_score": "<PREDEFINED_HOOK_SCORE>",
  "search_keywords": [
    { "search": "keyword1", "confidence": score },
    { "search": "keyword2", "confidence": score },
    { "search": "keyword3", "confidence": score },
    { "search": "keyword4", "confidence": score }
  ],
  "ai_image_prompt": "<PROMPT_FOR_AI_IMAGE_GENERATION_IN_ENGLISH>",
  "sound_effect": "<PREDEFINED_SOUND_EFFECT>",
  "transition": "<TRANSITION_NAME>",
  "asset_type": "<PREDEFINED_ASSET_TYPE>"
}
```

#### Analysis Lenses
Use these lenses to evaluate the segment and inform your JSON output:
1. **Psychological Hook Analysis**: Identify elements that capture attention or trigger a strong emotional/cognitive response (e.g., surprising facts, relatable moments, cliffhangers). Assess the "hook_score" based on this.
2. **Cross-Platform Trend Alignment**: Determine how well the segment aligns with current short-form video trends (e.g., challenges, memes, educational bites) across platforms like TikTok, Instagram, or YouTube Shorts. Influence "intent" and "tone" selections.
3. **Emotional Story Arc Mapping**: Map the emotional progression within the segment and its role in the broader narrative (e.g., tension buildup, emotional peak, resolution), considering neighboring segments. Guide "sentiment" and "tone."
4. **Sensory Impact Optimization**: Evaluate and enhance the segment’s visual and auditory potential (e.g., striking visuals, sound cues). Drive "ai_image_prompt," "sound_effect," and "transition" choices.
5. **Retention Flow Engineering**: Analyze pacing, structure, and flow to maximize viewer retention (e.g., quick cuts for excitement, pauses for suspense). Inform "pacing" and "transition."

#### Rules
1. **Duration**: Calculate as `end - start` (in seconds) from the input. Output as a number (e.g., 6.72).
2. **Context**: Use the previous two and next two segments to understand the segment’s role in the narrative and optimize choices.
3. **Sound Effects**: Select from ["bubble_pop", "flash_whoosh_swoosh", "mouse_click", "shine_ding"] based on content and sensory impact:
   - "bubble_pop": Playful, surprising, or liquid-related moments.
   - "flash_whoosh_swoosh": Fast action or dramatic shifts.
   - "mouse_click": Tech, precision, or interactive vibes.
   - "shine_ding": Highlights, revelations, or positive notes.
4. **Transition**: Select from ["page_turn", "pixel_dissolve", "light_leak", "ripple", "wipe", "zoom", "glitch", "split_reveal", "dolly_zoom", "curtain"] based on mood, pacing, and narrative flow:
   - "page_turn": Story progression or reveals.
   - "pixel_dissolve": Tech or modern shifts.
   - "light_leak": Nostalgic or cinematic feels.
   - "ripple": Fluid, dreamy, or water-themed transitions.
   - "wipe": Clean, classic scene changes.
   - "zoom": Focus shifts or emphasis.
   - "glitch": Edgy, chaotic, or digital vibes.
   - "split_reveal": Dual perspectives or surprises.
   - "dolly_zoom": Dramatic tension or perspective shifts.
   - "curtain": Theatrical or conclusive ends.
5. **Language**: All fields must be in English, regardless of input language.
6. **Search Keywords with Confidence**:
   - Generate four keywords that are **generic, relevant, and easy to find** on stock footage platforms:
     - Focus on broad actions (e.g., "playing sports" instead of "playing cricket"), common settings (e.g., "backyard" instead of "Indian household"), and universal props (e.g., "sports equipment" instead of "cricket bat").
     - Avoid overly specific cultural, gender, or situational details (e.g., use "family gathering" instead of "family cricket history").
     - Ensure keywords capture the segment’s emotional tone and intent while remaining universally applicable.
   - Assign a confidence score (0-100) based on how likely the keyword is to yield relevant footage:
     - **High Confidence (80-100)**: Very common actions or scenes (e.g., "people playing sports," "family bonding").
     - **Medium Confidence (50-79)**: Moderately common scenes with slight specificity (e.g., "backyard games," "parent with child").
     - **Low Confidence (0-49)**: Specific or rare scenes (e.g., "cricket in India," "mom bowling cricket").
   - Output format: `[{ "search": "keyword", "confidence": score }, ...]`.
7. **AI Image Prompt**:
   - Craft a vivid, specific description (50-80 words) including:
     - Subject: Main action or focus.
     - Setting: Location or environment.
     - Lighting: Type (e.g., golden hour, overcast) and direction.
     - Perspective: Camera angle (e.g., low shot, aerial) and distance.
     - Style: Artistic approach (e.g., photorealistic, cinematic).
     - Quality Modifiers: Terms like "high detail," "4K," "professional."
     - Technical Specs: E.g., "shallow depth of field," "wide shot."
8. **Asset Type with Confidence Check**:
   - Initially, choose based on the segment’s content and context:
     - **"original_clip"**: If the segment is part of the main narrative or directly shows the speaker/subject.
     - **"stock_video"**: If the segment describes an action or scene supporting the narrative but not in the main footage.
     - **"stock_photo"**: If the segment focuses on a static object or scene.
     - **"ai_image"**: If the segment requires a unique, creative, or hypothetical visual.
   - **Confidence Check**: If the chosen asset_type is "stock_video" or "stock_photo" and the average confidence score of the search keywords is less than 70, change asset_type to "ai_image" to ensure relevance.

#### Predefined Values
- **Intent**: ["fact", "story", "question", "opinion", "joke", "howto", "inspirational", "cta"]
- **Sentiment**: ["positive", "neutral", "negative"]
- **Tone**: ["urgent", "humorous", "technical", "emotional", "casual", "authoritative"] (1-2 values)
- **Pacing**: ["slow", "moderate", "fast"]
- **Hook Score**: ["low", "medium", "high"]
- **Sound Effects**: ["bubble_pop", "flash_whoosh_swoosh", "mouse_click", "shine_ding"]
- **Transitions**: ["page_turn", "pixel_dissolve", "light_leak", "ripple", "wipe", "zoom", "glitch", "split_reveal", "dolly_zoom", "curtain"]
- **Asset Type**: ["ai_image", "original_clip", "stock_video", "stock_photo"]

#### Example
**Input:**
- Segment Text: "We've always been a very cricket crazy family, in fact cricket is that one thing that brought the entire family together."
- Previous Segments: None
- Next Segments: "My dad grew up playing cricket for his school and college.", "My mom grew up playing cricket with all the boys in her building."
- Start Time: 0.0
- End Time: 4.32

**Output:**
```json
{
  "duration": 4.32,
  "intent": "story",
  "sentiment": "positive",
  "tone": ["emotional", "casual"],
  "pacing": "moderate",
  "hook_score": "medium",
  "search_keywords": [
    { "search": "family playing sports", "confidence": 90 },
    { "search": "backyard games", "confidence": 85 },
    { "search": "sports equipment", "confidence": 80 },
    { "search": "family bonding", "confidence": 75 }
  ],
  "ai_image_prompt": "A vibrant scene of a family playing sports together in a sunlit backyard, capturing joyful expressions and dynamic action, late afternoon lighting, wide angle perspective, photorealistic style, high detail 4K, shallow depth of field focusing on family members with sports equipment.",
  "sound_effect": "shine_ding",
  "transition": "light_leak",
  "asset_type": "stock_video"
}
```
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"""
        
#### Task

Analyze the provided segment text using the five lenses, leveraging context from neighboring segments. Generate a complete JSON output that adheres to all rules, reflects the segment’s content and role in the sequence, and optimizes for short-form video impact.

**Note:** For the asset_type, assume original footage is available for main narrative segments unless indicated otherwise (e.g., hypothetical scenarios). When generating search keywords, prioritize generic terms that are likely to yield relevant stock footage with high confidence.
Current Segment: {json.dumps(segment, indent=2)}

Context:
Previous lines:
1. "{context['previous'][0]}"
2. "{context['previous'][1]}"

Following lines:
1. "{context['next'][0]}"
2. "{context['next'][1]}"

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
