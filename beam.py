from app.services.video_recommender import VideoRecommender
from typing import List, Dict
from app.utils.logger import get_logger

logger = get_logger(__name__)

a = [
    {
        'id': 0,
        'text': "imagine a 15-foot wave rushing through city streets but this wasn't water it",
        'start': 0.0,
        'end': 5.28000020980835,
        'duration': 5.28,
        'intent': 'story',
        'sentiment': 'negative',
        'tone': ['urgent', 'emotional'],
        'pacing': 'moderate',
        'hook_score': 'high',
        'entities': [{'type': 'products', 'keyword': 'molasses'}],
        'safe_keywords': ['molasses disaster', 'city streets'],
        'ai_image_prompt': 'A colossal 15-foot wave of molasses crashing through city streets, engulfing everything in its path, depicting urgency and chaos.'
    },
    {
        'id': 1,
        'text': 'was molasses January 15th a massive tank holding 2.3 millions of gallons of',
        'start': 5.28000020980835,
        'end': 12.0,
        'duration': 6.72,
        'intent': 'story',
        'sentiment': 'neutral',
        'tone': ['urgent', 'emotional'],
        'pacing': 'moderate',
        'hook_score': 'high',
        'entities': [{'type': 'products', 'keyword': 'molasses'}],
        'safe_keywords': ['molasses disaster', 'Boston event'],
        'ai_image_prompt': 'An extremely large tank poised to burst, spilling millions of gallons of molasses onto city streets, with the Boston skyline in the background on a clear January day',
    },
    {
        'id': 2,
        'text': 'molasses collapsed in Boston North End the sticky wave moved at 35 miles per',
        'start': 12.0,
        'end': 19.280000686645508,
        'duration': 7.28,
        'intent': 'story',
        'sentiment': 'neutral',
        'tone': ['urgent'],
        'pacing': 'fast',
        'hook_score': 'high',
        'entities': [
            {'type': 'locations', 'keyword': 'Boston'},
            {'type': 'products', 'keyword': 'molasses'}
        ],
        'safe_keywords': ['molasses disaster', 'North End', '35 mph'],
        'ai_image_prompt': 'A towering wave of molasses surging through the North End of Boston, engulfing buildings and a train in its sticky grip, as people flee in horror.',
    },
    {
        'id': 3,
        'text': 'hour crushing buildings lifting a train off its track and various things',
        'start': 19.280000686645508,
        'end': 26.1200008392334,
        'duration': 6.84,
        'intent': 'fact',
        'sentiment': 'neutral',
        'tone': ['urgent'],
        'pacing': 'fast',
        'hook_score': 'medium',
        'entities': [
            {'type': 'locations', 'keyword': 'Boston'},
            {'type': 'products', 'keyword': 'molasses'}
        ],
        'safe_keywords': ['train derailment', 'destruction', 'Boston disaster'],
        'ai_image_prompt': "A panicked scene of a train being lifted off its tracks and buildings being crushed by a giant wave of molasses in Boston's North End, with people fleeing in terror",
        'recommendations': []
    },
    {
        'id': 4,
        'text': 'the cleanup took weeks people said you should smell molasses in Boston streets',
        'start': 26.1200008392334,
        'end': 32.959999084472656,
        'duration': 6.84,
        'intent': 'fact',
        'sentiment': 'neutral',
        'tone': ['casual'],
        'pacing': 'moderate',
        'hook_score': 'low',
        'entities': [{'type': 'locations', 'keyword': 'Boston'}],
        'safe_keywords': ['cleanup operation', 'molasses odor'],
        'ai_image_prompt': 'Workers cleaning up the molasses-covered streets of the historic Boston North End, with traces of the sticky substance still evident, under a clear sky',
        'recommendations': []
    },
    {
        'id': 5,
        'text': 'for decades after today local joke that on hot summer day you can still catch a',
        'start': 32.959999084472656,
        'end': 39.2400016784668,
        'duration': 6.28,
        'intent': 'story',
        'sentiment': 'neutral',
        'tone': ['casual', 'humorous'],
        'pacing': 'moderate',
        'hook_score': 'medium',
        'entities': [
            {'type': 'locations', 'keyword': 'Boston'},
            {'type': 'none', 'keyword': 'none'}
        ],
        'safe_keywords': ['molasses', 'local lore'],
        'ai_image_prompt': 'A whimsical Boston streetscape under the blazing summer sun, with locals smiling and making jokes about a molasses scent in the air.',
        'recommendations': []
    },
    {
        'id': 6,
        'text': 'whiff of sweetness in this year',
        'start': 39.2400016784668,
        'end': 43.31999969482422,
        'duration': 4.079998016357422,
        'intent': 'story',
        'sentiment': 'neutral',
        'tone': ['casual'],
        'pacing': 'moderate',
        'hook_score': 'low',
        'entities': [{'type': 'products', 'keyword': 'sweetness'}],
        'safe_keywords': ['local lore', 'molasses'],
        'ai_image_prompt': 'An invisible scent of sweetness drifting through Boston streets on a sunny day, with people casually walking by and a hint of molasses in the air',
        'recommendations': []
    }
]
def process_segments_for_recommendation(segments: List[Dict]) -> List[Dict]:
    """Process full segment list with recommendations"""
    recommender = VideoRecommender()
    processed = []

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

processed_segments = process_segments_for_recommendation(a)
print("\nFinal processed segments:")

for idx, segment in enumerate(processed_segments):
    print(f"\nSegment {idx}:")
    print(f"Text: {segment['text']}")
    print(f"Recommendations: {segment['recommendations']}")
