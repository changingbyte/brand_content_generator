"""
Topic Brainstorm Module

Generate and manage content ideas and topics for brand campaigns.
"""

import logging
from typing import Dict, Any, List, Optional
from gemini_client import GeminiClient
import json
from datetime import datetime

log = logging.getLogger(__name__)


def brainstorm_topics(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                     campaign_config: Dict[str, Any], count: int = 20) -> List[Dict[str, Any]]:
    """
    Generate topic ideas for content based on brand and campaign.
    
    Args:
        count: Number of topics to generate
    
    Returns:
        List of topic dictionaries with id, title, description, category, tags
    """
    brand_name = brand_config.get("brand_name", "")
    brand_tone = brand_config.get("brand_tone", "professional")
    brand_values = brand_config.get("brand_values", [])
    campaign_objective = campaign_config.get("objective", "")
    target_audience = campaign_config.get("target_audience", "")
    key_messages = campaign_config.get("key_messages", [])
    
    prompt = f"""Generate {count} diverse, engaging content topic ideas for an Instagram campaign.

Brand: {brand_name}
Brand Tone: {brand_tone}
Brand Values: {', '.join(brand_values) if brand_values else 'N/A'}
Campaign Objective: {campaign_objective}
Target Audience: {target_audience}
Key Messages: {', '.join(key_messages) if key_messages else 'N/A'}

Requirements:
- Topics should be varied and cover different angles
- Each topic should be engaging and shareable
- Topics should align with brand tone: {brand_tone}
- Mix of educational, inspirational, behind-the-scenes, product-focused, etc.
- Topics should be suitable for Instagram posts and reels
- Each topic should have a clear category and relevant tags

Return as JSON array with this structure:
[
  {{
    "title": "Topic title (short, catchy)",
    "description": "Brief description of the content idea",
    "category": "Category (e.g., educational, inspirational, behind-scenes, product, tips, story)",
    "tags": ["tag1", "tag2", "tag3"],
    "suitable_for": ["post", "reel"] or ["post"] or ["reel"]
  }}
]

Return ONLY valid JSON array, no other text."""
    
    try:
        response = gemini_client.generate_json(prompt, temperature=0.9)
        
        if isinstance(response, list):
            topics = []
            for idx, topic_data in enumerate(response):
                topic = {
                    "topic_id": f"topic_{idx + 1}",
                    "title": topic_data.get("title", f"Topic {idx + 1}"),
                    "description": topic_data.get("description", ""),
                    "category": topic_data.get("category", "general"),
                    "tags": topic_data.get("tags", []),
                    "suitable_for": topic_data.get("suitable_for", ["post", "reel"]),
                    "created_at": datetime.now().isoformat(),
                    "used": False
                }
                topics.append(topic)
            
            return topics[:count]
        else:
            # Fallback: create topics from text response
            return create_topics_from_text(str(response), count)
    
    except Exception as e:
        log.warning("Error brainstorming topics: %s", e)
        return []


def create_topics_from_text(text: str, count: int) -> List[Dict[str, Any]]:
    """Fallback: Create topics from text response."""
    topics = []
    lines = text.split('\n')
    
    for idx, line in enumerate(lines[:count]):
        if line.strip():
            topics.append({
                "topic_id": f"topic_{idx + 1}",
                "title": line.strip()[:50],
                "description": line.strip(),
                "category": "general",
                "tags": [],
                "suitable_for": ["post", "reel"],
                "created_at": datetime.now().isoformat(),
                "used": False
            })
    
    return topics


def filter_topics_by_category(topics: List[Dict[str, Any]], category: str) -> List[Dict[str, Any]]:
    """Filter topics by category."""
    return [t for t in topics if t.get("category", "").lower() == category.lower()]


def filter_topics_by_tags(topics: List[Dict[str, Any]], tags: List[str]) -> List[Dict[str, Any]]:
    """Filter topics that contain any of the specified tags."""
    return [t for t in topics if any(tag.lower() in [tg.lower() for tg in t.get("tags", [])] for tag in tags)]


def filter_topics_by_type(topics: List[Dict[str, Any]], content_type: str) -> List[Dict[str, Any]]:
    """Filter topics suitable for specific content type (post or reel)."""
    return [t for t in topics if content_type in t.get("suitable_for", [])]


def search_topics(topics: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
    """Search topics by title or description."""
    query_lower = query.lower()
    return [
        t for t in topics
        if query_lower in t.get("title", "").lower() or query_lower in t.get("description", "").lower()
    ]


def mark_topic_used(topics: List[Dict[str, Any]], topic_id: str) -> List[Dict[str, Any]]:
    """Mark a topic as used."""
    for topic in topics:
        if topic.get("topic_id") == topic_id:
            topic["used"] = True
            topic["used_at"] = datetime.now().isoformat()
            break
    return topics


def get_unused_topics(topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all unused topics."""
    return [t for t in topics if not t.get("used", False)]


def save_topics(topics: List[Dict[str, Any]], file_path: str) -> None:
    """Save topics to JSON file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(topics, f, indent=2, ensure_ascii=False)


def load_topics(file_path: str) -> List[Dict[str, Any]]:
    """Load topics from JSON file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        log.warning("Error loading topics: %s", e)
        return []


def get_topic_categories(topics: List[Dict[str, Any]]) -> List[str]:
    """Get list of unique categories from topics."""
    categories = set()
    for topic in topics:
        category = topic.get("category", "general")
        categories.add(category)
    return sorted(list(categories))
