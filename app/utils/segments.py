from typing import List, Dict
from app.utils.logger import get_logger

logger = get_logger(__name__)

def clean_transcript_segments(segments: list) -> list:
    """Clean transcript segments to only keep essential fields"""
    return [{
        'id': segment['id'],
        'text': segment['text'],
        'start': segment['start'],
        'end': segment['end']
    } for segment in segments]

def get_segment_context(segments: List[Dict], current_index: int, context_window: int = 2) -> Dict:
    """Get previous 2 and next 2 segments as context"""
    # Get previous 2 segments
    prev_segments = segments[max(0, current_index - context_window):current_index]
    prev_text = [seg['text'] for seg in prev_segments]
    
    # Get next 2 segments
    next_segments = segments[current_index + 1:current_index + context_window + 1]
    next_text = [seg['text'] for seg in next_segments]
    
    # Pad with empty strings if not enough segments
    while len(prev_text) < 2:
        prev_text.insert(0, "")
    while len(next_text) < 2:
        next_text.append("")
    
    return {
        "previous": [
            prev_text[-2],
            prev_text[-1]
        ],
        "next": [
            next_text[0],
            next_text[1]
        ]
    }


def recommend_assets_and_layouts(current_segment: Dict, prev_segment: Dict) -> Dict:
    """Recommend assets and layouts based on segment analysis"""
    # Initialize scores with nested dictionaries for clarity
    scores = {
        "assets": {
            "original_clip": 0,
            "stock_photo": 0,
            "stock_video": 0,
            "ai_image": 0
        },
        "layouts": {
            "full_screen": 0,
            "split_screen": 0,
            "centered_square": 0
        }
    }

    # ========== CORE SCORING RULES ========== #

    # 1. Intent-based scoring
    intent_rules = {
        "fact": {"stock_video": 15, "full_screen": 10},
        "story": {"original_clip": 20, "ai_image": 12, "centered_square": 15},
        "question": {"split_screen": 18, "stock_photo": 10},
        "opinion": {"original_clip": 15, "split_screen": 12},
        "joke": {"ai_image": 18, "centered_square": 15, "humorous": 10},
        "howto": {"stock_video": 20, "split_screen": 18},
        "inspirational": {"ai_image": 25, "full_screen": 20},
        "cta": {"original_clip": 25, "full_screen": 22}
    }
    apply_rules(scores, intent_rules[current_segment["intent"]])

    # 2. Sentiment-based adjustments
    sentiment_weights = {
        "positive": {"stock_photo": 10, "centered_square": 8},
        "negative": {"ai_image": 12, "full_screen": -5},
        "neutral": {"stock_video": 8, "split_screen": 5}
    }
    apply_rules(scores, sentiment_weights[current_segment["sentiment"]])

    # 3. Tone-specific boosts
    tone_boosts = {
        "urgent": {"stock_video": 12, "full_screen": 15},
        "humorous": {"ai_image": 15, "centered_square": 12},
        "technical": {"split_screen": 18, "stock_video": 10},
        "emotional": {"original_clip": 15, "ai_image": 18},
        "casual": {"stock_photo": 12, "split_screen": 8},
        "authoritative": {"original_clip": 18, "full_screen": 15}
    }
    for tone in current_segment["tone"]:
        apply_rules(scores, tone_boosts.get(tone, {}))

    # 4. Pacing considerations
    pacing_rules = {
        "slow": {"ai_image": 10, "centered_square": 12},
        "moderate": {"split_screen": 10, "stock_photo": 8},
        "fast": {"stock_video": 15, "full_screen": 12}
    }
    apply_rules(scores, pacing_rules[current_segment["pacing"]])

    # 5. Hook score multipliers
    hook_impact = {
        "low": 0.8,
        "medium": 1.0,
        "high": 1.2
    }
    for key in scores["assets"]:
        scores["assets"][key] *= hook_impact[current_segment["hook_score"]]
    for key in scores["layouts"]:
        scores["layouts"][key] *= hook_impact[current_segment["hook_score"]]

    # 6. Entity-based logic
    entity_boost = {
        "brands": {"stock_video": 20, "full_screen": 15},
        "people": {"original_clip": 18, "split_screen": 12},
        "locations": {"stock_photo": 15, "centered_square": 10},
        "products": {"stock_video": 18, "split_screen": 15}
    }
    for entity in current_segment["entities"]:
        if entity["type"] in entity_boost:
            apply_rules(scores, entity_boost[entity["type"]])

    # ========== CONTEXTUAL RULES ========== #

    # 7. Anti-repetition system - Modified for single previous segment
    layout_history = []
    if prev_segment and 'recommendations' in prev_segment:
        for rec in prev_segment.get('recommendations', []):
            if isinstance(rec, dict) and 'layout' in rec:
                layout_history.append(rec['layout'])

    for layout, score in scores["layouts"].items():
        repeat_count = layout_history.count(layout) if layout_history else 0
        scores["layouts"][layout] -= repeat_count * 25  # 25% penalty per repeat

    # 8. AI image boost conditions
    if (not current_segment["entities"] or
            "abstract" in current_segment.get("keywords", []) or
            "emotional" in current_segment["tone"]):
        scores["assets"]["ai_image"] += 18

    # 9. Duration adjustments
    duration = current_segment["duration"]
    if duration > 10:
        scores["assets"]["stock_video"] -= 15
        scores["layouts"]["split_screen"] += 12
    elif duration > 5:
        scores["assets"]["ai_image"] += 8
        scores["layouts"]["centered_square"] += 10

    # ========== FINAL CALCULATION ========== #

    # Generate all possible combinations
    combinations = []
    for asset, a_score in scores["assets"].items():
        for layout, l_score in scores["layouts"].items():
            if is_valid_combination(asset, layout, current_segment):
                final_score = calculate_final_score(
                    a_score,
                    l_score,
                    asset,
                    layout,
                    prev_segment
                )
                combinations.append({
                    "asset": asset,
                    "layout": layout,
                    "score": final_score,
                    "reasons": generate_reasons(asset, layout, current_segment)
                })

    # Return top 3 unique combinations
    sorted_results = sorted(combinations, key=lambda x: x["score"], reverse=True)
    return deduplicate_results(sorted_results)[:3]


