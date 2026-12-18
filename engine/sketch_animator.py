"""
Native Whiteboard Sketch Animation Engine (engine/sketch_animator.py) for AstroLab Studio.

Capabilities:
  1. Manual-First Workflow (Zero Unexpected API Quota Drain):
     - Does NOT auto-call Gemini image models during clip rendering by default.
     - If a whiteboard_sketch clip has no Board Media attached, renders a clean borderless
       typographic whiteboard card drawn in natural reading order (Title -> fast underline ->
       each bullet arrow + text line-by-line).
  2. Clean Background Stripping & Crisp Full-Contrast Ink Reveal:
     - Strips tinted, gray, or textured backgrounds via bilateral denoising + illumination
       normalization + border LAB distance check + morphological dust removal.
     - Uses per-character masked wide-brush reveal for text so every letter appears 100% crisp
       and legible right under the pen tip (zero blurry/faint letters or end-of-clip pop-in).
  3. Zero Double-Tracing + Accurate Text/Punctuation Grouping + Dynamic Phase Timing:
     - Eliminates inner-wall double tracing of hollow borders/frames via RETR_CCOMP filtering.
     - Clusters text words BEFORE arrows so thin letters ('i', 'l', 'I') are never misclassified
       as arrows, and absorbs dots/apostrophes/colons (i-dot, ':', ''') into their parent words
       in strict left-to-right order.
     - Allocates draw time proportionally to actual stroke content so simple divider lines or
       borders finish rapidly (<0.5s) instead of stalling for half the clip.
  4. Smooth Hand Tracking, Audio Sync (~85% draw + 15% clean hold), & Silent FFmpeg Encoding.
"""
from __future__ import annotations

import base64
import hashlib
import io
import math
import re
import subprocess
import textwrap
from pathlib import Path
from typing import Callable

import cv2
import imageio_ffmpeg
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

try:
    from google import genai as google_genai
    from google.genai import types as google_genai_types
except ImportError:
    google_genai = None
    google_genai_types = None

from engine.gemini_keys import get_key_pool
from engine.proc_utils import silent_popen_kwargs

WIDTH, HEIGHT = 1920, 1080
BASE_DIR = Path(__file__).resolve().parent.parent
HAND_IMG_PATH = BASE_DIR / "assets" / "sketch_hand" / "drawing-hand.png"
HAND_MASK_PATH = BASE_DIR / "assets" / "sketch_hand" / "hand-mask.png"

IMAGE_HTTP_TIMEOUT = 45
PREFERRED_IMAGE_MODELS = (
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-image-preview",
    "gemini-3-pro-image",
    "gemini-3-pro-image-preview",
    "gemini-3.1-flash-lite-image",
    "imagen-3.0-generate-002",
)
_CACHED_IMAGE_MODELS: list[str] | None = None

ASTRO_SKETCH_STYLE_PROMPT = (
    "Minimalist black-ink astrophysics and physics textbook line-art diagram on a pure solid white (#FFFFFF) background, "
    "crisp clean vector strokes, clear scientific labels, orbital/force vectors, and directional arrows, "
    "zero gray shading, zero gradients, zero background texture. "
    "16:9 widescreen horizontal whiteboard layout. "
    "Place the main cosmic or physics diagram cleanly in the center with generous white margins, "
    "and place short, legible black uppercase text labels around the sides connected by crisp pointer arrows. "
    "Pure solid black (#000000) lines only on pure solid white (#FFFFFF) background."
)
MEDICAL_SKETCH_STYLE_PROMPT = ASTRO_SKETCH_STYLE_PROMPT


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = (hex_color or "#F6F1E5").strip().lstrip("#")
    if len(h) != 6:
        return (246, 241, 229)
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return (246, 241, 229)


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/comicbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        try:
            return ImageFont.truetype(fp, size)
        except OSError:
            continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# 1. Optional Manual Gemini Sketch Generator (Not called automatically on render)
# ---------------------------------------------------------------------------

def _discover_image_models(base_dir: Path | None = None) -> list[str]:
    """Query Gemini models.list once per session and return available image-generation models."""
    global _CACHED_IMAGE_MODELS
    if _CACHED_IMAGE_MODELS is not None:
        return list(_CACHED_IMAGE_MODELS)

    pool = get_key_pool(base_dir or BASE_DIR)
    if not pool.has_keys():
        return []

    def _fetch(api_key: str) -> list[str]:
        resp = requests.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            params={"pageSize": 200}, headers={"x-goog-api-key": api_key},
            timeout=15,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"models.list HTTP {resp.status_code}: {resp.text[:160]}")
        models = resp.json().get("models", [])
        found: list[str] = []
        for m in models:
            name = (m.get("name") or "").replace("models/", "").strip()
            low = name.lower()
            methods = m.get("supportedGenerationMethods") or []
            if not name:
                continue
            if ("image" in low and "generateContent" in methods) or (
                "imagen" in low and ("predict" in methods or "generateImages" in methods)
            ):
                found.append(name)
        return found

    try:
        available = pool.execute_with_failover(_fetch)
    except Exception:
        available = []

    ordered: list[str] = []
    for pref in PREFERRED_IMAGE_MODELS:
        if pref in available:
            ordered.append(pref)
    for name in available:
        if name not in ordered:
            ordered.append(name)
    if not ordered:
        ordered = list(PREFERRED_IMAGE_MODELS[:4])

    _CACHED_IMAGE_MODELS = ordered
    return list(ordered)


def _build_medical_sketch_prompt(
    text: str,
    whiteboard_text: str = "",
    director_instructions: str = "",
) -> str:
    clean_spoken = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", (text or "")).strip()
    clean_wb = re.sub(r"\[\[([^\]]+)\]\]", r"\1", (whiteboard_text or "")).strip()
    clean_inst = (director_instructions or "").strip()

    topic_parts: list[str] = []
    if clean_wb:
        topic_parts.append(f"Key concepts / labels to illustrate: {clean_wb}")
    if clean_spoken:
        topic_parts.append(f"Narration context: {clean_spoken}")
    if clean_inst:
        topic_parts.append(f"Director visual notes: {clean_inst}")
    if not topic_parts:
        topic_parts.append("General astrophysics orbital mechanics and spacetime diagram with clear scientific labels and arrows.")

    return (
        f"Create a clean educational astrophysics whiteboard illustration.\n"
        f"{chr(10).join(topic_parts)}\n\n"
        f"STRICT VISUAL STYLE:\n{ASTRO_SKETCH_STYLE_PROMPT}"
    )


def _call_gemini_image_model(api_key: str, model_name: str, prompt: str) -> bytes:
    """Invoke a Gemini/Imagen image-generation model via google-genai SDK or REST fallback."""
    is_imagen = "imagen" in model_name.lower()

    if google_genai is not None and google_genai_types is not None:
        client = google_genai.Client(api_key=api_key)
        if is_imagen:
            result = client.models.generate_images(
                model=model_name,
                prompt=prompt,
                config=google_genai_types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="16:9",
                    output_mime_type="image/png",
                ),
            )
            generated = getattr(result, "generated_images", None) or []
            if generated and getattr(generated[0], "image", None):
                img_bytes = getattr(generated[0].image, "image_bytes", None)
                if img_bytes:
                    return bytes(img_bytes)
            raise RuntimeError(f"Imagen model {model_name} returned no image bytes.")
        else:
            cfg = google_genai_types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
                image_config=google_genai_types.ImageConfig(aspect_ratio="16:9"),
            )
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=cfg,
            )
            for cand in getattr(response, "candidates", None) or []:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        raw = inline.data
                        return raw if isinstance(raw, (bytes, bytearray)) else base64.b64decode(raw)
            raise RuntimeError(f"Gemini model {model_name} returned no inline image data.")

    if is_imagen:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:predict"
        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": "16:9"},
        }
        resp = requests.post(url, headers={"x-goog-api-key": api_key}, json=payload, timeout=IMAGE_HTTP_TIMEOUT)
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:220]}")
        preds = resp.json().get("predictions") or []
        if preds and preds[0].get("bytesBase64Encoded"):
            return base64.b64decode(preds[0]["bytesBase64Encoded"])
        raise RuntimeError(f"Imagen REST response had no image payload for {model_name}.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE", "TEXT"],
            "imageConfig": {"aspectRatio": "16:9"},
        },
    }
    resp = requests.post(url, headers={"x-goog-api-key": api_key}, json=payload, timeout=IMAGE_HTTP_TIMEOUT)
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:220]}")

    data = resp.json()
    for cand in data.get("candidates") or []:
        parts = (cand.get("content") or {}).get("parts") or []
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"])

    raise RuntimeError(f"Gemini model {model_name} returned no image part.")


