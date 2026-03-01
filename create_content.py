import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

import logging
from utils.logger import setup_logging
from gemini_client import GeminiClient   # citation: :contentReference[oaicite:2]{index=2}

# NEW: For logo overlay
from PIL import Image
import io

# citation: :contentReference[oaicite:3]{index=3}

# ----------------------------------------------------
# INITIAL SETUP
# ----------------------------------------------------
setup_logging()
log = logging.getLogger(__name__)


brand_name = "The Event Gallery"
logo_path = "D:/brand_content_generator/brands/theeventgallery/logo.png"
brand_config_file = "D:/brand_content_generator/brands/theeventgallery/brand_config.json"

with open(brand_config_file, "r", encoding="utf-8") as f:
    brand_config = json.load(f)

os.environ["GEMINI_API_KEY"] = "AIzaSyBVK27bUOa-sCkuF_6Ow85RrKkSAqFN0ro"
gemini = GeminiClient()


# ----------------------------------------------------
# PROMPT BUILDER (IMAGE ONLY)
# ----------------------------------------------------
def build_prompt(brand: Dict[str, Any]) -> str:
    brand_name = brand.get("brand_name", "")
    description = brand.get("description", "")
    brand_tone = brand.get("brand_tone", "modern")
    target_audience = brand.get("target_audience", "general")
    values = ", ".join(brand.get("brand_values", []))
    features = ", ".join(brand.get("features", []))
    primary_color = brand.get("brand_colors", {}).get("primary", "#ffffff")
    secondary_color = brand.get("brand_colors", {}).get("secondary", "#966fd6")
    brand_values_text = brand.get("brand_values_text", "")

    keywords = ", ".join(brand.get("website_analysis", {}).get("keywords", []))

    post_count = brand.get("post_count", 1)

    # ---- IMAGE STYLE POOL ----
    style_pool = [
        "High-end DSLR product photography",
        "Realistic studio lighting photography",
        "Natural-light event photography",
        "Macro detail photography",
        "Cinematic lifestyle photography",
        "Realistic tabletop product scene",
        "Modern smartphone UI showcase photography",
        "Soft daylight photography with real props",
        "Premium commercial photography style",
        "Warm festival/event celebration photography"
    ]
    style_pool_text = ", ".join(style_pool)

    return f"""
You are a senior content strategist and AI art director.
Create a {post_count}-day IMAGE-ONLY social media content plan for the brand {brand_name}.

========================================
### BRAND DETAILS
Description: {description}
Tone: {brand_tone}
Values: {values}
Audience: {", ".join(target_audience)}
Features: {", ".join(features)}
Brand Values Text: {brand_values_text}
Brand Primary Color: {primary_color}
Brand Secondary Color: {secondary_color}

Keywords to align with:
{keywords}

========================================
### IMAGE STYLE POOL (ROTATE ONE PER DAY)
Use exactly ONE of these styles for each day's image_prompt:
{style_pool_text}

(Include styles like dynamic event photography + typography posters)

========================================
### STRICT IMAGE PROMPT TEMPLATE (MANDATORY)
Each image_prompt MUST follow this structure:

"STYLE: [selected style from the style pool]

SCENE:
If photographic/cinematic style → 
Create a highly dynamic, emotionally charged event scene full of movement, depth, candid human interactions, DSLR motion, confetti, dramatic angles, QR usage moments, and celebration energy. Avoid static product shots.

If typography or graphic style → 
Create a bold, minimal, modern typography-focused poster. Use brand colors {primary_color} and {secondary_color} with high contrast gradients or soft abstract lighting. No objects or people. Visual theme: Problem → Solution for photographers. The design must look premium, viral, and clean.

COLORS: subtly apply brand colors {primary_color} and {secondary_color}.
THEME: event photography, celebration, storytelling, memories, human connection, OR photographer pain points depending on style.
LIGHTING: cinematic OR minimal-gradient light depending on style.
CAMERA: 1:1 Instagram square frame.
RESTRICTIONS: no text inside the photographic image, no drawn logos, no watermarks.
QUALITY: ultra-realistic or premium digital artwork depending on the style selection."

========================================
### OUTPUT FORMAT
Return only valid JSON.


{{
  "brand": "{brand_name}",
  "days": [
    {{
      "day": 1,
      "idea_title": "",
      "description": "",
      "hook_line": "",
      "caption": "",
      "hashtags": [],
      "image_prompt": ""
    }}
  ]
}}
"""


# ----------------------------------------------------
# CONTENT PLAN GENERATOR
# ----------------------------------------------------
def generate_content_plan() -> Dict[str, Any]:
    log.info("Generating content plan...")
    prompt = build_prompt(brand_config)
    try:
        return gemini.generate_json(prompt, temperature=0.7)
    except Exception as e:
        log.error(f"Content plan error: {e}")
        return {"error": str(e)}


