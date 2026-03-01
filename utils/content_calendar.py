"""
Content Calendar Management

Functions to manage 30-day content calendar, custom scheduling, and content variety.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import json


def create_empty_calendar(start_date: str, total_days: int = 30) -> Dict[str, Any]:
    """
    Create an empty 30-day content calendar.
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        total_days: Number of days (default 30)
    
    Returns:
        Calendar dictionary with day entries
    """
    start = datetime.strptime(start_date, "%Y-%m-%d")
    calendar = {}
    
    for day_num in range(1, total_days + 1):
        current_date = start + timedelta(days=day_num - 1)
        day_key = f"day_{day_num}"
        
        calendar[day_key] = {
            "day_number": day_num,
            "date": current_date.strftime("%Y-%m-%d"),
            "posts_count": 0,
            "content_types": [],
            "post_format": None,
            "include_images": "no",
            "topics": [],
            "scheduled": False,
            "generated": False
        }
    
    return calendar


def update_day_schedule(calendar: Dict[str, Any], day_number: int, 
                       posts_count: int, content_types: List[str],
                       post_format: Optional[str] = None,
                       include_images: str = "no",
                       topics: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Update schedule for a specific day.
    
    Args:
        calendar: Calendar dictionary
        day_number: Day number (1-30)
        posts_count: Number of posts for this day
        content_types: List of content types ["post", "reel", or both]
        post_format: Post format ("square", "portrait", "story") - only for posts
        include_images: "yes", "no", or "mixed"
        topics: Optional list of topics
    
    Returns:
        Updated calendar
    """
    day_key = f"day_{day_number}"
    
    if day_key not in calendar:
        return calendar
    
    calendar[day_key].update({
        "posts_count": posts_count,
        "content_types": content_types,
        "post_format": post_format if "post" in content_types else None,
        "include_images": include_images if "post" in content_types else "no",
        "topics": topics or [],
        "scheduled": posts_count > 0
    })
    
    return calendar


def get_day_schedule(calendar: Dict[str, Any], day_number: int) -> Optional[Dict[str, Any]]:
    """Get schedule for a specific day."""
    day_key = f"day_{day_number}"
    return calendar.get(day_key)


def get_scheduled_days(calendar: Dict[str, Any]) -> List[int]:
    """Get list of day numbers that are scheduled."""
    scheduled = []
    for day_key, day_data in calendar.items():
        if day_data.get("scheduled", False):
            scheduled.append(day_data.get("day_number"))
    return sorted(scheduled)


def get_total_posts(calendar: Dict[str, Any]) -> int:
    """Get total number of posts scheduled across all days."""
    total = 0
    for day_data in calendar.values():
        total += day_data.get("posts_count", 0)
    return total


def get_content_summary(calendar: Dict[str, Any]) -> Dict[str, int]:
    """Get summary of content types scheduled."""
    summary = {
        "posts": 0,
        "reels": 0,
        "total_days": 0
    }
    
    for day_data in calendar.values():
        if day_data.get("scheduled", False):
            summary["total_days"] += 1
            content_types = day_data.get("content_types", [])
            posts_count = day_data.get("posts_count", 0)
            
            if "post" in content_types:
                summary["posts"] += posts_count
            if "reel" in content_types:
                summary["reels"] += posts_count
    
    return summary


def mark_day_generated(calendar: Dict[str, Any], day_number: int) -> Dict[str, Any]:
    """Mark a day as generated."""
    day_key = f"day_{day_number}"
    if day_key in calendar:
        calendar[day_key]["generated"] = True
    return calendar


def get_pending_days(calendar: Dict[str, Any]) -> List[int]:
    """Get list of days that are scheduled but not yet generated."""
    pending = []
    for day_key, day_data in calendar.items():
        if day_data.get("scheduled", False) and not day_data.get("generated", False):
            pending.append(day_data.get("day_number"))
    return sorted(pending)


def assign_topics_to_days(calendar: Dict[str, Any], topics: List[str], 
                         strategy: str = "round_robin") -> Dict[str, Any]:
    """
    Assign topics to scheduled days.
    
    Args:
        calendar: Calendar dictionary
        topics: List of topics to assign
        strategy: "round_robin" or "random"
    
    Returns:
        Updated calendar with topics assigned
    """
    if not topics:
        return calendar
    
    scheduled_days = get_scheduled_days(calendar)
    
    if strategy == "round_robin":
        for idx, day_num in enumerate(scheduled_days):
            day_key = f"day_{day_num}"
            topic = topics[idx % len(topics)]
            if day_key in calendar:
                if "topics" not in calendar[day_key]:
                    calendar[day_key]["topics"] = []
                if topic not in calendar[day_key]["topics"]:
                    calendar[day_key]["topics"].append(topic)
    
    return calendar


def validate_calendar(calendar: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate calendar structure.
    
    Returns:
        (is_valid, error_message)
    """
    if not isinstance(calendar, dict):
        return False, "Calendar must be a dictionary"
    
    for day_key, day_data in calendar.items():
        if not isinstance(day_data, dict):
            return False, f"Day {day_key} must be a dictionary"
        
        required_fields = ["day_number", "date", "posts_count", "content_types"]
        for field in required_fields:
            if field not in day_data:
                return False, f"Day {day_key} missing required field: {field}"
        
        # Validate content_types
        content_types = day_data.get("content_types", [])
        valid_types = ["post", "reel"]
        for ct in content_types:
            if ct not in valid_types:
                return False, f"Invalid content type '{ct}' in day {day_key}"
        
        # Validate post_format if post is in content_types
        if "post" in content_types:
            post_format = day_data.get("post_format")
            if post_format and post_format not in ["square", "portrait", "story"]:
                return False, f"Invalid post format '{post_format}' in day {day_key}"
    
    return True, None


def export_calendar_to_json(calendar: Dict[str, Any], file_path: str) -> None:
    """Export calendar to JSON file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(calendar, f, indent=2, ensure_ascii=False)


def import_calendar_from_json(file_path: str) -> Dict[str, Any]:
    """Import calendar from JSON file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)