def generate_astro_sketch_image(
    text: str,
    whiteboard_text: str = "",
    director_instructions: str = "",
    cache_dir: Path | None = None,
    base_dir: Path | None = None,
    force_regenerate: bool = False,
    log_cb: Callable[[str], None] | None = None,
) -> Path | None:
    """
    Manual-only helper (for explicit UI 'Generate Sketch' button clicks).
    Generates or loads a cached 16:9 black-ink astrophysics whiteboard diagram via Gemini.
    """
    def _emit(msg: str) -> None:
        if log_cb:
            log_cb(msg)
        else:
            print(msg)

    root = base_dir or BASE_DIR
    target_dir = cache_dir or (root / "output" / "sketch_cache")
    target_dir.mkdir(parents=True, exist_ok=True)

    sig_src = f"{(text or '').strip()}||{(whiteboard_text or '').strip()}||{(director_instructions or '').strip()}"
    digest = hashlib.sha256(sig_src.encode("utf-8")).hexdigest()[:12]
    out_png = target_dir / f"ai_sketch_{digest}.png"

    if not force_regenerate and out_png.exists() and out_png.stat().st_size > 1024:
        _emit(f"[Auto-Sketch] Using cached diagram: {out_png.name}")
        return out_png

    pool = get_key_pool(root)
    if not pool.has_keys():
        _emit("[Auto-Sketch] No Gemini API keys configured; please attach a Board Media image manually.")
        return None

    models = _discover_image_models(root)
    if not models:
        _emit("[Auto-Sketch] No Gemini image generation models available on active key.")
        return None

    prompt = _build_medical_sketch_prompt(text, whiteboard_text, director_instructions)
    last_err = ""
    for model_name in models:
        _emit(f"[Auto-Sketch] Generating 16:9 astrophysics diagram with {model_name}...")
        try:
            img_bytes = pool.execute_with_failover(
                lambda key, m=model_name: _call_gemini_image_model(key, m, prompt)
            )
            pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            pil_img.save(out_png, format="PNG")
            _emit(f"[Auto-Sketch] Saved clean diagram ({pil_img.width}x{pil_img.height}) -> {out_png.name}")
            return out_png
        except Exception as exc:
            last_err = str(exc)
            err_low = last_err.lower()
            if any(tok in err_low for tok in ("429", "resource_exhausted", "quota", "billing")):
                _emit(f"[Auto-Sketch] {model_name} quota/billing limit reached ({last_err[:120]}). Attach image manually instead.")
                break
            _emit(f"[Auto-Sketch] {model_name} unavailable/failed ({last_err[:120]}); trying next model...")

    _emit(f"[Auto-Sketch] Image generation unavailable ({last_err[:140]}). Attach Board Media image manually.")
    return None


# ---------------------------------------------------------------------------
# 2. Hand Assets & Warm Vanilla Whiteboard Canvas
# ---------------------------------------------------------------------------

def _get_extreme_coordinates(mask: np.ndarray) -> tuple[tuple[int, int], tuple[int, int]]:
    indices = np.where(mask >= 128)
    if len(indices[0]) == 0:
        return (0, 0), (mask.shape[1], mask.shape[0])
    x = indices[1]
    y = indices[0]
    return (int(np.min(x)), int(np.min(y))), (int(np.max(x)) + 1, int(np.max(y)) + 1)


def _preprocess_hand_assets(
    hand_path: Path = HAND_IMG_PATH,
    hand_mask_path: Path = HAND_MASK_PATH,
) -> tuple[np.ndarray, np.ndarray] | None:
    """Load and tightly crop drawing-hand.png + hand-mask.png."""
    if not hand_path.exists() or not hand_mask_path.exists():
        return None
    hand = cv2.imread(str(hand_path), cv2.IMREAD_COLOR)
    hand_mask = cv2.imread(str(hand_mask_path), cv2.IMREAD_GRAYSCALE)
    if hand is None or hand_mask is None:
        return None

    if hand_mask.shape[:2] != hand.shape[:2]:
        hand_mask = cv2.resize(hand_mask, (hand.shape[1], hand.shape[0]), interpolation=cv2.INTER_AREA)

    top_left, bottom_right = _get_extreme_coordinates(hand_mask)
    hand = hand[top_left[1] : bottom_right[1], top_left[0] : bottom_right[0]].copy()
    hand_mask = hand_mask[top_left[1] : bottom_right[1], top_left[0] : bottom_right[0]].copy()

    mask_f = hand_mask.astype(np.float32) / 255.0
    mask_inv_f = 1.0 - mask_f
    hand_premult = (hand.astype(np.float32) * mask_f[:, :, None]).astype(np.uint8)
    return hand_premult, mask_inv_f[:, :, None]


def _draw_hand_on_img(
    canvas_bgr: np.ndarray,
    hand_premult: np.ndarray,
    hand_mask_inv_3ch: np.ndarray,
    coord_x: int,
    coord_y: int,
) -> np.ndarray:
    ch, cw = canvas_bgr.shape[:2]
    hh, hw = hand_premult.shape[:2]

    x1 = max(0, coord_x)
    y1 = max(0, coord_y)
    x2 = min(cw, coord_x + hw)
    y2 = min(ch, coord_y + hh)
    if x1 >= x2 or y1 >= y2:
        return canvas_bgr

    sx1, sy1 = x1 - coord_x, y1 - coord_y
    sx2, sy2 = sx1 + (x2 - x1), sy1 + (y2 - y1)

    roi = canvas_bgr[y1:y2, x1:x2]
    m_inv = hand_mask_inv_3ch[sy1:sy2, sx1:sx2]
    h_crop = hand_premult[sy1:sy2, sx1:sx2]

    blended = (roi.astype(np.float32) * m_inv) + h_crop.astype(np.float32)
    roi[:] = np.clip(blended, 0, 255).astype(np.uint8)
    return canvas_bgr


