"""
Content Editor

Regenerate and edit content with version history management.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import json

from gemini_client import GeminiClient
from utils import brand_storage

log = logging.getLogger(__name__)


def save_version(brand_name: str, campaign_name: str, content_id: str,
                original_content: Dict[str, Any], edited_content: Dict[str, Any],
                edit_notes: Optional[str] = None) -> str:
    """
    Save a version of edited content.
    
    Returns:
        Version ID
    """
    version_id = f"{content_id}_v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    version_data = {
        "version_id": version_id,
        "content_id": content_id,
        "original": original_content,
        "edited": edited_content,
        "edit_notes": edit_notes,
        "created_at": datetime.now().isoformat()
    }
    
    brand_storage.save_version(brand_name, campaign_name, content_id, version_data)
    
    return version_id


def regenerate_content(gemini_client: GeminiClient, brand_config: Dict[str, Any],
                      campaign_config: Dict[str, Any], content_id: str,
                      content_type: str, modifications: Dict[str, Any]) -> Dict[str, Any]:
    """
    Regenerate specific content with modifications.
    
    Args:
        content_type: "post" or "reel"
        modifications: Dict with modification instructions
    
    Returns:
        Regenerated content data
    """
    from utils import content_generator
    
    if content_type == "post":
        include_image = modifications.get("include_image", True)
        format = modifications.get("format", "square")
        topic = modifications.get("topic")
        
        return content_generator.generate_instagram_post(
            gemini_client, brand_config, campaign_config,
            include_image=include_image, format=format, topic=topic
        )
    
    elif content_type == "reel":
        prompt = modifications.get("prompt")
        topic = modifications.get("topic")
        
        return content_generator.generate_instagram_reel(
            gemini_client, brand_config, campaign_config,
            prompt=prompt, topic=topic
        )
    
    else:
        raise ValueError(f"Unknown content type: {content_type}")


def edit_content(content_data: Dict[str, Any], edits: Dict[str, Any]) -> Dict[str, Any]:
    """
    Edit existing content (caption, hashtags, etc.) without regeneration.
    
    Args:
        edits: Dict with fields to edit (e.g., {"caption": "...", "hashtags": [...]})
    
    Returns:
        Edited content data
    """
    edited = content_data.copy()
    
    if "caption" in edits:
        edited["caption"] = edits["caption"]
        # Update full caption if it exists
        if "hashtags" in edited:
            hashtag_string = " ".join([f"#{h}" for h in edited["hashtags"]])
            edited["full_caption"] = f"{edited['caption']}\n\n{hashtag_string}"
    
    if "hashtags" in edits:
        edited["hashtags"] = edits["hashtags"]
        edited["hashtag_string"] = " ".join([f"#{h}" for h in edits["hashtags"]])
        if "caption" in edited:
            edited["full_caption"] = f"{edited['caption']}\n\n{edited['hashtag_string']}"
    
    if "format" in edits:
        edited["format"] = edits["format"]
    
    edited["edited_at"] = datetime.now().isoformat()
    edited["edited"] = True
    
    return edited


def get_version_history(brand_name: str, campaign_name: str, content_id: str) -> List[Dict[str, Any]]:
    """Get version history for a content item."""
    generated_folder = brand_storage.get_generated_folder(brand_name, campaign_name)
    versions_folder = generated_folder / "versions"
    
    if not versions_folder.exists():
        return []
    
    versions = []
    for version_file in versions_folder.glob(f"{content_id}_v*.json"):
        try:
            with open(version_file, 'r', encoding='utf-8') as f:
                version_data = json.load(f)
                versions.append(version_data)
        except Exception as e:
            log.warning("Error loading version %s: %s", version_file, e)
    
    # Sort by creation time (newest first)
    versions.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    return versions


def compare_versions(version1: Dict[str, Any], version2: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare two versions of content and return differences.
    
    Returns:
        Dict with differences
    """
    differences = {
        "fields_changed": [],
        "changes": {}
    }
    
    content1 = version1.get("edited", version1.get("original", {}))
    content2 = version2.get("edited", version2.get("original", {}))
    
    # Compare key fields
    fields_to_compare = ["caption", "hashtags", "format", "topic"]
    
    for field in fields_to_compare:
        val1 = content1.get(field)
        val2 = content2.get(field)
        
        if val1 != val2:
            differences["fields_changed"].append(field)
            differences["changes"][field] = {
                "old": val1,
                "new": val2
            }
    
    return differences