# Helper functions
def apply_rules(scores, rules):
    for category, value in rules.items():
        if category in scores["assets"]:
            scores["assets"][category] += value
        elif category in scores["layouts"]:
            scores["layouts"][category] += value


def is_valid_combination(asset, layout, segment):
    validation_rules = {
        ("stock_video", "split_screen"): len(segment["entities"]) > 0,
        ("ai_image", "split_screen"): False,
        ("stock_photo", "full_screen"): segment["duration"] < 6
    }
    return validation_rules.get((asset, layout), True)


def calculate_final_score(a_score, l_score, asset, layout, prev_segment):
    """Modified to handle single previous segment"""
    # Diversity bonus for novel combinations
    last_combos = []
    if prev_segment and 'recommendations' in prev_segment:
        recs = prev_segment.get('recommendations', [])
        last_combos = [(r.get('asset'), r.get('layout')) for r in recs if isinstance(r, dict)]

    diversity_bonus = 20 if (asset, layout) not in last_combos else 0
    return a_score + l_score + diversity_bonus


def deduplicate_results(results):
    seen = set()
    unique = []
    for r in results:
        key = (r["asset"], r["layout"])
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def generate_reasons(asset, layout, segment):
    reasons = []
    if asset == "ai_image" and not segment["entities"]:
        reasons.append("AI image recommended for abstract content")
    if layout == "split_screen" and "question" in segment["intent"]:
        reasons.append("Split screen ideal for interactive content")
    if "high" in segment["hook_score"] and layout == "full_screen":
        reasons.append("Full screen maximizes impact for high-engagement moments")
    return reasons

def process_segments_with_recommendations(segments: List[Dict]) -> List[Dict]:
    """Process full segment list with recommendations"""
    processed = []
    print(f"segments list {segments}")

    for idx, segment in enumerate(segments):
        try:
            # Get last 2 previous segments
            prev_segments = processed[-2:] if idx > 0 else []

            # Add duration if missing
            if 'duration' not in segment:
                segment['duration'] = segment['end'] - segment['start']

            # Get recommendations
            recommendations = recommend_assets_and_layouts(segment, prev_segments)

            # Add to processed segment
            processed_segment = {**segment, 'recommendations': recommendations}
            processed.append(processed_segment)

        except Exception as e:
            logger.error(f"Failed processing segment {idx}: {str(e)}")
            processed.append({**segment, 'recommendations': []})

    return processed
