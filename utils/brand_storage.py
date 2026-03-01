"""
Brand Storage Utilities

Functions for managing brand configurations and generated content storage.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
import shutil


def get_brand_folder(brand_name: str) -> Path:
    """Get the folder path for a brand."""
    brand_name_safe = brand_name.replace(" ", "_").replace("/", "_").lower()
    return Path("brands") / brand_name_safe


def get_campaign_folder(brand_name: str, campaign_name: str) -> Path:
    """Get the folder path for a campaign."""
    brand_folder = get_brand_folder(brand_name)
    campaign_name_safe = campaign_name.replace(" ", "_").replace("/", "_").lower()
    return brand_folder / "campaigns" / campaign_name_safe


def get_generated_folder(brand_name: str, campaign_name: str) -> Path:
    """Get the folder path for generated content."""
    campaign_folder = get_campaign_folder(brand_name, campaign_name)
    return campaign_folder / "generated"


def ensure_brand_structure(brand_name: str) -> Path:
    """Ensure brand folder structure exists."""
    brand_folder = get_brand_folder(brand_name)
    brand_folder.mkdir(parents=True, exist_ok=True)
    (brand_folder / "campaigns").mkdir(exist_ok=True)
    return brand_folder


def ensure_campaign_structure(brand_name: str, campaign_name: str) -> Path:
    """Ensure campaign folder structure exists."""
    campaign_folder = get_campaign_folder(brand_name, campaign_name)
    campaign_folder.mkdir(parents=True, exist_ok=True)
    
    generated = campaign_folder / "generated"
    generated.mkdir(exist_ok=True)
    (generated / "images").mkdir(exist_ok=True)
    (generated / "posts").mkdir(exist_ok=True)
    (generated / "reels").mkdir(exist_ok=True)
    (generated / "versions").mkdir(exist_ok=True)
    (generated / "topics").mkdir(exist_ok=True)
    (generated / "platform_formats").mkdir(exist_ok=True)
    
    return campaign_folder


def save_brand_config(brand_name: str, config: Dict[str, Any]) -> Path:
    """Save brand configuration to JSON file."""
    brand_folder = ensure_brand_structure(brand_name)
    config_path = brand_folder / "brand_config.json"
    
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    return config_path


def load_brand_config(brand_name: str) -> Optional[Dict[str, Any]]:
    """Load brand configuration from JSON file."""
    brand_folder = get_brand_folder(brand_name)
    config_path = brand_folder / "brand_config.json"
    
    if not config_path.exists():
        return None
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_campaign_config(brand_name: str, campaign_name: str, config: Dict[str, Any]) -> Path:
    """Save campaign configuration to JSON file."""
    campaign_folder = ensure_campaign_structure(brand_name, campaign_name)
    config_path = campaign_folder / "campaign_config.json"
    
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    return config_path


def load_campaign_config(brand_name: str, campaign_name: str) -> Optional[Dict[str, Any]]:
    """Load campaign configuration from JSON file."""
    campaign_folder = get_campaign_folder(brand_name, campaign_name)
    config_path = campaign_folder / "campaign_config.json"
    
    if not config_path.exists():
        return None
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_logo(brand_name: str, logo_path: str, logo_bytes: bytes) -> Path:
    """Save brand logo."""
    brand_folder = ensure_brand_structure(brand_name)
    logo_file = brand_folder / "logo.png"
    
    with open(logo_file, 'wb') as f:
        f.write(logo_bytes)
    
    return logo_file


def list_brands() -> List[str]:
    """List all available brands."""
    brands_folder = Path("brands")
    if not brands_folder.exists():
        return []
    
    brands = []
    for item in brands_folder.iterdir():
        if item.is_dir() and (item / "brand_config.json").exists():
            config = load_brand_config(item.name)
            if config:
                brands.append(config.get("brand_name", item.name))
    
    return brands


def list_campaigns(brand_name: str) -> List[str]:
    """List all campaigns for a brand."""
    brand_folder = get_brand_folder(brand_name)
    campaigns_folder = brand_folder / "campaigns"
    
    if not campaigns_folder.exists():
        return []
    
    campaigns = []
    for item in campaigns_folder.iterdir():
        if item.is_dir() and (item / "campaign_config.json").exists():
            config = load_campaign_config(brand_name, item.name)
            if config:
                campaigns.append(config.get("campaign_name", item.name))
    
    return campaigns


def search_campaigns(query: str) -> List[Tuple[str, str]]:
    """
    Search campaigns across all brands by name or brand name.
    Returns list of (brand_name, campaign_name) matching the query (case-insensitive).
    """
    if not query or not query.strip():
        return []
    q = query.strip().lower()
    results = []
    for brand_name in list_brands():
        for campaign_name in list_campaigns(brand_name):
            if q in brand_name.lower() or q in campaign_name.lower():
                results.append((brand_name, campaign_name))
    return results


def save_content_item(brand_name: str, campaign_name: str, content_type: str, 
                      item_id: str, item_data: Dict[str, Any]) -> Path:
    """Save a content item (post, reel, etc.) to JSON."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    content_folder = generated_folder / content_type
    content_folder.mkdir(parents=True, exist_ok=True)
    
    item_path = content_folder / f"{item_id}.json"
    with open(item_path, 'w', encoding='utf-8') as f:
        json.dump(item_data, f, indent=2, ensure_ascii=False)
    
    return item_path


def load_content_item(brand_name: str, campaign_name: str, content_type: str, 
                     item_id: str) -> Optional[Dict[str, Any]]:
    """Load a content item."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    item_path = generated_folder / content_type / f"{item_id}.json"
    
    if not item_path.exists():
        return None
    
    with open(item_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_image(brand_name: str, campaign_name: str, image_id: str, image_bytes: bytes) -> Path:
    """Save generated image."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    images_folder = generated_folder / "images"
    images_folder.mkdir(parents=True, exist_ok=True)
    
    image_path = images_folder / f"{image_id}.png"
    with open(image_path, 'wb') as f:
        f.write(image_bytes)
    
    return image_path


def save_video(brand_name: str, campaign_name: str, video_id: str, video_bytes: bytes) -> Path:
    """Save generated video/reel."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    reels_folder = generated_folder / "reels"
    reels_folder.mkdir(parents=True, exist_ok=True)
    
    video_path = reels_folder / f"{video_id}.mp4"
    with open(video_path, 'wb') as f:
        f.write(video_bytes)
    
    return video_path


def save_version(brand_name: str, campaign_name: str, content_id: str, 
                version_data: Dict[str, Any]) -> Path:
    """Save a version of edited content."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    versions_folder = generated_folder / "versions"
    versions_folder.mkdir(parents=True, exist_ok=True)
    
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    version_path = versions_folder / f"{content_id}_v{timestamp}.json"
    
    with open(version_path, 'w', encoding='utf-8') as f:
        json.dump(version_data, f, indent=2, ensure_ascii=False)
    
    return version_path


def list_content_items(brand_name: str, campaign_name: str, content_type: str) -> List[str]:
    """List all content items of a specific type."""
    generated_folder = get_generated_folder(brand_name, campaign_name)
    content_folder = generated_folder / content_type
    
    if not content_folder.exists():
        return []
    
    items = []
    for item_file in content_folder.glob("*.json"):
        items.append(item_file.stem)
    
    return sorted(items)
