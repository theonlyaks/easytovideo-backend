from typing import List, Dict
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VideoRecommender:
    def __init__(self):
        self.layout_history = []
        self.asset_history = []

    def recommend(self, segment: Dict, prev_segments: List[Dict]) -> List[Dict]:
        """Main recommendation entry point"""
        try:
            validated_segment = self._validate_segment(segment)
            scores = self._calculate_base_scores(validated_segment)
            self._apply_context_rules(scores, prev_segments)
            combinations = self._generate_combinations(scores, validated_segment)
            return self._finalize_recommendations(combinations, prev_segments)
        except Exception as e:
            logger.error(f"Recommendation failed for segment {segment.get('id', '?')}: {str(e)}")
            return self._get_fallback_recommendation()

    def _validate_segment(self, segment: Dict) -> Dict:
        """Ensure segment has all required fields with proper types"""
        required = {
            'id': int,
            'duration': float,
            'intent': str,
            'sentiment': str,
            'tone': list,
            'pacing': str,
            'hook_score': str,
            'entities': list,
            'safe_keywords': list
        }

        for field, dtype in required.items():
            if field not in segment:
                raise ValueError(f"Missing required field: {field}")
            if not isinstance(segment[field], dtype):
                raise TypeError(f"Field {field} must be {dtype}")

        # Clean entities
        segment['entities'] = [e for e in segment['entities']
                               if e['type'] in ['brands', 'people', 'locations', 'products']]
        return segment

    def _calculate_base_scores(self, segment: Dict) -> Dict:
        """Calculate initial scores based on segment analysis"""
        scores = {
            'assets': {
                'original_clip': 0,
                'stock_photo': 0,
                'stock_video': 0,
                'ai_image': 0
            },
            'layouts': {
                'full_screen': 0,
                'split_screen': 0,
                'centered_square': 0
            }
        }

        # Intent scoring
        intent_rules = {
            'fact': {'stock_video': 25, 'full_screen': 20},
            'story': {'original_clip': 30, 'ai_image': 25},
            'question': {'split_screen': 35},
            'opinion': {'original_clip': 25},
            'joke': {'ai_image': 30, 'centered_square': 25},
            'inspirational': {'ai_image': 35},
            'cta': {'original_clip': 40}
        }
        self._apply_rules(scores, intent_rules.get(segment['intent'], {}))

        # Sentiment adjustments
        sentiment_boost = {
            'positive': {'stock_photo': 15},
            'negative': {'ai_image': 20},
            'neutral': {'stock_video': 10}
        }
        self._apply_rules(scores, sentiment_boost.get(segment['sentiment'], {}))

        # Duration rules
        if segment['duration'] > 8:
            scores['assets']['stock_video'] -= 15
            scores['layouts']['split_screen'] += 20
        elif segment['duration'] > 5:
            scores['layouts']['centered_square'] += 15

        # Entity-based scoring
        entity_boost = {
            'brands': {'stock_video': 30},
            'locations': {'stock_photo': 25},
            'products': {'ai_image': 20}
        }
        for entity in segment['entities']:
            self._apply_rules(scores, entity_boost.get(entity['type'], {}))

        # AI image boost conditions
        if not segment['entities'] or 'emotional' in segment['tone']:
            scores['assets']['ai_image'] += 25

        return scores

    def _apply_context_rules(self, scores: Dict, prev_segments: List[Dict]):
        """Apply contextual rules from previous segments"""
        # Layout anti-repetition
        recent_layouts = [s.get('layout', '') for s in prev_segments[-2:]]
        for layout in scores['layouts']:
            penalty = recent_layouts.count(layout) * 30  # 30% penalty per repeat
            scores['layouts'][layout] -= penalty

        # Asset diversity bonus
        recent_assets = [s.get('asset', '') for s in prev_segments[-3:]]
        for asset in scores['assets']:
            if asset not in recent_assets:
                scores['assets'][asset] += 15

    def _generate_combinations(self, scores: Dict, segment: Dict) -> List[Dict]:
        """Generate valid asset/layout combinations"""
        valid_pairs = {
            ('stock_video', 'split_screen'): len(segment['entities']) > 0,
            ('ai_image', 'split_screen'): False,
            ('stock_photo', 'full_screen'): segment['duration'] < 6
        }

        combinations = []
        for asset, a_score in scores['assets'].items():
            for layout, l_score in scores['layouts'].items():
                if valid_pairs.get((asset, layout), True):
                    score = a_score + l_score
                    combinations.append({
                        'asset': asset,
                        'layout': layout,
                        'score': score,
                        'reasons': self._generate_reasons(asset, layout, segment)
                    })
        return combinations

    def _finalize_recommendations(self, combinations: List[Dict], prev_segments: List[Dict]) -> List[Dict]:
        """Sort and deduplicate recommendations"""
        # Apply diversity bonus
        recent_pairs = [(s.get('asset', ''), s.get('layout', ''))
                        for s in prev_segments[-3:]]
        for combo in combinations:
            if (combo['asset'], combo['layout']) not in recent_pairs:
                combo['score'] += 20

        # Sort and deduplicate
        sorted_results = sorted(combinations, key=lambda x: x['score'], reverse=True)
        return self._deduplicate(sorted_results)[:3]

    def _deduplicate(self, items: List[Dict]) -> List[Dict]:
        seen = set()
        unique = []
        for item in items:
            key = (item['asset'], item['layout'])
            if key not in seen:
                seen.add(key)
                unique.append(item)
        return unique

    def _get_fallback_recommendation(self) -> List[Dict]:
        return [{
            'asset': 'original_clip',
            'layout': 'full_screen',
            'score': 0,
            'reasons': ['Fallback recommendation due to processing error']
        }]

    def _apply_rules(self, scores: Dict, rules: Dict):
        for category, value in rules.items():
            if category in scores['assets']:
                scores['assets'][category] += value
            elif category in scores['layouts']:
                scores['layouts'][category] += value

    def _generate_reasons(self, asset: str, layout: str, segment: Dict) -> List[str]:
        reasons = []
        if asset == 'ai_image' and not segment['entities']:
            reasons.append("AI image recommended for abstract/non-branded content")
        if layout == 'split_screen' and segment['duration'] > 5:
            reasons.append("Split screen ideal for longer duration content")
        if 'high' in segment['hook_score'] and layout == 'full_screen':
            reasons.append("Full screen maximizes impact for high-engagement moments")
        return reasons