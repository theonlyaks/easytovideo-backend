import json
from typing import List, Dict
import random

class ViralEngine:
    def __init__(self):
        self.theme_data = {}
        self.trend_cache = self._load_trend_data()

        # Core configuration
        self.rules = {
            "max_duration": 5.0,
            "min_duration": 1.2,
            "layout_rotation": ["full_screen", "split_screen", "centered_square"],
            "asset_rules": {
                "ai_image": {"max_use": 3, "min_duration": 1.5},
                "stock_photo": {"max_use": 2, "min_duration": 2.0},
                "stock_video": {"max_use": 4, "min_duration": 3.0},
                "original_clip": {"max_use": 2, "min_duration": 2.8}
            },
            "transition_matrix": {
                "high": ["glitch", "zoom", "split_reveal"],
                "medium": ["light_leak", "pixel_dissolve"],
                "low": ["curtain", "wipe", "page_turn"]
            },
            "anti_repetition": {
                "layout": 2,  # No repeat within 2 segments
                "asset": 3,  # No repeat within 3 segments
                "transition": 2
            }
        }

        self.sound_rules = {
            'high': ['flash_whoosh_swoosh'],
            'medium': ['bubble_pop'],
            'low': ['mouse_click']
        }

    def process_segment(self, raw_segment: Dict, previous_processed_segments: List[Dict] = None) -> List[Dict]:
        """Process segment with full historical context"""
        previous = previous_processed_segments or []
        processed_segments = []

        # 1. Segment splitting system
        base_segments = self._split_long_segments(raw_segment)

        for seg in base_segments:
            # 2. Create processing context
            print(f"qeq{seg}")
            full_context = previous + processed_segments

            # 3. Core decision pipeline
            seg = self._apply_defaults(seg)
            print(f"qe2q{seg}")

            seg = self._determine_asset(seg, full_context)
            print(f"qewe2q{seg}")

            seg = self._select_layout(seg, full_context)
            print(f"qew121e2q{seg}")

            seg = self._calculate_transition(seg, full_context)
            print(f"qew12321e2q{seg}")

            # seg = self._optimize_keyword_sequence(seg, full_context)  # Add this line

            seg = self._optimize_virality(seg, full_context)

            # 4. Maintain cross-segment consistency
            # seg = self._maintain_theme(seg, full_context)

            # 5. Validate and store
            validated = self._validate_output(seg)
            processed_segments.append(validated)

        return processed_segments

    """ Core Decision Layers """

    def _determine_asset(self, segment: Dict, context: List[Dict]) -> Dict:
        """Asset selection with historical awareness"""
        # Duration-based priority
        duration = segment['duration']
        if duration < 2.5:
            candidates = ['ai_image', 'stock_photo']
        elif 2.5 <= duration < 4:
            candidates = ['stock_video', 'original_clip']
        else:
            candidates = ['original_clip', 'stock_video']

        # Anti-repetition check
        recent_assets = [s['asset_type'] for s in context[-self.rules['anti_repetition']['asset']:]]
        candidates = [c for c in candidates if c not in recent_assets]

        segment['asset_type'] = candidates[0] if candidates else random.choice(list(self.rules['asset_rules'].keys()))
        return segment

    def _select_layout(self, segment: Dict, context: List[Dict]) -> Dict:
        """Layout selection preventing consecutive repeats"""
        # Get forbidden layouts from recent history
        forbidden_layouts = [s['layout'] for s in context[-self.rules['anti_repetition']['layout']:]]

        # Intent-based priority
        intent_map = {
            "howto": "split_screen",
            "story": "full_screen",
            "cta": "centered_square",
            "joke": "centered_square"
        }
        priority = intent_map.get(segment['intent'], None)

        # Filter valid layouts
        valid = [l for l in self.rules['layout_rotation'] if l not in forbidden_layouts]

        if priority and priority in valid:
            segment['layout'] = priority
        else:
            segment['layout'] = random.choice(valid) if valid else self.rules['layout_rotation'][0]

        return segment

    def _calculate_transition(self, segment: Dict, context: List[Dict]) -> Dict:
        print(f"qqewewewewe{segment}")

        """Transition logic using previous segment reference"""
        if not context:
            segment['transition'] = random.choice(self.rules['transition_matrix'][segment['hook_score']])
            return segment

        prev_segment = context[-1]
        transition_rules = {
            ('full_screen', 'split_screen'): 'curtain',
            ('split_screen', 'centered_square'): 'glitch',
            ('centered_square', 'full_screen'): 'dolly_zoom',
            'default': random.choice(self.rules['transition_matrix'][segment['hook_score']])
        }

        layout_pair = (prev_segment['layout'], segment['layout'])
        segment['transition'] = transition_rules.get(layout_pair, transition_rules['default'])
        return segment

    def _optimize_keyword_sequence(self, segment: Dict, context: List[Dict]) -> Dict:
        """
        Optimizes first keyword to avoid repetition with first keywords of previous 4 segments.
        Picks keyword that hasn't been used as first element recently.
        """
        if not context or not segment.get('search_keywords'):
            return segment

        current_keywords = segment.get('search_keywords', [])
        if isinstance(current_keywords, str):
            current_keywords = [current_keywords]

        # Get first keywords from last 4 segments
        last_segments = context[-4:] if len(context) >= 4 else context
        previous_first_keywords = [
            seg.get('search_keywords', [])[0]
            for seg in last_segments
            if seg.get('search_keywords')
        ]

        # If current first keyword was used recently as first keyword
        if current_keywords[0] in previous_first_keywords:
            # Find keyword that hasn't been used as first recently
            for keyword in current_keywords:
                if keyword not in previous_first_keywords:
                    # Reorder to put this keyword first
                    current_keywords.remove(keyword)
                    current_keywords.insert(0, keyword)
                    break
            else:
                # If all keywords were used recently, use the one used longest ago
                for prev_keyword in previous_first_keywords[::-1]:  # Check from oldest to newest
                    if prev_keyword in current_keywords:
                        current_keywords.remove(prev_keyword)
                        current_keywords.insert(0, prev_keyword)
                        break

            segment['search_keywords'] = current_keywords

        return segment
    """ Viral Optimization """

    def _optimize_virality(self, segment: Dict, context: List[Dict]) -> Dict:
        possible_sound_effects = self.sound_rules[segment['hook_score']]
        if context:
            recent_segments = context[-2:] if len(context) >= 2 else context
            recent_sound_effects = [s.get('sound_effect') for s in recent_segments]
            if any(effect not in [None, ""] for effect in recent_sound_effects):
                segment['sound_effect'] = None  # No sound effect
            else:
                segment['sound_effect'] = random.choice(possible_sound_effects)
        else:
            segment['sound_effect'] = random.choice(possible_sound_effects)
        return segment

    """ Helper Methods """

    def _split_long_segments(self, segment: Dict) -> List[Dict]:
        """Split segments exceeding max duration"""
        if segment['duration'] <= self.rules['max_duration']:
            return [segment]

        num_splits = max(2, int(segment['duration'] // 3))
        split_duration = round(segment['duration'] / num_splits, 2)

        return [{
            **segment,
            "duration": split_duration,
            "is_subsegment": True
        } for _ in range(num_splits)]

    def _maintain_theme(self, segment: Dict, context: List[Dict]) -> Dict:
        """Ensure visual consistency across segments"""
        if not self.theme_data and context:
            self.theme_data = {
                "style": context[0].get('style', 'cyberpunk'),
                "color_palette": context[0].get('color_palette', 'neon')
            }

        if 'ai_image_prompt' in segment:
            segment['ai_image_prompt'] = (
                f"{self.theme_data['style']} style {segment['ai_image_prompt']} "
                f"using {self.theme_data['color_palette']} palette"
            )
        return segment

    def _validate_output(self, segment: Dict) -> Dict:
        """Ensure required fields with defaults while preserving all input fields"""
        defaults = {
            "duration": lambda x: round(x['duration'], 2),
            "intent": "fact",
            "sentiment": "neutral",
            "tone": ["casual"],
            "pacing": "moderate",
            "hook_score": "medium",
            "search_keywords": [],
            "asset_type": "ai_image",
            "layout": "full_screen",
            "transition": "pixel_dissolve",
            "sound_effect": "bubble_pop",
            "ai_image_prompt": ""
        }

        # Create output with all original fields
        output = segment.copy()
        
        # Only apply defaults for missing required fields
        for key, default_value in defaults.items():
            if key not in output:
                output[key] = default_value
            elif callable(default_value):
                output[key] = default_value(segment)

        return output

    def _load_trend_data(self):
        return {
            "keywords": ["viralhack", "algorithmsecret", "trendingreel"],
            "sounds": ["glitch_transition", "synth_rise"]
        }

    def _apply_defaults(self, segment: Dict) -> Dict:
        """Fill missing required fields"""
        defaults = {
            "sentiment": "neutral",
            "tone": ["casual"],
            "pacing": "moderate",
            "hook_score": "medium",
            "search_keywords": [],
            "ai_image_prompt": ""
        }
        for key, val in defaults.items():
            if key not in segment:
                segment[key] = val
        return segment

    def process_all_segments(self, segments: List[Dict]) -> List[Dict]:
        """Process all segments with proper context handling"""
        processed_segments = []

        for segment in segments:
            # Pass previous processed segments for context
            output = self.process_segment(segment, processed_segments)
            processed_segments.extend(output)

        return processed_segments


# Input Segments
segments = [
    {
        "duration": 3.1,
        "intent": "howto",
        "sentiment": "neutral",
        "tone": ["casual"],
        "pacing": "moderate",
        "hook_score": "high",
        "search_keywords": ["TikTok growth", "viralhack"],
        "asset_type": "original_clip",
        "layout": "split_screen",
        "transition": "glitch",
        "sound_effect": "flash_whoosh_swoosh",
        "ai_image_prompt": "cyberpunk style using neon palette"
    },
    {
        "duration": 4.1,
        "intent": "howto",
        "sentiment": "neutral",
        "tone": ["casual"],
        "pacing": "moderate",
        "hook_score": "high",
        "search_keywords": ["TikTok growth", "viralhack"],
        "asset_type": "original_clip",
        "layout": "split_screen",
        "transition": "glitch",
        "sound_effect": "flash_whoosh_swoosh",
        "ai_image_prompt": "cyberpunk style using neon palette"
    },
]

# Process all segments
engine = ViralEngine()
final_output = engine.process_all_segments(segments)

# Print final output
print(json.dumps(final_output, indent=2))