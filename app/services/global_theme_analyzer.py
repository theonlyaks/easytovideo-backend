import json
from random import random
from typing import Dict, Callable
import openai

class GlobalThemeAnalyzer:
    def __init__(self):
        self.global_theme = ""
        self.theme_rules = {
            "max_characters": 2,
            "style_consistency": 0.85,
            "color_variance": 0.15
        }

    async def analyze_transcript(self, full_text: str, get_completion_fn: Callable, model: str, api_key: str) -> dict:
        """Create unified visual theme from full transcript"""
        prompt = f"""Analyze this video transcript and create visual guidelines. Respond in JSON format:

        {full_text}

        Please provide a JSON response with the following structure:
        {{
            "context": {{
                "primary_keywords": ["keyword1", "keyword2", "keyword3"],
                "visual_style": "description here",
                "color_palette": ["color1", "color2", "color3", "color4", "color5"],
                "recurring_motifs": ["motif1", "motif2", "motif3"],
                "main_characters": ["character1", "character2"],
                "persistent_effects": "effects description",
                "transition_logic": "transition rules",
                "text_animation": "animation style"
            }}
        }}"""

        messages = [
            {"role": "system", "content": "You are a visual theme analyzer. Always respond in valid JSON format with a 'context' wrapper."},
            {"role": "user", "content": prompt}
        ]

        response = await get_completion_fn(
            api_key=api_key,
            messages=messages,
            model=model
        )

        # Handle the response whether it's a string or dict
        response_content = response.get('response', '{"context":{}}')
        if isinstance(response_content, dict):
            response_content = json.dumps(response_content)
            
        theme = json.loads(response_content)
        self.global_theme = theme.get('context', {})
        return self.global_theme

    def process_prompt(self, segment_text: str) -> str:
        """Modify segment prompt to match global theme"""
        base_prompt = f"Create image for: {segment_text}"

        return f"{base_prompt}Constraints:{self.global_theme}"


