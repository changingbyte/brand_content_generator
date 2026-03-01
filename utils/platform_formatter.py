"""
Multi-Platform Formatter

Format content for multiple platforms (Instagram, Twitter, Facebook, LinkedIn).
"""

from typing import Dict, Any, List, Optional


# Platform-specific limits
PLATFORM_LIMITS = {
    "instagram": {
        "caption_max": 2200,
        "hashtags_max": 30,
        "hashtags_recommended": 5,
        "image_formats": ["square", "portrait", "story"],
        "video_formats": ["9:16"]
    },
    "twitter": {
        "tweet_max": 280,
        "thread_max": 25,  # tweets per thread
        "hashtags_max": 3,
        "hashtags_recommended": 2,
        "image_formats": ["16:9", "1:1"],
        "video_formats": ["16:9"]
    },
    "facebook": {
        "post_max": 50000,
        "hashtags_max": 10,
        "hashtags_recommended": 3,
        "image_formats": ["1:1", "16:9", "4:5"],
        "video_formats": ["16:9", "1:1"]
    },
    "linkedin": {
        "post_max": 3000,
        "hashtags_max": 5,
        "hashtags_recommended": 3,
        "image_formats": ["1:1", "16:9"],
        "video_formats": ["16:9", "1:1"]
    }
}


def format_for_platforms(content: Dict[str, Any], platforms: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Format content for multiple platforms.
    
    Args:
        content: Original content (Instagram format)
        platforms: List of platforms to format for
    
    Returns:
        Dict with platform name as key and formatted content as value
    """
    formatted = {}
    
    for platform in platforms:
        if platform.lower() in PLATFORM_LIMITS:
            formatted[platform.lower()] = format_for_platform(content, platform.lower())
    
    return formatted


def format_for_platform(content: Dict[str, Any], platform: str) -> Dict[str, Any]:
    """
    Format content for a specific platform.
    
    Args:
        content: Original Instagram content
        platform: Target platform name
    
    Returns:
        Formatted content for the platform
    """
    limits = PLATFORM_LIMITS.get(platform.lower(), PLATFORM_LIMITS["instagram"])
    
    formatted = {
        "platform": platform.lower(),
        "original_content_id": content.get("post_id") or content.get("reel_id"),
        "content_type": content.get("type", "post")
    }
    
    if platform.lower() == "instagram":
        # Already in Instagram format
        formatted.update(content)
    
    elif platform.lower() == "twitter":
        formatted.update(format_for_twitter(content, limits))
    
    elif platform.lower() == "facebook":
        formatted.update(format_for_facebook(content, limits))
    
    elif platform.lower() == "linkedin":
        formatted.update(format_for_linkedin(content, limits))
    
    return formatted


def format_for_twitter(content: Dict[str, Any], limits: Dict[str, Any]) -> Dict[str, Any]:
    """Format content for Twitter."""
    caption = content.get("caption", "")
    hashtags = content.get("hashtags", [])
    
    # Truncate caption to 280 characters
    tweet_text = caption[:limits["tweet_max"]]
    
    # Limit hashtags
    twitter_hashtags = hashtags[:limits["hashtags_max"]]
    
    # If content is too long, create a thread
    if len(caption) > limits["tweet_max"]:
        tweets = create_twitter_thread(caption, limits)
        return {
            "tweets": tweets,
            "is_thread": True,
            "hashtags": twitter_hashtags,
            "hashtag_string": " ".join([f"#{h}" for h in twitter_hashtags])
        }
    else:
        hashtag_string = " ".join([f"#{h}" for h in twitter_hashtags])
        full_tweet = f"{tweet_text}\n\n{hashtag_string}" if hashtag_string else tweet_text
        return {
            "tweet": full_tweet,
            "is_thread": False,
            "hashtags": twitter_hashtags,
            "hashtag_string": hashtag_string
        }


def create_twitter_thread(text: str, limits: Dict[str, Any]) -> List[str]:
    """Create a Twitter thread from long text."""
    tweets = []
    words = text.split()
    current_tweet = ""
    
    for word in words:
        test_tweet = f"{current_tweet} {word}".strip()
        if len(test_tweet) <= limits["tweet_max"] - 10:  # Leave room for thread indicator
            current_tweet = test_tweet
        else:
            if current_tweet:
                tweets.append(current_tweet)
            current_tweet = word
    
    if current_tweet:
        tweets.append(current_tweet)
    
    # Add thread indicators
    thread_tweets = []
    for idx, tweet in enumerate(tweets[:limits["thread_max"]]):
        if len(tweets) > 1:
            thread_tweet = f"{idx + 1}/{len(tweets)} {tweet}"
        else:
            thread_tweet = tweet
        thread_tweets.append(thread_tweet)
    
    return thread_tweets


def format_for_facebook(content: Dict[str, Any], limits: Dict[str, Any]) -> Dict[str, Any]:
    """Format content for Facebook."""
    caption = content.get("caption", "")
    hashtags = content.get("hashtags", [])
    
    # Facebook allows longer posts, but truncate if needed
    post_text = caption[:limits["post_max"]]
    
    # Limit hashtags
    fb_hashtags = hashtags[:limits["hashtags_max"]]
    hashtag_string = " ".join([f"#{h}" for h in fb_hashtags])
    
    return {
        "post": post_text,
        "hashtags": fb_hashtags,
        "hashtag_string": hashtag_string,
        "full_post": f"{post_text}\n\n{hashtag_string}" if hashtag_string else post_text
    }


def format_for_linkedin(content: Dict[str, Any], limits: Dict[str, Any]) -> Dict[str, Any]:
    """Format content for LinkedIn (more professional tone)."""
    caption = content.get("caption", "")
    hashtags = content.get("hashtags", [])
    
    # LinkedIn prefers professional tone - can modify caption slightly
    # For now, just truncate and limit hashtags
    post_text = caption[:limits["post_max"]]
    
    # Limit hashtags (LinkedIn prefers fewer)
    linkedin_hashtags = hashtags[:limits["hashtags_max"]]
    hashtag_string = " ".join([f"#{h}" for h in linkedin_hashtags])
    
    return {
        "post": post_text,
        "hashtags": linkedin_hashtags,
        "hashtag_string": hashtag_string,
        "full_post": f"{post_text}\n\n{hashtag_string}" if hashtag_string else post_text,
        "tone": "professional"
    }


def optimize_hashtags_for_platform(hashtags: List[str], platform: str) -> List[str]:
    """
    Optimize hashtags for specific platform.
    
    Returns:
        Optimized list of hashtags
    """
    limits = PLATFORM_LIMITS.get(platform.lower(), PLATFORM_LIMITS["instagram"])
    max_hashtags = limits.get("hashtags_max", 10)
    
    # For now, just limit the count
    # In production, you might want to filter by relevance, popularity, etc.
    return hashtags[:max_hashtags]


def get_platform_character_count(content: Dict[str, Any], platform: str) -> int:
    """Get character count for content on a specific platform."""
    formatted = format_for_platform(content, platform)
    
    if platform.lower() == "twitter":
        if formatted.get("is_thread"):
            return sum(len(t) for t in formatted.get("tweets", []))
        else:
            return len(formatted.get("tweet", ""))
    elif platform.lower() in ["facebook", "linkedin"]:
        return len(formatted.get("post", ""))
    else:
        return len(content.get("caption", ""))