def _build_vanilla_whiteboard_bg(
    whiteboard_text: str = "",
    bg_hex: str = "#F6F1E5",
) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Build 1920x1080 Warm Vanilla Whiteboard background (BGR) and inner drawing rect."""
    bg_rgb = _hex_to_rgb(bg_hex)
    pil = Image.new("RGB", (WIDTH, HEIGHT), bg_rgb)
    d = ImageDraw.Draw(pil)

    # Subtle floor band
    d.rectangle([0, 960, WIDTH, HEIGHT], fill=(228, 217, 199))
    d.line([(0, 960), (WIDTH, 960)], fill=(198, 185, 164), width=5)

    # Large presentation whiteboard with soft shadow
    bx1, by1, bx2, by2 = 110, 56, 1810, 960
    d.rounded_rectangle([bx1 + 12, by1 + 14, bx2 + 12, by2 + 14], radius=16, fill=(215, 206, 190))
    d.rounded_rectangle(
        [bx1, by1, bx2, by2], radius=16, fill=bg_rgb, outline=(45, 49, 56), width=10
    )

    # Marker tray
    d.rounded_rectangle(
        [800, by2 - 4, 1120, by2 + 18], radius=6, fill=(213, 217, 223), outline=(45, 49, 56), width=4
    )
    d.rounded_rectangle(
        [840, by2 - 14, 905, by2 - 2], radius=4, fill=(58, 124, 165), outline=(30, 30, 36), width=3
    )
    d.rounded_rectangle(
        [925, by2 - 16, 1005, by2 - 2], radius=4, fill=(230, 57, 70), outline=(30, 30, 36), width=3
    )

    # Optional title banner (supports [[highlighted]] phrases)
    top_pad = by1 + 26
    if whiteboard_text and whiteboard_text.strip():
        title_raw = whiteboard_text.strip().splitlines()[0].strip()
        clean_title = re.sub(r"\[\[([^\]]+)\]\]", r"\1", title_raw)
        has_hl = "[[" in title_raw
        font = _load_font(46)
        bbox = d.textbbox((0, 0), clean_title, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (WIDTH - tw) // 2
        ty = by1 + 26
        if has_hl:
            d.rounded_rectangle(
                [tx - 18, ty - 6, tx + tw + 18, ty + th + 10], radius=10, fill=(255, 230, 109)
            )
        d.text((tx, ty), clean_title, fill=(30, 30, 36), font=font)
        top_pad = ty + th + 24

    draw_x = bx1 + 52
    draw_y = top_pad
    draw_w = (bx2 - bx1) - 104
    draw_h = (by2 - 34) - draw_y

    bgr = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    return bgr, (draw_x, draw_y, draw_w, draw_h)


# ---------------------------------------------------------------------------
# 3. Clean Background Stripping & Line/Shading Separation (Zero Pixelation)
# ---------------------------------------------------------------------------

def _extract_clean_ink_and_composite(
    fitted_bgr: np.ndarray,
    board_bgr: np.ndarray,
    reveal_color: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Strip tinted, gray, or textured backgrounds completely and cleanly separate:
      - clean_ink:   uint8 binary mask (255 = crisp line-art & text strokes ONLY)
      - line_roi:    uint8 BGR with crisp anti-aliased ink lines on Warm Vanilla (#F6F1E5)
      - final_roi:   uint8 BGR with crisp ink + subtle pencil shading + optional vivid fills
      - ink_alpha:   float32 [0..1] crisp line opacity (strictly 0 on background)
    """
    h, w = fitted_bgr.shape[:2]

    # 1. Bilateral denoise to remove paper grain while preserving sharp ink/text edges
    denoised_bgr = cv2.bilateralFilter(fitted_bgr, d=7, sigmaColor=36, sigmaSpace=36)
    gray = cv2.cvtColor(denoised_bgr, cv2.COLOR_BGR2GRAY)

    # 2. Local background illumination normalization (flattens off-white/uneven paper to 255)
    k_bg = max(25, (min(h, w) // 24) | 1)
    k_bg = min(k_bg, 61)
    bg_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_bg, k_bg))
    bg_est = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, bg_kernel)
    bg_est = cv2.GaussianBlur(bg_est, (0, 0), sigmaX=max(5.0, k_bg / 4.0))
    norm_gray = np.clip(
        (gray.astype(np.float32) / np.maximum(bg_est.astype(np.float32), 1.0)) * 255.0, 0, 255
    ).astype(np.uint8)

    # 3. Estimate background color from outer border strip in LAB space
    border_px = np.concatenate([
        denoised_bgr[0:8, :, :].reshape(-1, 3),
        denoised_bgr[max(0, h - 8) :, :, :].reshape(-1, 3),
        denoised_bgr[:, 0:8, :].reshape(-1, 3),
        denoised_bgr[:, max(0, w - 8) :, :].reshape(-1, 3),
    ], axis=0)
    bg_med_bgr = np.median(border_px, axis=0).astype(np.uint8)
    bg_med_lab = cv2.cvtColor(bg_med_bgr.reshape(1, 1, 3), cv2.COLOR_BGR2LAB).astype(np.float32)[0, 0]
    img_lab = cv2.cvtColor(denoised_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab_dist = np.linalg.norm(img_lab - bg_med_lab[None, None, :], axis=2)

    # 4. Crisp linework & text mask ONLY
    adapt = cv2.adaptiveThreshold(
        norm_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 19, 15
    )
    dark_core = (norm_gray < 150).astype(np.uint8) * 255
    raw_ink = cv2.bitwise_or(adapt, dark_core)
    raw_ink[lab_dist < 14.0] = 0

    # 5. Morphological dust removal: keep letters/dots/punctuation, drop tiny random dust
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(raw_ink, connectivity=8)
    clean_ink = np.zeros_like(raw_ink)
    for lbl in range(1, num_lbl):
        area = int(stats[lbl, cv2.CC_STAT_AREA])
        bw = int(stats[lbl, cv2.CC_STAT_WIDTH])
        bh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
        if area < 6 and max(bw, bh) < 4:
            continue
        clean_ink[labels == lbl] = 255

    # Strong, crisp anti-aliased line ink alpha strictly localized to clean_ink
    ink_support = cv2.dilate(clean_ink, np.ones((3, 3), np.uint8), iterations=1)
    ink_alpha = np.clip((242.0 - norm_gray.astype(np.float32)) / 120.0, 0.0, 1.0)
    ink_alpha = np.where(ink_support > 0, ink_alpha, 0.0).astype(np.float32)

    # 6. Subtle interior pencil shading (strictly distinct from background, capped so backgrounds never paint)
    shade_mask = (norm_gray < 218) & (lab_dist >= 16.0) & (ink_support == 0)
    shade_alpha = np.zeros((h, w), dtype=np.float32)
    if (np.count_nonzero(shade_mask) / float(h * w)) < 0.45:
        raw_shade = np.clip((224.0 - norm_gray.astype(np.float32)) / 155.0, 0.0, 0.58)
        shade_alpha = np.where(shade_mask, raw_shade, 0.0).astype(np.float32)
        shade_alpha = cv2.GaussianBlur(shade_alpha, (3, 3), 0.0)

    # 7. Optional vivid foreground color fills (ONLY saturated foreground objects, NEVER tinted backgrounds)
    board_f = board_bgr.astype(np.float32)[None, None, :]
    ink_color_f = np.array([24.0, 24.0, 30.0], dtype=np.float32)[None, None, :]
    shade_color_f = np.array([105.0, 102.0, 96.0], dtype=np.float32)[None, None, :]

    color_alpha = np.zeros((h, w), dtype=np.float32)
    if reveal_color:
        hsv = cv2.cvtColor(denoised_bgr, cv2.COLOR_BGR2HSV)
        sat = hsv[:, :, 1].astype(np.float32)
        val = hsv[:, :, 2].astype(np.float32)
        vivid_mask = ((sat > 55.0) & (val > 45.0) & (lab_dist > 28.0)).astype(np.uint8) * 255
        vivid_mask = cv2.morphologyEx(vivid_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        if np.count_nonzero(vivid_mask) > 0:
            if (np.count_nonzero(vivid_mask) / float(h * w)) < 0.55:
                color_alpha = cv2.GaussianBlur(vivid_mask.astype(np.float32) / 255.0, (5, 5), 0.0) * 0.85

    # Line-only crisp canvas (what appears directly under the pen tip while drawing)
    base_canvas = np.broadcast_to(board_f, (h, w, 3)).copy()
    ia3 = ink_alpha[:, :, None]
    line_roi_f = base_canvas * (1.0 - ia3) + ink_color_f * ia3
    line_roi = np.clip(line_roi_f, 0, 255).astype(np.uint8)

    # Final finished canvas (subtle pencil shading + vivid fills + razor-sharp ink lines on top)
    final_f = base_canvas.copy()
    if np.any(color_alpha > 0.01):
        ca3 = color_alpha[:, :, None]
        final_f = final_f * (1.0 - ca3) + denoised_bgr.astype(np.float32) * ca3
    if np.any(shade_alpha > 0.01):
        sa3 = shade_alpha[:, :, None]
        final_f = final_f * (1.0 - sa3) + shade_color_f * sa3
    final_f = final_f * (1.0 - ia3) + ink_color_f * ia3
    final_roi = np.clip(final_f, 0, 255).astype(np.uint8)

    return clean_ink, line_roi, final_roi, ink_alpha


# ---------------------------------------------------------------------------
# 4. Single-Pass Strokes, Zero Double-Border Tracing, Crisp Character Masks
# ---------------------------------------------------------------------------

def _polyline_length(pts: np.ndarray) -> float:
    if len(pts) < 2:
        return 0.0
    diffs = np.diff(pts.astype(np.float32), axis=0)
    return float(np.sum(np.hypot(diffs[:, 0], diffs[:, 1])))


def _single_pass_polyline(cnt: np.ndarray, approx_eps: float) -> np.ndarray | None:
    """
    Convert a thin closed stroke ribbon into a clean single-pass open polyline (tip-to-tip),
    while preserving genuine hollow loops (circles, organ outlines, letter 'O') intact.
    """
    pts = cnt.reshape(-1, 2)
    n = len(pts)
    if n < 2:
        return None

    arc_len = float(cv2.arcLength(cnt, True))
    area = float(cv2.contourArea(cnt))

    # Thin solid stroke ribbon: slice once from sharp tip to opposite tip (never double back!)
    if n >= 12 and arc_len > 1.0 and (area / arc_len) < 4.5:
        k = max(2, min(6, n // 8))
        prev_pts = np.roll(pts, k, axis=0).astype(np.float32)
        next_pts = np.roll(pts, -k, axis=0).astype(np.float32)
        d_opp = np.hypot(next_pts[:, 0] - prev_pts[:, 0], next_pts[:, 1] - prev_pts[:, 1])
        tip_idx = int(np.argmin(d_opp))
        rolled = np.roll(pts, -tip_idx, axis=0)
        single = rolled[: (n // 2) + 1]
        approx = cv2.approxPolyDP(single.reshape(-1, 1, 2), approx_eps, False).reshape(-1, 2)
        return approx.astype(np.int32) if len(approx) >= 2 else single.astype(np.int32)

    approx = cv2.approxPolyDP(cnt, approx_eps, True).reshape(-1, 2)
    if len(approx) >= 3:
        approx = np.vstack([approx, approx[0:1]])
    return approx.astype(np.int32) if len(approx) >= 2 else None


def _stroke_thickness_from_dist(
    pts: np.ndarray,
    dist_map: np.ndarray,
    min_t: int,
    max_t: int,
) -> int:
    h, w = dist_map.shape[:2]
    xs = np.clip(pts[:, 0], 0, w - 1)
    ys = np.clip(pts[:, 1], 0, h - 1)
    vals = dist_map[ys, xs]
    pos = vals[vals > 0.0]
    med_r = float(np.median(pos)) if len(pos) > 0 else 2.0
    return max(min_t, min(max_t, int(round(med_r * 3.4)) + 5))


def _extract_component_strokes(
    comp_mask: np.ndarray,
    x0: int,
    y0: int,
    dist_map: np.ndarray,
    approx_eps: float = 1.4,
    min_t: int = 8,
    max_t: int = 20,
    is_fast_line: bool = False,
    external_only: bool = False,
    clip_mask_info: tuple[int, int, int, int, np.ndarray] | None = None,
) -> list[dict]:
    """
    Extract single-pass anti-aliased strokes with adaptive thickness.
    Uses RETR_CCOMP to skip redundant parallel inner walls of thin frames/borders so
    boxes and borders are NEVER traced twice.
    """
    mode = cv2.RETR_EXTERNAL if external_only else cv2.RETR_CCOMP
    contours, hierarchy = cv2.findContours(comp_mask, mode, cv2.CHAIN_APPROX_NONE)
    hier = hierarchy[0] if (hierarchy is not None and len(hierarchy) > 0) else None

    parent_areas: dict[int, float] = {}
    for idx, cnt in enumerate(contours):
        parent_areas[idx] = float(cv2.contourArea(cnt))

    items: list[dict] = []
    for idx, cnt in enumerate(contours):
        if len(cnt) < 3:
            continue
        # Skip inner-wall hole contour when it just parallels its parent border (e.g. a box frame)
        if hier is not None and hier[idx][3] >= 0:
            p_idx = int(hier[idx][3])
            p_area = parent_areas.get(p_idx, 0.0)
            c_area = parent_areas.get(idx, 0.0)
            if p_area > 0.0 and (c_area / p_area) > 0.65:
                continue

        poly = _single_pass_polyline(cnt, approx_eps=approx_eps)
        if poly is None or len(poly) < 2:
            continue
        poly = poly.copy()
        poly[:, 0] += x0
        poly[:, 1] += y0
        length = _polyline_length(poly)
        if length < 1.5:
            continue
        thick = _stroke_thickness_from_dist(poly, dist_map, min_t=min_t, max_t=max_t)
        # Straight simple borders/divider lines zip quickly (lower draw cost)
        cost = length * (0.22 if is_fast_line else 1.0)
        items.append({
            "pts": poly,
            "thickness": thick,
            "length": length,
            "cost": max(1.0, cost),
            "clip_roi": clip_mask_info,
        })

    if not items:
        ys, xs = np.where(comp_mask > 0)
        if len(xs) > 0:
            pts = np.array(
                [[x0 + int(xs.min()), y0 + int(ys.min())], [x0 + int(xs.max()), y0 + int(ys.max())]],
                dtype=np.int32,
            )
            thick = _stroke_thickness_from_dist(pts, dist_map, min_t=min_t, max_t=max_t)
            length = max(1.0, _polyline_length(pts))
            items.append({
                "pts": pts,
                "thickness": thick,
                "length": length,
                "cost": max(1.0, length * (0.22 if is_fast_line else 1.0)),
                "clip_roi": clip_mask_info,
            })
    return items


def _build_char_stroke_item(
    ch: dict,
    labels: np.ndarray,
    h: int,
    w: int,
) -> dict:
    """
    Build a single crisp left-to-right (or top-to-bottom) stroke item for one character,
    strictly clipped to that character's own dilated pixel mask so letters reveal at 100%
    sharpness under the pen with ZERO blurriness and ZERO spillover into adjacent letters.
    """
    pad = 2
    x0 = max(0, ch["x"] - pad)
    y0 = max(0, ch["y"] - pad)
    x1 = min(w, ch["x"] + ch["w"] + pad)
    y1 = min(h, ch["y"] + ch["h"] + pad)

    sub_raw = (labels[y0:y1, x0:x1] == ch["lbl"]).astype(np.uint8) * 255
    char_clip = cv2.dilate(sub_raw, np.ones((3, 3), np.uint8), iterations=1)
    clip_info = (y0, y1, x0, x1, char_clip)

    # Extract outer stroke path of the character so the pen tracks its true shape
    contours, _ = cv2.findContours(sub_raw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    best_poly = None
    best_len = -1.0
    for cnt in contours:
        if len(cnt) < 2:
            continue
        poly = _single_pass_polyline(cnt, approx_eps=1.0)
        if poly is not None and len(poly) >= 2:
            pl = _polyline_length(poly)
            if pl > best_len:
                best_len = pl
                best_poly = poly

    if best_poly is None:
        best_poly = np.array(
            [[0, 0], [max(1, ch["w"] - 1), max(1, ch["h"] - 1)]],
            dtype=np.int32,
        )
    else:
        best_poly = best_poly.copy()

    # Orient top-to-bottom / left-to-right so handwriting starts naturally
    if best_poly[0][0] > best_poly[-1][0] + 4:
        best_poly = best_poly[::-1].copy()

    best_poly[:, 0] += x0
    best_poly[:, 1] += y0

    # Generous brush thickness clipped cleanly to char_clip guarantees 100% sharp ink immediately!
    brush_t = max(16, int(max(ch["w"], ch["h"]) * 0.72))
    length = max(6.0, _polyline_length(best_poly))
    return {
        "pts": best_poly,
        "thickness": brush_t,
        "length": length,
        "cost": max(8.0, length * 1.45),
        "clip_roi": clip_info,
    }


def _order_items_nearest(
    items: list[dict],
    start_pt: tuple[float, float],
    top_down_bias: float = 0.22,
) -> list[dict]:
    """Order stroke items greedily by nearest endpoint to eliminate chaotic pen jumps."""
    if len(items) <= 1:
        return items
    remaining = list(items)
    ordered: list[dict] = []
    cur = np.array(start_pt, dtype=np.float32)

    while remaining:
        best_i = 0
        best_rev = False
        best_cost = float("inf")
        for i, it in enumerate(remaining):
            st = it["pts"]
            p0 = st[0].astype(np.float32)
            p1 = st[-1].astype(np.float32)
            d0 = float(np.hypot(p0[0] - cur[0], p0[1] - cur[1])) + top_down_bias * float(p0[1])
            d1 = float(np.hypot(p1[0] - cur[0], p1[1] - cur[1])) + top_down_bias * float(p1[1])
            if d0 < best_cost:
                best_cost = d0
                best_i = i
                best_rev = False
            if d1 < best_cost:
                best_cost = d1
                best_i = i
                best_rev = True
        chosen = remaining.pop(best_i)
        if best_rev:
            chosen = dict(chosen)
            chosen["pts"] = chosen["pts"][::-1].copy()
        ordered.append(chosen)
        cur = chosen["pts"][-1].astype(np.float32)
    return ordered


def _is_fast_structural_line_or_border(c: dict, canvas_w: int, canvas_h: int) -> bool:
    """Detect simple straight divider lines or large outer rectangular frames that should draw rapidly."""
    bw, bh = c["w"], c["h"]
    # Long horizontal or vertical divider rule
    if (bw >= canvas_w * 0.35 and bh <= 14) or (bh >= canvas_h * 0.35 and bw <= 14):
        return True
    # Large outer rectangular box border (high bbox area, very low ink fill ratio)
    bbox_area = max(1, bw * bh)
    fill = c["area"] / float(bbox_area)
    if bw >= canvas_w * 0.55 and bh >= canvas_h * 0.50 and fill < 0.08:
        return True
    return False


def _classify_and_order_semantic_phases(
    clean_ink: np.ndarray,
    reading_order_card: bool = False,
) -> dict[str, list[dict]]:
    """
    Partition all foreground ink components cleanly:
      - Step 1: Detect text words FIRST (including thin letters 'i', 'l', 'I') and absorb
                dots/colons/apostrophes into their exact parent words.
      - Step 2: Detect pointer lines, arrows, and dashed callouts from non-text components.
      - Step 3: Remaining components form Phase 1 (Main Illustration / Structural lines).

    When reading_order_card=True (typographic fallback cards with no uploaded diagram),
    orders lines top-to-bottom naturally (Title -> fast underline -> each bullet arrow + text).
    """
    h, w = clean_ink.shape[:2]
    dist_map = cv2.distanceTransform(clean_ink, cv2.DIST_L2, 5)
    num_lbl, labels, stats, centroids = cv2.connectedComponentsWithStats(clean_ink, connectivity=8)

    comps: list[dict] = []
    for lbl in range(1, num_lbl):
        x = int(stats[lbl, cv2.CC_STAT_LEFT])
        y = int(stats[lbl, cv2.CC_STAT_TOP])
        bw = int(stats[lbl, cv2.CC_STAT_WIDTH])
        bh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
        area = int(stats[lbl, cv2.CC_STAT_AREA])
        cx, cy = float(centroids[lbl][0]), float(centroids[lbl][1])
        comps.append({
            "lbl": lbl,
            "x": x, "y": y, "w": bw, "h": bh,
            "area": area, "cx": cx, "cy": cy,
        })

    if not comps:
        return {"phase1_diagram": [], "phase2_arrows": [], "phase3_text": []}

    # --- Step 1A: Identify Text Letter Candidates FIRST (includes 'i', 'l', 'I', '1') ---
    char_cands: list[dict] = []
    for c in comps:
        bw, bh, area = c["w"], c["h"], c["area"]
        aspect = bw / max(1.0, float(bh))
        fill = area / max(1.0, float(bw * bh))
        if 8 <= bh <= 78 and 2 <= bw <= 72 and 0.05 <= aspect <= 2.3 and area <= 4800 and fill >= 0.08:
            char_cands.append(c)

    parent = {c["lbl"]: c["lbl"] for c in char_cands}

    def _find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def _union(a: int, b: int) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb] = ra

    char_cands_sorted = sorted(char_cands, key=lambda c: (c["y"], c["x"]))
    for i in range(len(char_cands_sorted)):
        a = char_cands_sorted[i]
        for j in range(i + 1, len(char_cands_sorted)):
            b = char_cands_sorted[j]
            if b["y"] - (a["y"] + a["h"]) > 44:
                break
            max_h = max(a["h"], b["h"])
            min_h = min(a["h"], b["h"])
            if min_h / max(1.0, float(max_h)) < 0.32:
                continue
            if abs(a["cy"] - b["cy"]) <= 0.68 * max_h:
                horiz_gap = max(0, max(a["x"], b["x"]) - min(a["x"] + a["w"], b["x"] + b["w"]))
                if horiz_gap <= 1.70 * max_h:
                    _union(a["lbl"], b["lbl"])

    clusters: dict[int, list[dict]] = {}
    for c in char_cands:
        clusters.setdefault(_find(c["lbl"]), []).append(c)

    text_lbls: set[int] = set()
    word_boxes: list[dict] = []
    for clist in clusters.values():
        if len(clist) >= 2:
            xs0 = min(c["x"] for c in clist)
            ys0 = min(c["y"] for c in clist)
            xs1 = max(c["x"] + c["w"] for c in clist)
            ys1 = max(c["y"] + c["h"] for c in clist)
            cw_box, ch_box = xs1 - xs0, ys1 - ys0
            if cw_box >= ch_box * 0.65:
                for c in clist:
                    text_lbls.add(c["lbl"])
                word_boxes.append({
                    "x0": xs0, "y0": ys0, "x1": xs1, "y1": ys1,
                    "x": xs0, "cy": 0.5 * (ys0 + ys1), "h": max(12, ch_box),
                    "chars": list(clist),
                })

    # --- Step 1B: Absorb Dots ('i','j'), Colons (':'), Apostrophes ('''), Punctuation into Words ---
    if word_boxes:
        for c in comps:
            if c["lbl"] in text_lbls:
                continue
            bw, bh, area = c["w"], c["h"], c["area"]
            if max(bw, bh) > 32 or area > 750:
                continue
            best_wb = None
            best_dist = float("inf")
            for wb in word_boxes:
                wh = float(wb["h"])
                if (wb["x0"] - 0.55 * wh) <= c["cx"] <= (wb["x1"] + 0.95 * wh) and (
                    wb["y0"] - 0.70 * wh
                ) <= c["cy"] <= (wb["y1"] + 0.45 * wh):
                    dx = 0.0 if wb["x0"] <= c["cx"] <= wb["x1"] else min(abs(c["cx"] - wb["x0"]), abs(c["cx"] - wb["x1"]))
                    dy = 0.0 if wb["y0"] <= c["cy"] <= wb["y1"] else min(abs(c["cy"] - wb["y0"]), abs(c["cy"] - wb["y1"]))
                    d = math.hypot(dx, dy)
                    if d < best_dist:
                        best_dist = d
                        best_wb = wb
            if best_wb is not None:
                text_lbls.add(c["lbl"])
                best_wb["chars"].append(c)
                best_wb["x0"] = min(best_wb["x0"], c["x"])
                best_wb["y0"] = min(best_wb["y0"], c["y"])
                best_wb["x1"] = max(best_wb["x1"], c["x"] + c["w"])
                best_wb["y1"] = max(best_wb["y1"], c["y"] + c["h"])
                best_wb["x"] = best_wb["x0"]

    # Sort characters inside every word strictly left-to-right (stem before i-dot when x overlaps)
    for wb in word_boxes:
        wb["chars"].sort(key=lambda ch: (ch["x"] // 4, -ch["h"], ch["x"]))

    # --- Step 2: Identify Pointer Lines, Arrows & Dashed Pointers (strictly from NON-text) ---
    arrow_lbls: set[int] = set()
    arrow_comps: list[dict] = []
    dash_cands: list[dict] = []

    for c in comps:
        if c["lbl"] in text_lbls:
            continue
        bw, bh, area = c["w"], c["h"], c["area"]
        long_side = max(bw, bh)
        short_side = max(1, min(bw, bh))
        bbox_ratio = long_side / float(short_side)

        # Skip full-width divider lines from arrows (they belong to fast structural lines)
        if _is_fast_structural_line_or_border(c, w, h):
            continue

        is_arrow = False
        if 22 <= long_side <= int(0.55 * max(w, h)):
            # Avoid grabbing short isolated vertical strokes that look like single letters
            is_short_vertical = (bh > bw * 2.0) and (bh < 65)
            if not is_short_vertical:
                if bbox_ratio >= 2.3 and short_side <= 36:
                    is_arrow = True
                elif area <= 4500:
                    sub = (labels[c["y"] : c["y"] + bh, c["x"] : c["x"] + bw] == c["lbl"]).astype(np.uint8)
                    pts = np.column_stack(np.where(sub > 0))[:, ::-1].astype(np.float32)
                    if len(pts) >= 5:
                        (_, _), (rw, rh), _ = cv2.minAreaRect(pts)
                        rlong = max(rw, rh)
                        rshort = max(1.0, min(rw, rh))
                        if rlong >= 24.0 and (rlong / rshort) >= 2.8 and rshort <= 32.0:
                            is_arrow = True
        elif 7 <= long_side <= 22 and short_side <= 8 and area <= 140:
            sub = (labels[c["y"] : c["y"] + bh, c["x"] : c["x"] + bw] == c["lbl"]).astype(np.uint8)
            pts = np.column_stack(np.where(sub > 0))[:, ::-1].astype(np.float32)
            if len(pts) >= 4:
                (_, _), (rw, rh), _ = cv2.minAreaRect(pts)
                if max(rw, rh) / max(1.0, min(rw, rh)) >= 1.9 and min(rw, rh) <= 6.5:
                    dash_cands.append(c)

        if is_arrow:
            arrow_lbls.add(c["lbl"])
            arrow_comps.append(c)

    # Promote chained dashes (3+ nearby small dashes forming a dashed pointer line) into Phase 2
    if len(dash_cands) >= 3:
        d_parent = {c["lbl"]: c["lbl"] for c in dash_cands}

        def _dfind(a: int) -> int:
            while d_parent[a] != a:
                d_parent[a] = d_parent[d_parent[a]]
                a = d_parent[a]
            return a

        for i in range(len(dash_cands)):
            a = dash_cands[i]
            for j in range(i + 1, len(dash_cands)):
                b = dash_cands[j]
                if math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) <= 34.0:
                    ra, rb = _dfind(a["lbl"]), _dfind(b["lbl"])
                    if ra != rb:
                        d_parent[rb] = ra

        d_groups: dict[int, list[dict]] = {}
        for c in dash_cands:
            d_groups.setdefault(_dfind(c["lbl"]), []).append(c)
        for grp in d_groups.values():
            if len(grp) >= 3:
                for c in grp:
                    arrow_lbls.add(c["lbl"])
                    arrow_comps.append(c)

    # --- Step 3: Remaining Components Belong to Main Diagram / Structural Lines ---
    diagram_comps = [c for c in comps if c["lbl"] not in text_lbls and c["lbl"] not in arrow_lbls]

    # Group words into horizontal reading lines
    word_boxes.sort(key=lambda wb: wb["cy"])
    reading_lines: list[list[dict]] = []
    for wb in word_boxes:
        placed = False
        for line in reading_lines:
            avg_cy = sum(item["cy"] for item in line) / len(line)
            avg_h = sum(item["h"] for item in line) / len(line)
            if abs(wb["cy"] - avg_cy) <= max(20.0, 0.90 * avg_h):
                line.append(wb)
                placed = True
                break
        if not placed:
            reading_lines.append([wb])

    # Special clean reading order for text-only fallback cards:
    # Draw top-to-bottom row-by-row (Title -> fast underline -> Bullet 1 arrow+text -> Bullet 2...)
    if reading_order_card:
        row_events: list[tuple[float, float, list[dict]]] = []

        for line in reading_lines:
            line.sort(key=lambda wb: wb["x"])
            line_cy = sum(item["cy"] for item in line) / len(line)
            line_x = line[0]["x"]
            line_items = [_build_char_stroke_item(ch, labels, h, w) for wb in line for ch in wb["chars"]]
            row_events.append((line_cy, line_x, line_items))

        for c in arrow_comps:
            sub = (labels[c["y"] : c["y"] + c["h"], c["x"] : c["x"] + c["w"]] == c["lbl"]).astype(np.uint8) * 255
            items = _extract_component_strokes(sub, c["x"], c["y"], dist_map, approx_eps=1.2, min_t=8, max_t=14, is_fast_line=True)
            for it in items:
                if it["pts"][0][0] > it["pts"][-1][0]:
                    it["pts"] = it["pts"][::-1].copy()
            row_events.append((c["cy"], float(c["x"]), items))

        for c in diagram_comps:
            sub = (labels[c["y"] : c["y"] + c["h"], c["x"] : c["x"] + c["w"]] == c["lbl"]).astype(np.uint8) * 255
            items = _extract_component_strokes(sub, c["x"], c["y"], dist_map, approx_eps=1.4, min_t=8, max_t=14, is_fast_line=True)
            for it in items:
                if it["pts"][0][0] > it["pts"][-1][0]:
                    it["pts"] = it["pts"][::-1].copy()
            row_events.append((c["cy"], float(c["x"]), items))

        # Cluster row_events by vertical row (within 28px), then strictly left-to-right within each row!
        row_events.sort(key=lambda e: e[0])
        merged_rows: list[list[tuple[float, float, list[dict]]]] = []
        for ev in row_events:
            placed = False
            for r in merged_rows:
                avg_y = sum(item[0] for item in r) / len(r)
                if abs(ev[0] - avg_y) <= 28.0:
                    r.append(ev)
                    placed = True
                    break
            if not placed:
                merged_rows.append([ev])

        ordered_card_items: list[dict] = []
        for r in merged_rows:
            r.sort(key=lambda item: item[1])
            for _, _, its in r:
                ordered_card_items.extend(its)

        return {
            "phase1_diagram": [],
            "phase2_arrows": [],
            "phase3_text": ordered_card_items,
        }

    # --- Standard 3-Phase Diagram Order: Phase 1 (Diagram) -> Phase 2 (Arrows) -> Phase 3 (Text) ---
    if diagram_comps:
        diag_cx = float(np.mean([c["cx"] for c in diagram_comps]))
        diag_cy = float(np.mean([c["cy"] for c in diagram_comps]))
    else:
        diag_cx, diag_cy = w * 0.5, h * 0.5

    # Phase 1: Main Illustration & Anatomy (put fast outer borders/rules first briefly, then main anatomy)
    fast_rules = [c for c in diagram_comps if _is_fast_structural_line_or_border(c, w, h)]
    main_anatomy = [c for c in diagram_comps if not _is_fast_structural_line_or_border(c, w, h)]
    main_anatomy.sort(key=lambda c: (-c["area"], c["y"], c["x"]))

    p1_fast_items: list[dict] = []
    for c in fast_rules:
        sub = (labels[c["y"] : c["y"] + c["h"], c["x"] : c["x"] + c["w"]] == c["lbl"]).astype(np.uint8) * 255
        items = _extract_component_strokes(
            sub, c["x"], c["y"], dist_map, approx_eps=2.0, min_t=10, max_t=18, is_fast_line=True, external_only=True
        )
        p1_fast_items.extend(items)

    p1_raw: list[dict] = []
    for c in main_anatomy:
        sub = (labels[c["y"] : c["y"] + c["h"], c["x"] : c["x"] + c["w"]] == c["lbl"]).astype(np.uint8) * 255
        items = _extract_component_strokes(
            sub, c["x"], c["y"], dist_map, approx_eps=1.4, min_t=8, max_t=18, is_fast_line=False
        )
        items.sort(key=lambda it: it["length"], reverse=True)
        p1_raw.extend(items)

    if len(p1_raw) > 3:
        primary = p1_raw[:2]
        rest = _order_items_nearest(p1_raw[2:], tuple(primary[-1]["pts"][-1]), top_down_bias=0.20)
        phase1_items = p1_fast_items + primary + rest
    else:
        phase1_items = p1_fast_items + _order_items_nearest(p1_raw, (w * 0.5, h * 0.15), top_down_bias=0.20)

    # Phase 2: Pointer Lines & Arrows (top-to-bottom, oriented outward from diagram center)
    arrow_comps.sort(key=lambda c: (c["cy"], math.hypot(c["cx"] - diag_cx, c["cy"] - diag_cy)))
    phase2_items: list[dict] = []
    for c in arrow_comps:
        sub = (labels[c["y"] : c["y"] + c["h"], c["x"] : c["x"] + c["w"]] == c["lbl"]).astype(np.uint8) * 255
        items = _extract_component_strokes(sub, c["x"], c["y"], dist_map, approx_eps=1.2, min_t=8, max_t=14)
        for it in items:
            st = it["pts"]
            d_start = math.hypot(float(st[0][0]) - diag_cx, float(st[0][1]) - diag_cy)
            d_end = math.hypot(float(st[-1][0]) - diag_cx, float(st[-1][1]) - diag_cy)
            if d_start > d_end:
                it["pts"] = st[::-1].copy()
            phase2_items.append(it)

    # Phase 3: Text Labels & Annotations (strictly line-by-line top-to-bottom, left-to-right, per-char masked!)
    phase3_items: list[dict] = []
    for line in reading_lines:
        line.sort(key=lambda wb: wb["x"])
        for wb in line:
            for ch in wb["chars"]:
                phase3_items.append(_build_char_stroke_item(ch, labels, h, w))

    return {
        "phase1_diagram": phase1_items,
        "phase2_arrows": phase2_items,
        "phase3_text": phase3_items,
    }


def _draw_partial_stroke(
    reveal_mask: np.ndarray,
    pts: np.ndarray,
    fraction: float,
    thickness: int,
    clip_roi: tuple[int, int, int, int, np.ndarray] | None = None,
) -> tuple[float, float]:
    """
    Draw `fraction` (0..1) of polyline `pts` onto `reveal_mask` using smooth cv2.LINE_AA
    and return the active pen-tip coordinate (x, y).
    If `clip_roi` is supplied (for text characters), clips the wide brush strictly to
    that character's mask so the letter reveals at 100% crisp contrast with zero spillover.
    """
    if len(pts) == 0:
        return (0.0, 0.0)

    if len(pts) == 1 or fraction <= 0.0:
        tip = (float(pts[0][0]), float(pts[0][1]))
        poly = pts[:1]
    elif fraction >= 1.0:
        tip = (float(pts[-1][0]), float(pts[-1][1]))
        poly = pts
    else:
        diffs = np.diff(pts.astype(np.float32), axis=0)
        seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
        total = float(np.sum(seg_lens))
        if total <= 1e-4:
            tip = (float(pts[-1][0]), float(pts[-1][1]))
            poly = pts
        else:
            target = fraction * total
            accum = 0.0
            drawn_pts = [pts[0].astype(np.float32)]
            tip_arr = pts[0].astype(np.float32)
            for i, sl in enumerate(seg_lens):
                if accum + sl >= target:
                    rem = max(0.0, target - accum)
                    t = rem / max(sl, 1e-5)
                    tip_arr = pts[i].astype(np.float32) + diffs[i] * t
                    drawn_pts.append(tip_arr)
                    break
                accum += sl
                drawn_pts.append(pts[i + 1].astype(np.float32))
                tip_arr = pts[i + 1].astype(np.float32)
            poly = np.round(np.array(drawn_pts)).astype(np.int32)
            tip = (float(tip_arr[0]), float(tip_arr[1]))

    if clip_roi is not None:
        y0, y1, x0, x1, char_clip = clip_roi
        if fraction >= 1.0:
            # Complete character cleanly at 100% sharpness
            sub = reveal_mask[y0:y1, x0:x1]
            cv2.bitwise_or(sub, char_clip, dst=sub)
            return tip
        local = np.zeros((y1 - y0, x1 - x0), dtype=np.uint8)
        local_poly = poly.copy()
        local_poly[:, 0] -= x0
        local_poly[:, 1] -= y0
        if len(local_poly) >= 2:
            cv2.polylines(local, [local_poly], isClosed=False, color=255, thickness=thickness, lineType=cv2.LINE_AA)
        cv2.circle(
            local,
            (int(round(tip[0])) - x0, int(round(tip[1])) - y0),
            max(3, thickness // 2),
            255,
            -1,
            lineType=cv2.LINE_AA,
        )
        cv2.bitwise_and(local, char_clip, dst=local)
        sub = reveal_mask[y0:y1, x0:x1]
        cv2.bitwise_or(sub, local, dst=sub)
        return tip

    if len(poly) >= 2:
        cv2.polylines(reveal_mask, [poly], isClosed=False, color=255, thickness=thickness, lineType=cv2.LINE_AA)
    cv2.circle(
        reveal_mask,
        (int(round(tip[0])), int(round(tip[1]))),
        max(3, thickness // 2),
        255,
        -1,
        lineType=cv2.LINE_AA,
    )
    return tip


def _create_fallback_diagram(
    out_path: Path,
    whiteboard_text: str = "",
    spoken_text: str = "",
) -> Path:
    """
    Create a clean borderless typographic whiteboard card from the clip's own text
    when no Board Media image has been attached. (No redundant outer box border!)
    """
    img = Image.new("RGB", (1500, 820), (255, 255, 255))
    d = ImageDraw.Draw(img)
    ink = (20, 20, 26)
    title_font = _load_font(56)
    body_font = _load_font(42)

    raw_wb = (whiteboard_text or "").strip()
    clean_wb = re.sub(r"\[\[([^\]]+)\]\]", r"\1", raw_wb)
    lines = [ln.strip() for ln in clean_wb.splitlines() if ln.strip()]

    title = lines[0] if lines else "ASTROPHYSICS DIAGRAM"
    body_lines = lines[1:] if len(lines) > 1 else []
    if not body_lines and spoken_text:
        clean_spoken = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", spoken_text).strip()
        body_lines = textwrap.wrap(clean_spoken, width=46)[:5]

    d.text((70, 56), title[:54], fill=ink, font=title_font)
    # Crisp short underline strictly beneath the title
    tb = d.textbbox((70, 56), title[:54], font=title_font)
    ul_x2 = min(1420, max(tb[2] + 40, 620))
    d.line([(70, tb[3] + 18), (ul_x2, tb[3] + 18)], fill=ink, width=5)

    y = tb[3] + 72
    for bl in body_lines[:6]:
        clean_bl = bl.lstrip("-•* ").strip()
        wrapped = textwrap.wrap(clean_bl, width=48)[:2]
        # Clean bullet pointer arrow
        d.line([(78, y + 24), (128, y + 24)], fill=ink, width=5)
        d.polygon([(132, y + 24), (114, y + 14), (114, y + 34)], fill=ink)
        for wline in wrapped:
            d.text((156, y), wline, fill=ink, font=body_font)
            y += 62
        y += 30
        if y > 740:
            break

    img.save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# 5. Main Render Pipeline (Audio-Synced, Dynamic Timing, Silent FFmpeg)
# ---------------------------------------------------------------------------

def render_sketch_video(
    image_path: Path | str | None,
    output_mp4: Path | str,
    duration_sec: float = 6.0,
    fps: int = 24,
    whiteboard_text: str = "",
    show_hand: bool = True,
    bg_hex: str = "#F6F1E5",
    reveal_color: bool = True,
    audio_wav_path: Path | str | None = None,
    progress_cb: Callable[[float, str], None] | None = None,
    return_stats: bool = False,
    spoken_text: str = "",
) -> Path | tuple[Path, dict]:
    """
    Render a smooth, native-resolution whiteboard sketch video:
      - Strips tinted/gray/textured backgrounds completely onto Warm Vanilla (#F6F1E5)
      - Draws uploaded diagrams in strict Diagram -> Arrows -> Text order with zero double-tracing
      - Draws typographic fallback cards in natural top-to-bottom reading order
      - Reveals every text letter at 100% crispness right under the pen tip
      - Allocates phase durations proportionally so borders/lines never stall the clip
      - Completes drawing smoothly at 85% of duration_sec and holds crisp artwork to 100%
    """
    out_path = Path(output_mp4)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    img_path = Path(image_path) if image_path else None
    using_fallback_card = img_path is None or not img_path.exists()
    if using_fallback_card:
        img_path = _create_fallback_diagram(
            out_path.with_suffix(".fallback.png"),
            whiteboard_text=whiteboard_text,
            spoken_text=spoken_text,
        )

    banner_text = "" if using_fallback_card else whiteboard_text
    bg_bgr, (dx, dy, dw, dh) = _build_vanilla_whiteboard_bg(whiteboard_text=banner_text, bg_hex=bg_hex)
    bg_rgb = _hex_to_rgb(bg_hex)
    board_bgr = np.array([bg_rgb[2], bg_rgb[1], bg_rgb[0]], dtype=np.uint8)

    src = cv2.imread(str(img_path), cv2.IMREAD_UNCHANGED)
    if src is None:
        raise FileNotFoundError(f"Could not read sketch image: {img_path}")
    if src.ndim == 2:
        src = cv2.cvtColor(src, cv2.COLOR_GRAY2BGR)
    elif src.shape[2] == 4:
        alpha = src[:, :, 3:4].astype(np.float32) / 255.0
        white = np.full_like(src[:, :, :3], 255, dtype=np.float32)
        src = (src[:, :, :3].astype(np.float32) * alpha + white * (1.0 - alpha)).astype(np.uint8)

    sh, sw = src.shape[:2]
    scale = min(dw / float(sw), dh / float(sh))
    nw = max(16, int(round(sw * scale)))
    nh = max(16, int(round(sh * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
    fitted = cv2.resize(src, (nw, nh), interpolation=interp)

    ox = dx + (dw - nw) // 2
    oy = dy + (dh - nh) // 2

    # 1. Strip backgrounds & separate crisp ink lines from subtle shading/color
    clean_ink, line_roi, final_roi, ink_alpha = _extract_clean_ink_and_composite(
        fitted_bgr=fitted,
        board_bgr=board_bgr,
        reveal_color=reveal_color,
    )

    # 2. Extract semantic strokes (reading order for text cards, 3-phase explainer for diagrams)
    phases = _classify_and_order_semantic_phases(clean_ink, reading_order_card=using_fallback_card)
    p1 = phases["phase1_diagram"]
    p2 = phases["phase2_arrows"]
    p3 = phases["phase3_text"]

    total_frames = max(1, int(math.ceil(duration_sec * fps)))
    draw_end_frame = max(1, int(round(total_frames * 0.85)))

    def _build_phase_schedule(items: list[dict]) -> tuple[list[float], float]:
        cum = []
        tot = 0.0
        for it in items:
            tot += float(it.get("cost", it["length"]))
            cum.append(tot)
        return cum, tot

    p1_cum, p1_tot = _build_phase_schedule(p1)
    p2_cum, p2_tot = _build_phase_schedule(p2)
    p3_cum, p3_tot = _build_phase_schedule(p3)

    # Dynamic proportional time allocation based on actual stroke cost (never stall on 1 line!)
    total_cost = p1_tot + p2_tot + p3_tot
    if total_cost <= 0.0:
        p1_end = draw_end_frame
        p2_end = draw_end_frame
    else:
        w1 = p1_tot / total_cost
        w2 = min(0.20, p2_tot / total_cost) if p2_tot > 0 else 0.0
        w3 = p3_tot / total_cost
        # Re-normalize after capping arrows at 20%
        rem_sum = w1 + w2 + w3
        w1 /= rem_sum
        w2 /= rem_sum
        p1_end = int(round(draw_end_frame * w1)) if p1 else 0
        p2_end = p1_end + (int(round(draw_end_frame * w2)) if p2 else 0)
        if p3:
            p2_end = min(p2_end, max(0, draw_end_frame - 1))
        else:
            p2_end = draw_end_frame

    hand_assets = _preprocess_hand_assets() if show_hand else None
    reveal_mask = np.zeros((nh, nw), dtype=np.uint8)
    # Pre-allocate reusable low-RAM uint8/uint16 buffers (eliminates per-frame float32 OOM on 8 GB RAM)
    board_roi_u8 = np.broadcast_to(board_bgr.astype(np.uint8)[None, None, :], (nh, nw, 3)).copy()
    ink_alpha_u8 = np.clip(ink_alpha * 255.0, 0, 255).astype(np.uint8)
    buf_u16 = np.empty((nh, nw, 3), dtype=np.uint16)
    tmp_u16 = np.empty((nh, nw, 3), dtype=np.uint16)
    drawn_roi = np.empty((nh, nw, 3), dtype=np.uint8)
    frame = bg_bgr.copy()

    def _blend_u8_inplace(bg_u8: np.ndarray, fg_u8: np.ndarray, alpha_u8: np.ndarray, out_u8: np.ndarray) -> None:
        inv_a = (255 - alpha_u8)[:, :, None]
        fg_a = alpha_u8[:, :, None]
        np.multiply(bg_u8, inv_a, out=buf_u16, casting="unsafe")
        np.multiply(fg_u8, fg_a, out=tmp_u16, casting="unsafe")
        np.add(buf_u16, tmp_u16, out=buf_u16)
        np.right_shift(buf_u16, 8, out=buf_u16)
        np.copyto(out_u8, buf_u16, casting="unsafe")

    smooth_hx = float(ox + nw // 2)
    smooth_hy = float(oy + nh // 2)
    hand_initialized = False
    p_done = [0, 0, 0]

    def _advance_phase(
        phase_idx: int,
        items: list[dict],
        cum_costs: list[float],
        tot_cost: float,
        phase_progress: float,
    ) -> tuple[float, float] | None:
        if not items or tot_cost <= 0.0:
            return None
        target_c = max(0.0, min(1.0, phase_progress)) * tot_cost
        tip: tuple[float, float] | None = None
        while p_done[phase_idx] < len(items):
            idx = p_done[phase_idx]
            prev_c = cum_costs[idx - 1] if idx > 0 else 0.0
            cur_c = cum_costs[idx]
            it = items[idx]
            if cur_c <= target_c:
                tip = _draw_partial_stroke(
                    reveal_mask, it["pts"], 1.0, it["thickness"], clip_roi=it.get("clip_roi")
                )
                p_done[phase_idx] += 1
            else:
                frac = (target_c - prev_c) / max(1e-4, cur_c - prev_c)
                if frac > 0.0:
                    tip = _draw_partial_stroke(
                        reveal_mask, it["pts"], frac, it["thickness"], clip_roi=it.get("clip_roi")
                    )
                break
        return tip

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(fps),
        "-i", "-",
    ]
    if audio_wav_path is not None and Path(audio_wav_path).exists():
        ffmpeg_cmd.extend(["-i", str(audio_wav_path), "-c:a", "aac", "-b:a", "192k", "-shortest"])
    ffmpeg_cmd.extend([
        "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
        "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
        "-pix_fmt", "yuv420p", str(out_path),
    ])

    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **silent_popen_kwargs(),
    )

    shade_start_frame = int(round(draw_end_frame * 0.72))
    shade_end_frame = min(total_frames - 1, draw_end_frame + max(1, int(round(fps * 0.35))))
    wash_roi = np.empty((nh, nw, 3), dtype=np.uint8)

    try:
        for f_idx in range(total_frames):
            is_drawing = f_idx < draw_end_frame
            tip_roi: tuple[float, float] | None = None

            if is_drawing:
                if p1 and f_idx < p1_end:
                    prog = (f_idx + 1) / max(1, p1_end)
                    tip_roi = _advance_phase(0, p1, p1_cum, p1_tot, prog)
                elif p2 and f_idx < p2_end:
                    if p1 and p_done[0] < len(p1):
                        _advance_phase(0, p1, p1_cum, p1_tot, 1.0)
                    prog = (f_idx - p1_end + 1) / max(1, p2_end - p1_end)
                    tip_roi = _advance_phase(1, p2, p2_cum, p2_tot, prog)
                elif p3:
                    if p1 and p_done[0] < len(p1):
                        _advance_phase(0, p1, p1_cum, p1_tot, 1.0)
                    if p2 and p_done[1] < len(p2):
                        _advance_phase(1, p2, p2_cum, p2_tot, 1.0)
                    prog = (f_idx - p2_end + 1) / max(1, draw_end_frame - p2_end)
                    tip_roi = _advance_phase(2, p3, p3_cum, p3_tot, prog)

                # Zero-allocation crisp uint8 reveal
                eff_u8 = ((reveal_mask.astype(np.uint16) * ink_alpha_u8) >> 8).astype(np.uint8)
                _blend_u8_inplace(board_roi_u8, line_roi, eff_u8, drawn_roi)

                # Gently wash in subtle interior shading/fills near the end of drawing
                if not using_fallback_card and f_idx >= shade_start_frame:
                    wash_p = min(1.0, (f_idx - shade_start_frame) / max(1.0, float(shade_end_frame - shade_start_frame)))
                    wash_p = wash_p * wash_p * (3.0 - 2.0 * wash_p) * 0.75
                    _blend_u8_inplace(board_roi_u8, final_roi, reveal_mask, wash_roi)
                    cv2.addWeighted(drawn_roi, 1.0 - wash_p, wash_roi, wash_p, 0.0, dst=drawn_roi)
            else:
                if p1 and p_done[0] < len(p1):
                    _advance_phase(0, p1, p1_cum, p1_tot, 1.0)
                if p2 and p_done[1] < len(p2):
                    _advance_phase(1, p2, p2_cum, p2_tot, 1.0)
                if p3 and p_done[2] < len(p3):
                    _advance_phase(2, p3, p3_cum, p3_tot, 1.0)

                settle = min(
                    1.0,
                    (f_idx - draw_end_frame + 1) / max(1.0, float(shade_end_frame - draw_end_frame + 1)),
                )
                if settle >= 1.0 or using_fallback_card:
                    np.copyto(drawn_roi, final_roi)
                else:
                    eff_u8 = np.clip(reveal_mask.astype(np.uint16) + int(round((255 - 0) * settle)), 0, 255).astype(np.uint8)
                    _blend_u8_inplace(board_roi_u8, final_roi, eff_u8, drawn_roi)

            np.copyto(frame, bg_bgr)
            frame[oy : oy + nh, ox : ox + nw] = drawn_roi

            if show_hand and hand_assets is not None:
                hand_premult, hand_mask_inv = hand_assets
                if is_drawing:
                    if tip_roi is not None:
                        tx = ox + tip_roi[0]
                        ty = oy + tip_roi[1]
                        if not hand_initialized:
                            smooth_hx, smooth_hy = tx, ty
                            hand_initialized = True
                        else:
                            dist = math.hypot(tx - smooth_hx, ty - smooth_hy)
                            alpha_h = 0.72 if dist > 160.0 else 0.55
                            smooth_hx = smooth_hx * (1.0 - alpha_h) + tx * alpha_h
                            smooth_hy = smooth_hy * (1.0 - alpha_h) + ty * alpha_h
                    _draw_hand_on_img(frame, hand_premult, hand_mask_inv, int(round(smooth_hx)), int(round(smooth_hy)))
                else:
                    exit_p = min(1.0, (f_idx - draw_end_frame) / max(1, int(fps * 0.4)))
                    if exit_p < 1.0:
                        ex = int(round(smooth_hx + exit_p * 520))
                        ey = int(round(smooth_hy + exit_p * 420))
                        _draw_hand_on_img(frame, hand_premult, hand_mask_inv, ex, ey)

            proc.stdin.write(frame.tobytes())

            if progress_cb and (f_idx % 12 == 0 or f_idx + 1 == total_frames):
                progress_cb(
                    (f_idx + 1) / total_frames,
                    f"Sketching {out_path.name} ({f_idx + 1}/{total_frames})",
                )
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait()

    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg sketch encode failed with exit code {proc.returncode}")

    stats = {
        "phase1_strokes": len(p1),
        "phase2_strokes": len(p2),
        "phase3_strokes": len(p3),
        "p1_end_frame": p1_end,
        "p2_end_frame": p2_end,
        "draw_end_frame": draw_end_frame,
        "total_frames": total_frames,
        "image_path": str(img_path),
    }
    return (out_path, stats) if return_stats else out_path


def render_whiteboard_sketch(
    image_path: Path | None,
    audio_wav_path: Path,
    output_mp4: Path,
    duration_sec: float,
    fps: int = 24,
    sketch_style: str = "diagram",
    show_hand: bool = True,
    reveal_color: bool = True,
    whiteboard_text: str = "",
    spoken_text: str = "",
    director_instructions: str = "",
    cache_dir: Path | None = None,
    base_dir: Path | None = None,
    progress_cb: Callable[[float, str], None] | None = None,
    auto_generate: bool = False,
) -> tuple[Path, Path | None]:
    """
    Wrapper used by engine/renderer.py to render a whiteboard_sketch clip synced to audio.
    By default (auto_generate=False), does NOT call Gemini image generation so API quota is never drained.
    Attach custom diagrams manually in Board Media; if empty, renders a clean typographic whiteboard card.
    Returns (output_mp4_path, resolved_image_path).
    """
    resolved_img = image_path if (image_path and Path(image_path).exists()) else None
    if resolved_img is None:
        if auto_generate and (spoken_text or whiteboard_text or director_instructions):
            if progress_cb:
                progress_cb(0.05, "Auto-generating clean astrophysics sketch via Gemini...")
            resolved_img = generate_astro_sketch_image(
                text=spoken_text,
                whiteboard_text=whiteboard_text,
                director_instructions=director_instructions,
                cache_dir=cache_dir,
                base_dir=base_dir,
                log_cb=(lambda m: progress_cb(0.08, m)) if progress_cb else None,
            )
        elif progress_cb:
            progress_cb(0.05, "[Sketch] No Board Media attached — rendering dynamic text whiteboard card.")

    out = render_sketch_video(
        image_path=resolved_img,
        output_mp4=output_mp4,
        duration_sec=duration_sec,
        fps=fps,
        whiteboard_text=whiteboard_text,
        show_hand=show_hand,
        bg_hex="#F6F1E5",
        reveal_color=reveal_color,
        audio_wav_path=audio_wav_path,
        progress_cb=progress_cb,
        spoken_text=spoken_text,
    )
    return out, resolved_img