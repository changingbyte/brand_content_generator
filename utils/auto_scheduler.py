"""
Auto-Scheduling Integration (Phase 2)

Automatic optimal posting time suggestions based on audience behavior.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, time, timedelta


# Default optimal posting times (can be customized per brand/audience)
DEFAULT_OPTIMAL_TIMES = {
    "instagram": [
        {"hour": 9, "minute": 0, "label": "Morning (9:00 AM)"},
        {"hour": 12, "minute": 0, "label": "Lunch (12:00 PM)"},
        {"hour": 17, "minute": 0, "label": "Evening (5:00 PM)"},
        {"hour": 20, "minute": 0, "label": "Night (8:00 PM)"}
    ],
    "facebook": [
        {"hour": 8, "minute": 0, "label": "Morning (8:00 AM)"},
        {"hour": 13, "minute": 0, "label": "Afternoon (1:00 PM)"},
        {"hour": 18, "minute": 0, "label": "Evening (6:00 PM)"}
    ],
    "twitter": [
        {"hour": 7, "minute": 0, "label": "Early Morning (7:00 AM)"},
        {"hour": 12, "minute": 0, "label": "Lunch (12:00 PM)"},
        {"hour": 17, "minute": 0, "label": "Evening (5:00 PM)"}
    ],
    "linkedin": [
        {"hour": 8, "minute": 0, "label": "Morning (8:00 AM)"},
        {"hour": 12, "minute": 0, "label": "Lunch (12:00 PM)"},
        {"hour": 17, "minute": 0, "label": "Evening (5:00 PM)"}
    ]
}


def get_optimal_posting_times(brand_config: Dict[str, Any], 
                              campaign_config: Dict[str, Any],
                              platform: str = "instagram") -> List[Dict[str, Any]]:
    """
    Get optimal posting times based on brand and campaign.
    
    Args:
        platform: Target platform
    
    Returns:
        List of optimal time suggestions
    """
    target_audience = brand_config.get("target_audience", "general")
    brand_tone = brand_config.get("brand_tone", "professional")
    
    # Get default times for platform
    optimal_times = DEFAULT_OPTIMAL_TIMES.get(platform.lower(), DEFAULT_OPTIMAL_TIMES["instagram"])
    
    # Adjust based on target audience
    if target_audience == "business":
        # Business audience: prefer morning and lunch times
        optimal_times = [t for t in optimal_times if t["hour"] < 18]
    elif target_audience == "consumers":
        # Consumer audience: prefer evening and night
        optimal_times = [t for t in optimal_times if t["hour"] >= 17]
    
    return optimal_times


def suggest_posting_times_for_day(day_date: str, optimal_times: List[Dict[str, Any]],
                                  posts_count: int) -> List[Dict[str, Any]]:
    """
    Suggest specific posting times for a day based on optimal times and post count.
    
    Args:
        day_date: Date in YYYY-MM-DD format
        optimal_times: List of optimal time suggestions
        posts_count: Number of posts to schedule
    
    Returns:
        List of suggested posting times with datetime
    """
    base_date = datetime.strptime(day_date, "%Y-%m-%d")
    suggestions = []
    
    # Distribute posts across optimal times
    for idx in range(posts_count):
        time_idx = idx % len(optimal_times)
        optimal_time = optimal_times[time_idx]
        
        post_time = base_date.replace(
            hour=optimal_time["hour"],
            minute=optimal_time["minute"],
            second=0
        )
        
        suggestions.append({
            "datetime": post_time.isoformat(),
            "time": post_time.strftime("%H:%M"),
            "label": optimal_time["label"],
            "post_number": idx + 1
        })
    
    return suggestions


def auto_assign_posting_times(calendar: Dict[str, Any], brand_config: Dict[str, Any],
                             campaign_config: Dict[str, Any], platform: str = "instagram") -> Dict[str, Any]:
    """
    Auto-assign optimal posting times to scheduled content in calendar.
    
    Returns:
        Updated calendar with posting times assigned
    """
    optimal_times = get_optimal_posting_times(brand_config, campaign_config, platform)
    
    for day_key, day_data in calendar.items():
        if day_data.get("scheduled", False):
            day_date = day_data.get("date")
            posts_count = day_data.get("posts_count", 0)
            
            if day_date and posts_count > 0:
                suggested_times = suggest_posting_times_for_day(day_date, optimal_times, posts_count)
                day_data["suggested_times"] = suggested_times
                day_data["auto_scheduled"] = True
    
    return calendar


def get_time_zone_aware_times(suggested_times: List[Dict[str, Any]], 
                              timezone: str = "UTC") -> List[Dict[str, Any]]:
    """
    Convert suggested times to timezone-aware datetimes.
    
    Note: This is a placeholder - in production, use pytz or zoneinfo
    """
    # Placeholder implementation
    # In production, convert times based on timezone
    return suggested_times