# ----------------------------------------------------
# AUTO-DETECT IMAGE FORMAT
# ----------------------------------------------------
def detect_image_extension(img_bytes: bytes) -> str:
    if img_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if img_bytes[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if img_bytes[:4] == b"RIFF" and img_bytes[8:12] == b"WEBP":
        return ".webp"
    return ".img"


# ----------------------------------------------------
# LOGO OVERLAY FUNCTION
# ----------------------------------------------------
def add_logo_to_image(image_bytes: bytes, logo_path: str) -> bytes:
    """Overlays the logo onto the image and returns edited bytes."""

    base_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    logo = Image.open(logo_path).convert("RGBA")

    # Resize logo to 12% of image width
    logo_width = int(base_img.width * 0.12)
    ratio = logo_width / logo.width
    logo_height = int(logo.height * ratio)
    logo = logo.resize((logo_width, logo_height), Image.LANCZOS)

    # Position: bottom-right with padding
    padding = int(base_img.width * 0.02)
    x = base_img.width - logo_width - padding
    y = base_img.height - logo_height - padding

    # Paste with transparency
    base_img.paste(logo, (x, y), logo)

    # Convert back to bytes
    output = io.BytesIO()
    base_img.save(output, format="PNG")
    return output.getvalue()


def split_slides(prompt: str) -> list:
    slides = []

    # Normalize bullet separators
    cleaned = prompt.replace("Slide ", "Slide:")
    parts = cleaned.split("Slide:")

    # Extract only real slide text
    for p in parts:
        if p.strip():
            slides.append(p.strip())

    return slides

# ----------------------------------------------------
# GENERATE IMAGES + ADD LOGO
# ----------------------------------------------------
def generate_images(data: Dict[str, Any]) -> None:
    if "days" not in data:
        log.error("Invalid content JSON: no 'days' found")
        return

    out_dir = Path("generated_images")
    out_dir.mkdir(exist_ok=True)

    for day in data["days"]:
        day_num = day.get("day")
        prompt = day.get("image_prompt")
        if "Slide" in prompt or "slide" in prompt or "Carousel" in prompt:
            log.info(f"Detected carousel for day {day_num}")
            slides = split_slides(prompt)
            for idx, slide_prompt in enumerate(slides, start=1):
                save_path = out_dir / f"day_{day_num}_slide_{idx}.png"
                if os.path.exists(save_path):
                    print("path already exists")
                    continue
                log.info(f"Generating slide {idx}...")
                img = gemini.generate_image(slide_prompt, logo_path=logo_path)
                if img:
                    ext = detect_image_extension(img)
                    save_path = out_dir / f"day_{day_num}_slide_{idx}{ext}"
                    

                    with open(save_path, "wb") as f:
                        f.write(img)

                    log.info(f"Saved: {save_path}")
                else:
                    log.error((f"Image generation failed for day {day_num} slide_{idx}"))

            continue  # Skip normal flow

        if not prompt:
            log.warning(f"No image prompt for day {day_num}")
            continue
        rules = """
                ### IMAGE SIZE REQUIREMENT (EXTREMELY IMPORTANT)
                All images MUST be generated at:
                • 1080 × 1350 
                • 4:5 Instagram portrait aspect ratio

                STRICT RULES:
                - Do NOT generate 16:9, 1:1, 9:16, or any portrait/landscape format.
                - No cinematic horizontal layout.
                - No vertical poster layout.
                - The final frame MUST be a true square without borders.
                - The composition must fill the frame edge-to-edge.
                - The subject should not be too zoomed-out because of square framing.
                """
        prompt = prompt +  rules
        log.info(f"Generating AI image for day {day_num}...")

        try:
            filename = f"day_{day_num}.png"
            save_path = out_dir / filename
            if os.path.exists(save_path):
                print("path exists")
                continue
            ai_bytes = gemini.generate_image(prompt,logo_path)

            if not ai_bytes:
                log.error(f"Image generation failed for day {day_num}")
                continue

            # Add brand logo
            final_img_bytes = ai_bytes

            ext = detect_image_extension(ai_bytes)
            filename = f"day_{day_num}{ext}"
            save_path = out_dir / filename
            

            with open(save_path, "wb") as f:
                f.write(final_img_bytes)

            log.info(f"Saved final branded image: {save_path}")

        except Exception as e:
            log.error(f"Error processing image for day {day_num}: {e}")


# ----------------------------------------------------
# SAVE JSON
# ----------------------------------------------------
def save_json(data: Dict[str, Any]) -> str:
    out_dir = Path("generated_content")
    out_dir.mkdir(exist_ok=True)

    filename = f"content_plan_{brand_name}_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
    file_path = out_dir / filename

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    log.info(f"Saved content JSON: {file_path}")
    return str(file_path)



# ----------------------------------------------------
# MAIN EXECUTION
# ----------------------------------------------------
if __name__ == "__main__":
    print("Generating content plan...")

    # plan = generate_content_plan()
    with open("generated_content/theeventgallery_content_15.json", "r", encoding="utf-8") as f:
        plan = json.load(f)

    if "error" in plan:
        print("✖ Error:", plan["error"])
        exit()

    json_path = save_json(plan)
    print(f"✓ Content saved at: {json_path}")

    print("Generating branded images...")
    generate_images(plan)
    print("✓ All branded images generated successfully!")
