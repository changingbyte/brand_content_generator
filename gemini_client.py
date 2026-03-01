"""
Gemini API Client for Brand Content Generator

Wrapper around Google's Gemini API using the new google.genai package.
Adapted for brand content generation (no series config dependency).
"""

import os
import logging
from typing import Optional, Dict, Any
import base64
from pathlib import Path
import json
from PIL import Image
import io

log = logging.getLogger(__name__)

try:
    import google.genai as genai
    NEW_PACKAGE = True
except ImportError:
    try:
        import google.generativeai as genai_old
        genai = genai_old
        NEW_PACKAGE = False
    except ImportError:
        raise ImportError(
            "Neither google.genai nor google.generativeai is installed. "
            "Install with: pip install google-genai"
        )


class GeminiClient:
    """
    Client for interacting with Gemini API.
    Supports both new (google.genai) and old (google.generativeai) packages.
    """

    def __init__(self, api_key: Optional[str] = None, service_account_path: Optional[str] = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("Gemini API key not found. Set GEMINI_API_KEY or pass api_key.")

        self.use_new_package = NEW_PACKAGE
        self._video_error_shown = False

        if self.use_new_package:
            self.client = genai.Client(
                api_key=self.api_key,
            )
            
            # Initialize Vertex AI client with service account credentials
            self.video_client = None
            self._init_vertex_ai_client(service_account_path)
            
            self.default_model = self._detect_available_model()
        else:
            genai.configure(api_key=self.api_key)
            for model_name in ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]:
                try:
                    self.model = genai.GenerativeModel(model_name)
                    self.default_model = model_name
                    break
                except:
                    continue
            else:
                self.model = genai.GenerativeModel('gemini-pro')
                self.default_model = "gemini-pro"

    def _init_vertex_ai_client(self, service_account_path: Optional[str] = None) -> None:
        """Initialize Vertex AI client using service account credentials.
        Prefers: 1) service_account_path, 2) VERTEX_AI_CREDENTIALS env,
        3) GOOGLE_APPLICATION_CREDENTIALS env, 4) gen-lang-client-0152655858-1d54d45bbade.json in project root,
        5) any project-root *.json with type=service_account.
        """
        project_root = Path(__file__).parent
        # 4) Designated Vertex AI credential in project root
        default_vertex_creds = project_root / "gen-lang-client-0152655858-1d54d45bbade.json"

        sa_path = service_account_path
        if not sa_path:
            env_vertex = os.getenv("VERTEX_AI_CREDENTIALS")
            env_adc = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            for candidate in [env_vertex, env_adc, str(default_vertex_creds)]:
                if candidate and Path(candidate).exists():
                    sa_path = candidate
                    break
        if not sa_path:
            for json_file in sorted(project_root.glob("*.json")):
                try:
                    with open(json_file, "r") as f:
                        data = json.load(f)
                        if data.get("type") == "service_account" and "project_id" in data:
                            sa_path = str(json_file)
                            log.info("Found service account: %s", json_file.name)
                            break
                except Exception:
                    continue
        
        if sa_path and Path(sa_path).exists():
            try:
                with open(sa_path, 'r') as f:
                    sa_data = json.load(f)
                    project_id = sa_data.get('project_id')
                    location = os.getenv('GOOGLE_CLOUD_LOCATION', 'us-central1')
                    
                    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(Path(sa_path).resolve())
                    
                    self.video_client = genai.Client(
                        vertexai=True,
                        project=project_id,
                        location=location,
                    )
                    log.info("Vertex AI client initialized with service account: %s", project_id)
            except Exception as e:
                log.warning("Could not initialize Vertex AI client with service account: %s", e)
                self.video_client = None
        else:
            try:
                project_id = os.getenv('GOOGLE_CLOUD_PROJECT', 'gen-lang-client-0152655858')
                location = os.getenv('GOOGLE_CLOUD_LOCATION', 'us-central1')
                self.video_client = genai.Client(
                    vertexai=True,
                    project=project_id,
                    location=location,
                )
                log.warning("Vertex AI client initialized without service account (may have limited access)")
            except Exception as e:
                log.warning("Could not initialize Vertex AI client: %s", e)
                self.video_client = None

    def _detect_available_model(self) -> str:
        try:
            if hasattr(self.client, 'models') and hasattr(self.client.models, 'list'):
                models = list(self.client.models.list())
                preferred = [
                    "gemini-3-pro", "gemini-2.5-flash", "gemini-2.0-flash",
                    "gemini-1.5-flash", "gemini-1.5-pro"
                ]
                available = []
                for m in models:
                    name = getattr(m, 'name', "")
                    if '/' in name:
                        name = name.split('/')[-1]
                    available.append(name)
                for p in preferred:
                    if p in available:
                        return p
                if available:
                    return available[0]
        except Exception as e:
            log.debug("Could not list models: %s", e)
        return "gemini-1.5-flash"

    def list_available_models(self) -> list:
        try:
            if self.use_new_package and hasattr(self.client, 'models') and hasattr(self.client.models, 'list'):
                return sorted([m.name.split('/')[-1] for m in self.client.models.list() if hasattr(m, 'name')])
        except Exception as e:
            log.warning("Error listing models: %s", e)
        return []

    def _detect_image_models(self) -> list:
        """Return a list of supported Gemini image generation models."""
        supported = ["gemini-3-pro-image-preview", "gemini-2.5-flash-image"]
        available = self.list_available_models()
        return [m for m in supported if m in available]

    def generate(self, prompt: str, temperature: float = 0.9, model: Optional[str] = None) -> str:
        model_name = model or self.default_model

        try:
            if self.use_new_package:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"temperature": temperature}
                )

                if hasattr(response, 'text'):
                    return response.text
                if hasattr(response, 'candidates'):
                    if response.candidates:
                        cand = response.candidates[0]
                        if hasattr(cand, 'content'):
                            parts = cand.content.parts
                            texts = [p.text for p in parts if hasattr(p, 'text')]
                            return ''.join(texts)

                return str(response)
            else:
                if not hasattr(self, 'model') or model_name != self.default_model:
                    temp_model = genai.GenerativeModel(model_name)
                else:
                    temp_model = self.model

                response = temp_model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(temperature=temperature)
                )
                return response.text
        except Exception as e:
            err = str(e)
            if "404" in err or "not found" in err.lower():
                available = self.list_available_models()
                if available:
                    raise RuntimeError(
                        f"Gemini API error: Model '{model_name}' not found.\n"
                        f"Available models: {', '.join(available[:10])}"
                    )
            raise RuntimeError(f"Gemini API error: {err}")

    def generate_json(self, prompt: str, temperature: float = 0.7, model: Optional[str] = None, max_retries: int = 3) -> Dict[str, Any]:
        """Generate JSON response using Gemini API with retry logic."""
        import json
        import re
        
        json_prompt = prompt + "\n\nIMPORTANT: Return ONLY valid, complete JSON. Ensure all fields are fully completed. Do not truncate any text fields."
        
        for attempt in range(max_retries):
            try:
                model_name = model or self.default_model
                
                if self.use_new_package:
                    try:
                        response = self.client.models.generate_content(
                            model=model_name,
                            contents=json_prompt,
                            config={
                                "temperature": temperature,
                                "max_output_tokens": 8192,
                                "response_mime_type": "application/json"
                            }
                        )
                    except Exception as config_error:
                        if "response_mime_type" in str(config_error).lower() or "mime" in str(config_error).lower():
                            response = self.client.models.generate_content(
                                model=model_name,
                                contents=json_prompt,
                                config={
                                    "temperature": temperature,
                                    "max_output_tokens": 8192
                                }
                            )
                        else:
                            raise
                    
                    finish_reason = None
                    if hasattr(response, 'candidates') and len(response.candidates) > 0:
                        candidate = response.candidates[0]
                        if hasattr(candidate, 'finish_reason'):
                            finish_reason = candidate.finish_reason
                            if finish_reason and 'length' in str(finish_reason).lower() and attempt < max_retries - 1:
                                log.warning("Response truncated (finish_reason=%s), retrying with more tokens", finish_reason)
                                continue
                    
                    if hasattr(response, 'text'):
                        text = response.text
                    elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                        candidate = response.candidates[0]
                        if hasattr(candidate, 'content'):
                            content = candidate.content
                            if hasattr(content, 'parts'):
                                texts = []
                                for part in content.parts:
                                    if hasattr(part, 'text'):
                                        texts.append(part.text)
                                    elif isinstance(part, str):
                                        texts.append(part)
                                text = ''.join(texts) if texts else str(response)
                            elif hasattr(content, 'text'):
                                text = content.text
                            else:
                                text = str(response)
                        elif hasattr(candidate, 'text'):
                            text = candidate.text
                        else:
                            text = str(response)
                    else:
                        text = str(response)
                else:
                    text = self.generate(json_prompt, temperature, model)
                
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    json_match = re.search(r'\{.*\}', text, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(0)
                        if not json_str.strip().endswith('}'):
                            open_count = json_str.count('{')
                            close_count = json_str.count('}')
                            if open_count > close_count:
                                json_str += '}' * (open_count - close_count)
                        
                        try:
                            return json.loads(json_str)
                        except json.JSONDecodeError as e:
                            if attempt < max_retries - 1:
                                log.warning("JSON parsing failed (attempt %s/%s), retrying", attempt + 1, max_retries)
                                continue
                            else:
                                raise ValueError(f"Failed to parse JSON after {max_retries} attempts: {e}\nResponse (first 1000 chars): {text[:1000]}")
                    else:
                        if attempt < max_retries - 1:
                            log.warning("No JSON found in response (attempt %s/%s), retrying", attempt + 1, max_retries)
                            continue
                        else:
                            raise ValueError(f"No valid JSON found in response after {max_retries} attempts.\nResponse (first 1000 chars): {text[:1000]}")
                
            except Exception as e:
                if attempt < max_retries - 1:
                    log.warning("Error generating JSON (attempt %s/%s): %s, retrying", attempt + 1, max_retries, e)
                    continue
                else:
                    raise ValueError(f"Failed to generate JSON after {max_retries} attempts: {e}\nResponse (first 1000 chars): {text[:1000] if 'text' in locals() else 'N/A'}")
        
        raise ValueError(f"Failed to generate valid JSON after {max_retries} attempts")

    
    def prepare_inline_logo(self, logo_path, scale: float = 0.5):
        """Resize logo to a percentage (e.g., 0.1 = 10%) for safe inline usage."""
        img = Image.open(logo_path).convert("RGBA")

        # Calculate new proportional size
        new_width = int(img.width * scale)
        new_height = int(img.height * scale)

        # Resize
        img = img.resize((new_width, new_height), Image.LANCZOS)

        # Convert to bytes
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()


    def generate_image(self, prompt: str, logo_path: Optional[str] = None, model: Optional[str] = None) -> Optional[bytes]:
        if not self.use_new_package:
            log.warning("Image generation requires google.genai")
            return None

        candidates = self._detect_image_models()
        model_name = model if model in candidates else (candidates[0] if candidates else None)
        model_name = "gemini-2.5-flash-image"

        if not model_name:
            raise RuntimeError("No supported Gemini image model available.")



        contents = []
        contents.append({"text": prompt})

        # Add logo image as inline input
        print(f"logopath found {logo_path}")
        if logo_path:
            contents.append({
                "inlineData": {
                    "mimeType": "image/png",
                    "data": self.prepare_inline_logo(logo_path)
                }
            })

        try:
            response = self.client.models.generate_content(
                model=model_name,
                contents=contents,
                config={"response_modalities": ["Text", "Image"]},
            )

            for cand in getattr(response, 'candidates', []):
                for part in getattr(cand.content, 'parts', []):
                    if hasattr(part, 'inline_data') and part.inline_data:
                        data = part.inline_data.data
                        if data:
                            return data

        except Exception as e:
            raise RuntimeError(
                f"Image generation failed for model '{model_name}': {e}"
            )

        return None

    def generate_video(self, prompt: str, model: Optional[str] = None, image_paths: Optional[list] = None, **kwargs) -> Optional[bytes]:
        """Stable Veo video generator for Instagram reels (9:16 format)."""
        if not self.use_new_package:
            log.warning("Video generation requires google.genai")
            return None

        if not hasattr(self, "video_client") or self.video_client is None:
            log.warning("Vertex AI video client not configured")
            return None

        available = self.list_available_models()
        veo_models = [
            "veo-3.1-generate-001",
            "veo-3.1-fast-generate-001",
            "veo-2.0-generate-001",
        ]
        supported = [m for m in veo_models if m in available]

        if not supported:
            log.warning("Veo models not available for this API key")
            return None
  
        model_name = model if model in supported else supported[0]

        from google.genai.types import GenerateVideosConfig
        import time
        from pathlib import Path
        import urllib.request

        text_prompt = prompt

        if image_paths:
            ref_list = []
            for p in image_paths:
                if Path(p).exists():
                    ref_list.append(Path(p).name)

            if ref_list:
                text_prompt += (
                    "\n\nVISUAL REFERENCE INSTRUCTION:\n"
                    "Use the following images as style guidance only:\n"
                    + "\n".join(f"- {r}" for r in ref_list)
                    + "\nMatch lighting, colors, composition, and mood."
                )

        config = GenerateVideosConfig(
            aspect_ratio="9:16",
            **kwargs
        )

        safe_prompt = self._sanitize_prompt(text_prompt)
        max_retries = 2
        attempt = 0
        operation = None

        safe_prompt_lvl1 = self._sanitize_prompt(text_prompt)
        safe_prompt_lvl2 = (
            "Create a short abstract artistic video in 9:16 vertical."
            "Use non-specific shapes, lighting, colors, and camera motion only."
            "Avoid characters, humans, objects, brands, or copyrighted elements."
        )

        while attempt < max_retries:
            attempt += 1

            if attempt == 1:
                current_prompt = text_prompt
            elif attempt == 2:
                current_prompt = safe_prompt_lvl1
            else:
                current_prompt = safe_prompt_lvl2

            try:
                operation = self.video_client.models.generate_videos(
                    model=model_name,
                    prompt=current_prompt,
                    config=config
                )
                break

            except Exception as e:
                last_error = str(e)
                if "code': 3" in last_error or "guardrail" in last_error.lower():
                    if attempt < max_retries:
                        continue
                break

        if operation is None:
            log.warning("Video generation not available")
            return None

        for _ in range(180):
            if operation.done:
                break
            time.sleep(5)
            try:
                operation = self.video_client.operations.get(operation)
            except:
                pass

        if not operation.done:
            log.warning("Video generation timed out")
            return None

        if hasattr(operation, "error") and operation.error:
            log.error("Video generation error: %s", operation.error)
            return None

        if not hasattr(operation, "response") or operation.response is None:
            log.warning("No response payload returned by Veo")
            return None

        resp = operation.response

        if not hasattr(resp, "generated_videos") or not resp.generated_videos:
            log.warning("generated_videos missing in response")
            return None

        vid = resp.generated_videos[0]

        try:
            if hasattr(vid.video, "video_bytes") and vid.video.video_bytes:
                return bytes(vid.video.video_bytes)

            if hasattr(vid.video, "bytes") and vid.video.bytes:
                return bytes(vid.video.bytes)

            if hasattr(vid.video, "data") and vid.video.data:
                return bytes(vid.video.data)

            if hasattr(vid.video, "uri") and vid.video.uri:
                with urllib.request.urlopen(vid.video.uri) as r:
                    return r.read()

        except Exception as e:
            log.warning("Failed to extract video bytes: %s", e)
            return None

        log.warning("Could not extract video data")
        return None

    def _sanitize_prompt(self, text: str) -> str:
        forbidden = [
            "pixar", "disney", "marvel", "bollywood", "movie", "film",
            "anime", "naruto", "avengers", "iron man", "elsa", "frozen"
        ]
        t = text.lower()
        for word in forbidden:
            t = t.replace(word, "stylized")
        return t
