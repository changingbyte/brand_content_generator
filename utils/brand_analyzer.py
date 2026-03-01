"""
Brand Analyzer

Functions to analyze brand logo, website, and create brand profile.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from PIL import Image
import requests
from bs4 import BeautifulSoup
import json

log = logging.getLogger(__name__)


def extract_brand_colors(logo_path: str) -> Dict[str, str]:
    """
    Extract primary and secondary colors from logo.
    
    Returns:
        Dict with 'primary' and 'secondary' color hex codes
    """
    try:
        img = Image.open(logo_path)
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Get dominant colors (simplified - get most common colors)
        colors = img.getcolors(maxcolors=256*256*256)
        if not colors:
            return {"primary": "#000000", "secondary": "#FFFFFF"}
        
        # Sort by frequency and get top 2
        colors_sorted = sorted(colors, key=lambda x: x[0], reverse=True)
        
        # Convert RGB to hex
        def rgb_to_hex(rgb):
            return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
        
        primary = rgb_to_hex(colors_sorted[0][1]) if colors_sorted else "#000000"
        secondary = rgb_to_hex(colors_sorted[1][1]) if len(colors_sorted) > 1 else "#FFFFFF"
        
        return {"primary": primary, "secondary": secondary}
    except Exception as e:
        print(f"Warning: Could not extract colors from logo: {e}")
        return {"primary": "#000000", "secondary": "#FFFFFF"}


def analyze_logo(logo_path: str) -> Dict[str, Any]:
    """
    Analyze logo to extract visual elements, colors, and style.
    
    Returns:
        Dict with logo analysis data
    """
    if not Path(logo_path).exists():
        return {}
    
    try:
        img = Image.open(logo_path)
        
        analysis = {
            "width": img.width,
            "height": img.height,
            "format": img.format,
            "mode": img.mode,
            "colors": extract_brand_colors(logo_path),
            "aspect_ratio": img.width / img.height if img.height > 0 else 1.0
        }
        
        # Determine style (simplified)
        if img.mode == 'P' or (hasattr(img, 'palette') and img.palette):
            analysis["style"] = "illustrated"
        else:
            analysis["style"] = "photographic"
        
        return analysis
    except Exception as e:
        log.warning("Could not analyze logo: %s", e)
        return {}


def analyze_website(url: str) -> Dict[str, Any]:
    """
    Scrape website for brand information, colors, and messaging.
    
    Returns:
        Dict with website analysis data
    """
    if not url or not url.startswith(('http://', 'https://')):
        return {}
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        analysis = {
            "url": url,
            "title": soup.title.string if soup.title else "",
            "description": "",
            "keywords": [],
            "colors": []
        }
        
        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            analysis["description"] = meta_desc.get('content', '')
        
        # Extract keywords
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            keywords_str = meta_keywords.get('content', '')
            analysis["keywords"] = [k.strip() for k in keywords_str.split(',') if k.strip()]
        
        # Try to extract brand colors from CSS or meta tags
        # This is simplified - in production, you'd parse CSS files
        color_tags = soup.find_all('meta', attrs={'name': ['theme-color', 'msapplication-TileColor']})
        for tag in color_tags:
            color = tag.get('content', '')
            if color:
                analysis["colors"].append(color)
        
        # Extract main text content (first few paragraphs)
        paragraphs = soup.find_all('p')[:3]
        analysis["main_content"] = " ".join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
        
        return analysis
    except Exception as e:
        log.warning("Could not analyze website %s: %s", url, e)
        return {"url": url, "error": str(e)}


def extract_brand_tone(description: str, website_data: Optional[Dict[str, Any]] = None) -> str:
    """
    Determine brand voice/tone from description and website data.
    
    Returns:
        Tone description (e.g., "professional", "casual", "friendly", etc.)
    """
    if not description:
        return "professional"
    
    description_lower = description.lower()
    
    # Simple keyword-based tone detection
    tone_keywords = {
        "professional": ["professional", "business", "enterprise", "corporate", "formal"],
        "casual": ["casual", "relaxed", "easy-going", "laid-back"],
        "friendly": ["friendly", "welcoming", "warm", "approachable"],
        "modern": ["modern", "contemporary", "cutting-edge", "innovative"],
        "creative": ["creative", "artistic", "unique", "original"],
        "luxury": ["luxury", "premium", "exclusive", "high-end"]
    }
    
    scores = {tone: 0 for tone in tone_keywords}
    
    for tone, keywords in tone_keywords.items():
        for keyword in keywords:
            if keyword in description_lower:
                scores[tone] += 1
    
    # Get tone with highest score
    if max(scores.values()) > 0:
        return max(scores, key=scores.get)
    
    return "professional"


def create_brand_profile(logo_data: Dict[str, Any], website_data: Dict[str, Any], 
                        description: str) -> Dict[str, Any]:
    """
    Create comprehensive brand profile from logo, website, and description.
    
    Returns:
        Complete brand profile dictionary
    """
    profile = {
        "description": description,
        "logo_analysis": logo_data,
        "website_analysis": website_data,
        "brand_colors": logo_data.get("colors", {"primary": "#000000", "secondary": "#FFFFFF"}),
        "brand_tone": extract_brand_tone(description, website_data),
        "brand_values": [],
        "target_audience": ""
    }
    
    # Extract brand values from description and website
    if website_data.get("keywords"):
        profile["brand_values"] = website_data["keywords"][:5]
    
    # Extract target audience hints from description
    description_lower = description.lower()
    if any(word in description_lower for word in ["b2b", "business", "enterprise"]):
        profile["target_audience"] = "business"
    elif any(word in description_lower for word in ["consumer", "customers", "users"]):
        profile["target_audience"] = "consumers"
    else:
        profile["target_audience"] = "general"
    
    return profile
