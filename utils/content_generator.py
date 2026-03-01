"""
Content Generator

Functions to generate brand images and social media posts using Gemini.
Includes Instagram-specific features and 30-day batch generation.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import random
from datetime import datetime
import uuid

from gemini_client import GeminiClient

log = logging.getLogger(__name__)


# Instagram format specifications
INSTAGRAM_FORMATS = {
    "square": {
        "aspect_ratio": "1:1",
        "dimensions": "1080x1080",
        "description": "Square format (1:1)"
    },
    "portrait": {
        "aspect_ratio": "4:5",
        "dimensions": "1080x1350",
        "description": "Portrait format (4:5)"
    },
    "story": {
        "aspect_ratio": "9:16",
        "dimensions": "1080x1920",
        "description": "Story format (9:16)"
    }
}


def create_image_prompt(brand_config: Dict[str, Any], campaign_config: Dict[str, Any],
                        post_content: str, format: str = "square") -> str:
    """
    Create prompt for image generation with brand consistency and Instagram format.
    
    Args:
        brand_config: Brand configuration
        campaign_config: Campaign configuration
        post_content: Post content/caption
        format: Instagram format ("square", "portrait", "story")
    
    Returns:
        Image generation prompt
    """
    format_spec = INSTAGRAM_FORMATS.get(format, INSTAGRAM_FORMATS["square"])
    
    brand_colors = brand_config.get("brand_colors", {})
    brand_tone = brand_config.get("brand_tone", "professional")
    visual_style = brand_config.get("visual_style", "modern")
    
    prompt = f"""Create a high-quality Instagram image in {format_spec['description']} ({format_spec['aspect_ratio']} aspect ratio, {format_spec['dimensions']} pixels).

Brand Guidelines:
- Primary Color: {brand_colors.get('primary', '#000000')}
- Secondary Color: {brand_colors.get('secondary', '#FFFFFF')}
- Brand Tone: {brand_tone}
- Visual Style: {visual_style}

Content Context:
{post_content[:200]}

Requirements:
- Must be exactly {format_spec['aspect_ratio']} aspect ratio
- High resolution, professional quality
- Consistent with brand colors and style
- Visually appealing and Instagram-ready
- No text overlays (text will be added separately)
"""
    
    return prompt


def generate_brand_image(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                         campaign_config: Dict[str, Any], prompt: str,
                         format: str = "square") -> Optional[bytes]:
    """
    Generate image with brand consistency for Instagram.
    
    Returns:
        Image bytes or None
    """
    image_prompt = create_image_prompt(brand_config, campaign_config, prompt, format)
    
    try:
        return gemini_client.generate_image(image_prompt)
    except Exception as e:
        log.warning("Error generating image: %s", e)
        return None


def generate_instagram_caption(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                              campaign_config: Dict[str, Any], post_content: str,
                              topic: Optional[str] = None) -> str:
    """
    Generate Instagram caption with appropriate formatting.
    
    Returns:
        Formatted Instagram caption
    """
    brand_name = brand_config.get("brand_name", "")
    brand_tone = brand_config.get("brand_tone", "professional")
    campaign_objective = campaign_config.get("objective", "")
    cta = campaign_config.get("call_to_action", "")
    
    prompt = f"""Create an engaging Instagram caption for a brand post.

Brand: {brand_name}
Brand Tone: {brand_tone}
Campaign Objective: {campaign_objective}
Topic: {topic or 'General brand content'}

Post Content/Message:
{post_content}

Requirements:
- Engaging and authentic voice matching {brand_tone} tone
- Maximum 2,200 characters (Instagram limit)
- Include line breaks for readability
- Use emojis appropriately (2-3 max)
- End with a clear call-to-action: {cta if cta else 'Engage with the brand'}
- Make it shareable and relatable

Return ONLY the caption text, no markdown formatting."""
    
    try:
        caption = gemini_client.generate(prompt, temperature=0.8)
        # Clean up any markdown formatting
        caption = caption.replace("**", "").replace("*", "").replace("#", "")
        return caption.strip()
    except Exception as e:
        log.warning("Error generating caption: %s", e)
        return post_content  # Fallback to original content


def generate_hashtags(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                      campaign_config: Dict[str, Any], post_content: str,
                      count: int = 15) -> List[str]:
    """
    Generate relevant hashtags for Instagram post.
    
    Args:
        count: Number of hashtags to generate (5-30 recommended)
    
    Returns:
        List of hashtags (without # symbol)
    """
    brand_name = brand_config.get("brand_name", "")
    brand_values = brand_config.get("brand_values", [])
    campaign_objective = campaign_config.get("objective", "")
    
    prompt = f"""Generate {count} relevant Instagram hashtags for this post.

Brand: {brand_name}
Brand Values: {', '.join(brand_values) if brand_values else 'N/A'}
Campaign Objective: {campaign_objective}

Post Content:
{post_content[:300]}

Requirements:
- Mix of broad and niche hashtags
- Include brand-specific hashtags if applicable
- Include industry/niche hashtags
- Include trending/relevant hashtags
- All hashtags should be relevant to the content
- Return as a JSON array of strings (without # symbol)
- Example format: ["hashtag1", "hashtag2", "hashtag3"]

Return ONLY a valid JSON array, no other text."""
    
    try:
        response = gemini_client.generate_json(prompt, temperature=0.7)
        if isinstance(response, list):
            hashtags = [h.replace("#", "").strip() for h in response if h]
            return hashtags[:count]
        elif isinstance(response, dict) and "hashtags" in response:
            hashtags = [h.replace("#", "").strip() for h in response["hashtags"] if h]
            return hashtags[:count]
        else:
            # Fallback: extract hashtags from text response
            text = str(response)
            hashtags = [h.replace("#", "").strip() for h in text.split() if h.startswith("#")]
            return hashtags[:count] if hashtags else []
    except Exception as e:
        log.warning("Error generating hashtags: %s", e)
        return []


def generate_instagram_post(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                           campaign_config: Dict[str, Any], include_image: bool = True,
                           format: str = "square", topic: Optional[str] = None,
                           day_number: Optional[int] = None) -> Dict[str, Any]:
    """
    Generate complete Instagram post with caption, hashtags, and optional image.
    
    Returns:
        Dict with post data (caption, hashtags, image_path, etc.)
    """
    # Generate post content/topic
    post_content = generate_varied_topics(gemini_client, brand_config, campaign_config, 
                                         day_number or 1, 30, topic)
    
    # Generate caption
    caption = generate_instagram_caption(gemini_client, brand_config, campaign_config, 
                                       post_content, topic)
    
    # Generate hashtags
    hashtags = generate_hashtags(gemini_client, brand_config, campaign_config, caption)
    
    post_data = {
        "post_id": str(uuid.uuid4()),
        "type": "post",
        "format": format,
        "caption": caption,
        "hashtags": hashtags,
        "hashtag_string": " ".join([f"#{h}" for h in hashtags]),
        "full_caption": f"{caption}\n\n{' '.join([f'#{h}' for h in hashtags])}",
        "created_at": datetime.now().isoformat(),
        "topic": topic,
        "day_number": day_number
    }
    
    # Generate image if requested
    if include_image:
        image_prompt = create_image_prompt(brand_config, campaign_config, caption, format)
        image_bytes = generate_brand_image(gemini_client, brand_config, campaign_config,
                                         caption, format)
        if image_bytes:
            post_data["image_bytes"] = image_bytes
            post_data["has_image"] = True
        else:
            post_data["has_image"] = False
    else:
        post_data["has_image"] = False
    
    return post_data


def generate_instagram_reel(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                          campaign_config: Dict[str, Any], prompt: Optional[str] = None,
                          topic: Optional[str] = None, day_number: Optional[int] = None) -> Dict[str, Any]:
    """
    Generate Instagram reel (9:16 vertical video).
    
    Returns:
        Dict with reel data
    """
    if not prompt:
        prompt = generate_varied_topics(gemini_client, brand_config, campaign_config,
                                       day_number or 1, 30, topic)
    
    brand_name = brand_config.get("brand_name", "")
    brand_tone = brand_config.get("brand_tone", "professional")
    campaign_objective = campaign_config.get("objective", "")
    
    video_prompt = f"""Create a short, engaging Instagram reel video (9:16 vertical format, 15-30 seconds).

Brand: {brand_name}
Brand Tone: {brand_tone}
Campaign Objective: {campaign_objective}
Topic: {topic or 'General brand content'}

Video Concept:
{prompt}

Requirements:
- 9:16 vertical aspect ratio (portrait format)
- 15-30 seconds duration
- Visually engaging and on-brand
- Suitable for Instagram Reels
- Match brand tone: {brand_tone}
"""
    
    try:
        video_bytes = gemini_client.generate_video(video_prompt)
        
        reel_data = {
            "reel_id": str(uuid.uuid4()),
            "type": "reel",
            "format": "9:16",
            "prompt": prompt,
            "video_bytes": video_bytes,
            "created_at": datetime.now().isoformat(),
            "topic": topic,
            "day_number": day_number
        }
        
        return reel_data
    except Exception as e:
        log.warning("Error generating reel: %s", e)
        return {
            "reel_id": str(uuid.uuid4()),
            "type": "reel",
            "error": str(e),
            "created_at": datetime.now().isoformat()
        }


def generate_varied_topics(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                          campaign_config: Dict[str, Any], day_number: int, total_days: int,
                          specific_topic: Optional[str] = None) -> str:
    """
    Generate varied topics while maintaining brand voice.
    
    Args:
        day_number: Current day number (1-30)
        total_days: Total days in campaign
        specific_topic: Optional specific topic to use
    
    Returns:
        Topic/content text
    """
    if specific_topic:
        return specific_topic
    
    brand_name = brand_config.get("brand_name", "")
    brand_tone = brand_config.get("brand_tone", "professional")
    campaign_objective = campaign_config.get("objective", "")
    key_messages = campaign_config.get("key_messages", [])
    
    progress = day_number / total_days
    
    prompt = f"""Generate engaging content/topic for day {day_number} of a {total_days}-day Instagram campaign.

Brand: {brand_name}
Brand Tone: {brand_tone}
Campaign Objective: {campaign_objective}
Key Messages: {', '.join(key_messages) if key_messages else 'N/A'}
Campaign Progress: {progress:.0%} complete

Requirements:
- Create varied, unique content that hasn't been used in previous days
- Maintain consistent brand voice ({brand_tone})
- Align with campaign objective: {campaign_objective}
- Make it engaging and shareable
- Keep it relevant to the brand and audience
- Return a brief content idea/topic (2-3 sentences)

Return ONLY the content idea, no additional formatting."""
    
    try:
        topic = gemini_client.generate(prompt, temperature=0.9)
        return topic.strip()
    except Exception as e:
        log.warning("Error generating topic: %s", e)
        return f"Brand content for day {day_number}"


def should_generate_image_for_post(day_config: Dict[str, Any], post_index: int) -> bool:
    """
    Determine if a post should have an image (for mixed mode).
    
    Args:
        day_config: Day configuration from calendar
        post_index: Index of the post (0-based)
    
    Returns:
        True if image should be generated
    """
    include_images = day_config.get("include_images", "no")
    
    if include_images == "yes":
        return True
    elif include_images == "no":
        return False
    elif include_images == "mixed":
        # Alternate or random assignment
        return post_index % 2 == 0  # Every other post gets an image
    else:
        return False


def generate_30_day_content(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                           campaign_config: Dict[str, Any], calendar: Dict[str, Any],
                           progress_callback: Optional[callable] = None) -> Dict[str, List[Dict[str, Any]]]:
    """
    Generate content for entire 30-day campaign based on calendar schedule.
    
    Args:
        progress_callback: Optional function(day_number, status, message) for progress updates
    
    Returns:
        Dict with "posts" and "reels" lists
    """
    results = {
        "posts": [],
        "reels": [],
        "errors": []
    }
    
    scheduled_days = []
    for day_key, day_data in calendar.items():
        if day_data.get("scheduled", False):
            scheduled_days.append((day_data.get("day_number"), day_data))
    
    scheduled_days.sort(key=lambda x: x[0])
    
    for day_number, day_config in scheduled_days:
        if progress_callback:
            progress_callback(day_number, "start", f"Generating content for day {day_number}")
        
        posts_count = day_config.get("posts_count", 0)
        content_types = day_config.get("content_types", [])
        post_format = day_config.get("post_format", "square")
        include_images = day_config.get("include_images", "no")
        topics = day_config.get("topics", [])
        
        try:
            # Generate posts
            if "post" in content_types:
                log.info("Generating posts for day %s", day_number)
                for post_idx in range(posts_count):
                    topic = topics[post_idx] if post_idx < len(topics) else None
                    should_image = should_generate_image_for_post(day_config, post_idx)

                    log.info("Generating post %s for day %s", post_idx, day_number)
                    post = generate_instagram_post(
                        gemini_client, brand_config, campaign_config,
                        include_image=should_image, format=post_format,
                        topic=topic, day_number=day_number
                    )
                    results["posts"].append(post)
            
            # Generate reels
            if "reel" in content_types:
                topic = topics[0] if topics else None
                reel = generate_instagram_reel(
                    gemini_client, brand_config, campaign_config,
                    topic=topic, day_number=day_number
                )
                if "error" not in reel:
                    results["reels"].append(reel)
                else:
                    results["errors"].append(f"Day {day_number}: {reel.get('error')}")
            
            if progress_callback:
                progress_callback(day_number, "complete", f"Completed day {day_number}")
        
        except Exception as e:
            error_msg = f"Day {day_number}: {str(e)}"
            results["errors"].append(error_msg)
            if progress_callback:
                progress_callback(day_number, "error", error_msg)
    
    return results
