"""
Standalone AI Director (director.py) for AstroLab Studio (v7).
- Loads GEMINI_API_KEY and optional GEMINI_MODEL from .env using python-dotenv
- Dynamically discovers available generateContent models via Gemini models.list API
- Prefers fast high-quota flash/flash-lite models with 75s timeout and thinkingBudget=0
- Cleanly separates whiteboard_ref (text + [[highlights]]) from whiteboard_sketch (diagram only)
- Emits ready-to-copy sketch_prompt entries in Live Log for every whiteboard_sketch clip
- Never forces all clips to whiteboard_sketch on multi-clip scripts
- Strips all parenthetical/bracketed stage directions from spoken text
"""
import json
import math
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv

from engine.gemini_keys import get_key_pool

HTTP_TIMEOUT_SECONDS = 75
MODELS_LIST_TIMEOUT = 20

SYSTEM_PROMPT = """You are an expert astrophysics & astronomy YouTube documentary director for a faceless 2D doodle channel (AstroLab Studio) featuring:
- "doc" (displayed as Astro): energetic, young space-obsessed documentary host in a space hoodie with studio headphones around his neck
- "friend" (Guest slot): a documentary guest character interviewed by Astro! Available guest IDs:
    * "dr_nova"    : Dr. Nova (Astrophysicist & Cosmologist)
    * "commander"  : Commander Marcus (Astronaut & Mission Pilot)
    * "prof_orion" : Prof. Orion (Theoretical Physicist)
    * "eng_lyra"   : Eng. Lyra (Rocket & Telescope Engineer)
    * "friend"     : Sam (Curious Space Enthusiast)
    * "aria_ai"    : A.R.I.A. (Cosmic AI Hologram)
    * "dj_pulse"   : Pulse (Radio & SETI Analyst)
    * "dr_nightshift": Dr. Nightshift (Observatory Night-Shift Astronomer)
    * "leo_viz"    : Leo Viz (Cosmic Data Illustrator)
    * "max_thrust" : Max Thrust (Extreme Astrophysics Challenger)
    * "quanta"     : Quanta (Theoretical Physics Researcher)

Split the user's raw script and instructions into a JSON array of distinct clips (typically 1-2 sentences per clip, 4-7 seconds each).
Apply the AstroLab Edutainment Documentary Formula:
1. HOOK: Open clip #1 with high visual energy ("solo_focus" on "deep_space_stage" or lively "two_shot") + a punchy prop_icon and sfx ("cosmic_boom" or "whoosh").
2. VISUAL RHYTHM: Never keep the exact same mode/framing for more than 2 consecutive clips; alternate naturally between interview ("two_shot"), board callouts ("whiteboard_ref"), full-screen diagrams ("whiteboard_sketch"), and dramatic/funny punchlines ("solo_focus").
3. PLAYFUL LEARNING & EMOTIONAL ARC (RETENTION): NEVER leave both "doc_emotion" and "friend_emotion" as "neutral" on consecutive clips! Build an engaging rollercoaster of curiosity, wonder, surprise, and humor using "excited", "amazed", "laughing", "shocked", "confused", "playful", and "skeptical". ALWAYS give the listening character an active reaction (e.g., Guest explains with "excited" -> Host listens with "amazed" or "shocked"; Host jokes with "playful" -> Guest reacts with "laughing" or "sarcastic"). Use camera "dramatic_punch_in" on the biggest mind-blowing reveal or funniest punchline!
Vary the visual "mode" across clips so the video is dynamic and balanced:
- "two_shot": host and guest in the observatory lounge (default for documentary interview dialogue & back-and-forth)
- "solo_focus": single character framed cleanly on the deep space stage for dramatic cosmic reveals, thought experiments, or punchlines
- "whiteboard_ref": whiteboard or physics chalkboard with key astrophysics terms, numbers, equations, and [[highlighted]] bullet points + characters (use this for normal text/equation explanations that do NOT need a drawn diagram!)
- "whiteboard_sketch": FULL-SCREEN animated hand-drawn physics/astronomy diagram (hides both characters; use ONLY for visual orbits, black holes, spacetime curvature, stellar evolution, wave spectra, or cosmic mechanisms that truly need to be drawn — typically 3 to 5 clips in a 20-clip episode, NOT every clip!)
- "floating_overlay": single active character on green screen / transparent overlay

Each clip MUST be a JSON object with these exact keys:
- "mode": "two_shot" | "whiteboard_ref" | "whiteboard_sketch" | "solo_focus" | "chapter_card" | "floating_overlay" (NEVER output "whiteboard_reference"; use "whiteboard_ref" for equations/text+highlights and "whiteboard_sketch" ONLY for drawn diagrams!)
- "background": "observatory_lounge" | "astro_whiteboard" | "star_map_board" | "physics_chalkboard" | "deep_space_stage"
- "speaker": "doc" | "friend" (use "doc" for Astro/Host lines, and "friend" for the Guest's lines)
- "guest": "" (ALWAYS leave "" by default so the entire episode uses ONE consistent guest; only set a specific guest ID if multi-guest mode is explicitly requested)
- "chapter": short section title for the top documentary progress bar (e.g., "01. Phenomenon", "02. Relativity Math", "03. Observations")
- "citation": optional brief academic reference when citing a theory, constant, or mission (e.g., "Ref: Einstein (1915), General Relativity" or "Source: EHT Collaboration (2019)"), else ""
- "chart_data": optional quantitative scale comparison for "whiteboard_ref" formatted as "Label A: 11.2 km/s | Label B: 618 km/s | Label C: 150,000 km/s", else ""
- "board_sim": "" | "black_hole_sim" | "spacetime_well" | "kepler_orbit" | "doppler_wave" | "cosmic_scale" | "wormhole_bridge" | "gravitational_waves" | "time_dilation_clocks" | "quantum_entanglement" | "double_slit" | "pulsar_beam" | "supernova_collapse" | "big_bang_inflation" | "dark_matter_halo" | "hawking_radiation" | "lib:orbit" | "lib:gravitational_lensing" | "lib:redshift" | "lib:cosmic_expansion" | "lib:time_dilation" | "lib:wave_interference" (pick a live animated astrophysics simulation on "whiteboard_ref" clips when it matches the physics topic!)
- "text": ONLY the clean spoken words. NEVER include stage directions in parentheses/brackets like (smiling) or [shocked], and NEVER include literal laughter like "Ha ha ha".
- "doc_emotion": "neutral" | "playful" | "excited" | "amazed" | "sarcastic" | "angry" | "shocked" | "laughing" | "facepalm" | "skeptical" | "confused"
- "friend_emotion": same options (give the listener an active reaction!)
- "doc_arm": "rest" | "explain_open" | "both_hands_open" | "point_up" | "point_friend" | "hip" | "shrug" | "fist" | "wave" | "hands_on_head" | "facepalm" | "scratch_head"
- "friend_arm": same options
- "whiteboard_text": ALWAYS populate concise Title + 1-3 short bullet points whenever mode is "whiteboard_ref" or "whiteboard_sketch" (or background is a board). Wrap key astrophysics terms, constants, or values in double brackets like [[Event Horizon]] or [[300,000 km/s]] for yellow highlighter sweeps, and wrap real physics equations in $$...$$ (e.g. $$r_s = \\frac{2GM}{c^2}$$ or $$t' = \\frac{t}{\\sqrt{1 - v^2/c^2}}$$) on "physics_chalkboard" for university-grade math rendering! Leave "" on outer-space planet lounge dialogue clips.
- "sketch_prompt": ONLY populate when mode is "whiteboard_sketch" (leave "" for all other modes). Write a concise, clear image-generation prompt describing a minimalist black-ink physics/astrophysics textbook line-art diagram on a pure white (#FFFFFF) background with clean pointer arrows, orbital/vector lines, and short legible labels matching this clip's explanation.
- "sfx": "" | "pop" | "whoosh" | "ding" | "cosmic_boom" | "sparkle" | "sci_fi_blip" | "chalk" | "boing" | "wow_shimmer" | "gasp_whoosh" | "comic_pop" (use "wow_shimmer" for amazed cosmic wonder, "gasp_whoosh" for shocked/dramatic_punch_in, "comic_pop" for funny/playful banter, "cosmic_boom" for mind-blowing reveals, "chalk" for physics_chalkboard)
- "prop_icon": "" (leave "" by default unless the user explicitly asks for pop-up icons)
- "camera": "auto_speaker_focus" | "dramatic_punch_in" | "none" | "slow_zoom_in" | "focus_speaker" (ALWAYS use "none" on "whiteboard_ref" scenes so the board stays steady without zooming in!)
- "move_action": "none" | "walk_to_board" | "step_forward" | "step_back" (use "walk_to_board" when Astro transitions to explain on "whiteboard_ref")
- "board_reveal_delay": number in seconds (e.g., 1.5 if camera is "zoom_to_board", else 0)
- "overlay_format": "green_screen"

Return ONLY a valid JSON array."""

EXCLUDED_MODEL_SUBSTRINGS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "audio",
    "robotics",
    "aqa",
    "vision",
    "image",
    "lyria",
    "deep-research",
)

_DIAGRAM_CUES = (
    "diagram", "orbit", "black hole", "event horizon", "spacetime", "gravity",
    "curvature", "supernova", "neutron star", "pulsar", "accretion", "singularity",
    "galaxy", "redshift", "wavelength", "spectrum", "doppler", "fusion", "core",
    "nebula", "quasar", "wormhole", "eclipse", "parallax", "telescope", "lensing",
    "relativity", "quantum", "photon", "electron", "magnetic field", "solar wind",
    "exoplanet", "lagrange", "trajectory", "flowchart", "mechanism", "cross-section",
    "vector", "diagram", "cycle", "evolution",
)

_HIGHLIGHT_FACT_CUES = (
    "light-year", "light year", "billion", "million", "kelvin", "celsius",
    "km/s", "speed of light", "nasa", "jwst", "hubble", "einstein", "hawking",
    "mass", "density", "gravity", "percent", "parsec", "au", "solar mass",
    "discovered", "observed", "equation", "radius",
)


def _coerce_str(val: object, default: str = "") -> str:
    """Safely coerce None or non-string values to str."""
    if val is None:
        return default
    return str(val)


def _coerce_float(val: object, default: float = 0.0) -> float:
    """Safely coerce None or non-numeric values to float."""
    if val is None or val == "":
        return default
    try:
        num = float(val)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return num if math.isfinite(num) else default


def _coerce_bool(val: object, default: bool = False) -> bool:
    """Explicit bool coercion: accepts bools, numbers and 'true'/'false' strings."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val) and math.isfinite(float(val))
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "yes", "1", "on"):
            return True
        if low in ("false", "no", "0", "off", ""):
            return False
    return default


def _coerce_choice(val: object, valid: set, default: str) -> str:
    """Return the lowercased value if whitelisted, else the default."""
    choice = _coerce_str(val, default).strip().lower()
    return choice if choice in valid else default


def _strip_json_fences(text: str) -> str:
    """Strip a surrounding markdown code fence (```json ... ```) if present."""
    cleaned = (text or "").strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip() if m else cleaned


def strip_stage_directions(text: str | None) -> str:
    """Remove any parenthetical (...) or bracketed [...] stage directions from spoken text."""
    safe_text = _coerce_str(text, "")
    cleaned = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", safe_text)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _wants_whiteboard_sketch(instructions: str) -> bool:
    low = (instructions or "").lower()
    return any(
        tok in low
        for tok in (
            "whiteboard_sketch",
            "whiteboard sketch",
            "hand-drawn sketch",
            "hand drawn sketch",
            "sketch animation",
            "sketch mode",
            "diagram",
        )
    )


def _wants_all_clips_sketch(instructions: str, clip_count: int) -> bool:
    """Only force ALL clips to whiteboard_sketch if it's a single clip or explicitly requested."""
    if not _wants_whiteboard_sketch(instructions):
        return False
    if clip_count <= 1:
        return True
    low = (instructions or "").lower()
    return any(
        tok in low
        for tok in ("all clips", "every clip", "1 single clip", "single clip", "entire script as 1")
    )


def _default_sketch_prompt(text: str, whiteboard_text: str = "") -> str:
    clean_wb = re.sub(r"\[\[([^\]]+)\]\]", r"\1", (whiteboard_text or "")).strip()
    topic = clean_wb or (text or "astrophysics mechanism diagram").strip()[:160]
    return (
        f"Minimalist black-ink astrophysics and physics textbook line-art diagram explaining {topic}, "
        "on a pure solid white (#FFFFFF) background, 16:9 horizontal layout, crisp clean vector strokes, "
        "clear orbital/vector arrows and short uppercase English labels, zero gray background shading, zero gradients."
    )


def _extract_highlight_board_text(text: str) -> str:
    """Extract a clean short title + [[highlighted]] key phrase from a spoken Astro line."""
    clean = strip_stage_directions(text)
    if not clean:
        return "[[COSMIC FACT]]"
    # Pick capitalized medical/notable phrases or numbers first
    terms = re.findall(r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}|\d+(?:\.\d+)?%?)\b", clean)
    stop = {"The", "This", "That", "When", "Into", "From", "Instead", "Normally", "Every", "After", "First", "Second", "Third", "Once", "Within", "Imagine", "One", "Think"}
    picked = [t for t in terms if t not in stop][:2]
    words = clean.split()
    snippet = " ".join(words[:10]).rstrip(".,;:")
    if picked:
        hl = " • ".join(f"[[{p}]]" for p in picked)
        return f"{hl}\n- {snippet}"
    return f"[[KEY POINT]]\n- {snippet}"


def _normalize_clips(
    clips: list[dict],
    force_all_sketch: bool = False,
    lock_episode_guest: bool = True,
) -> list[dict]:
    valid_modes = {"two_shot", "whiteboard_ref", "whiteboard_sketch", "solo_focus", "chapter_card", "floating_overlay"}
    valid_bgs = {"observatory_lounge", "astro_whiteboard", "star_map_board", "physics_chalkboard", "deep_space_stage"}
    bg_aliases = {
        "vanilla_tea_room": "observatory_lounge",
        "cozy_tea_room": "observatory_lounge",
        "vanilla_whiteboard": "astro_whiteboard",
        "whiteboard_studio": "astro_whiteboard",
        "cork_evidence_board": "star_map_board",
        "doctor_office": "star_map_board",
        "slate_gray_board": "physics_chalkboard",
        "vanilla_minimal_stage": "deep_space_stage",
        "dramatic_stage": "deep_space_stage",
    }
    normalized = []
    for c in clips:
        if not isinstance(c, dict):
            continue
        mode = _coerce_str(c.get("mode"), "two_shot").strip().lower() or "two_shot"
        if mode in ("sketch", "whiteboard sketch", "hand_drawn_sketch", "hand-drawn sketch"):
            mode = "whiteboard_sketch"
        elif mode == "whiteboard_reference":
            mode = "whiteboard_sketch" if force_all_sketch else "whiteboard_ref"
        if mode not in valid_modes:
            mode = "whiteboard_sketch" if force_all_sketch else "two_shot"
        if force_all_sketch:
            mode = "whiteboard_sketch"

        raw_bg = _coerce_str(c.get("background"), "").strip()
        bg = bg_aliases.get(raw_bg, raw_bg)
        if bg not in valid_bgs:
            if mode in ("whiteboard_ref", "whiteboard_sketch"):
                bg = "astro_whiteboard"
            elif mode == "solo_focus":
                bg = "deep_space_stage"
            else:
                bg = "observatory_lounge"
        elif mode == "whiteboard_sketch":
            bg = "astro_whiteboard"

        speaker_raw = _coerce_str(c.get("speaker"), "doc").strip().lower()
        guest_raw = "" if lock_episode_guest else _coerce_str(c.get("guest"), "").strip().lower()
        valid_guests = {
            "", "dr_nova", "commander", "prof_orion", "eng_lyra", "friend", "aria_ai",
            "dj_pulse", "dr_nightshift", "leo_viz", "max_thrust", "quanta",
        }
        if guest_raw not in valid_guests:
            guest_raw = ""
        prop_raw = _coerce_str(c.get("prop_icon"), "").strip().lower()
        valid_props = {"", "idea", "alert", "black_hole", "rocket", "clock", "atom", "mind_blown"}
        if prop_raw not in valid_props:
            prop_raw = ""
        sim_raw = _coerce_str(c.get("board_sim"), "").strip().lower()
        valid_sims = {
            "", "black_hole_sim", "spacetime_well", "kepler_orbit", "doppler_wave", "cosmic_scale",
            "wormhole_bridge", "gravitational_waves", "time_dilation_clocks", "quantum_entanglement",
            "double_slit", "pulsar_beam", "supernova_collapse", "big_bang_inflation",
            "dark_matter_halo", "hawking_radiation", "custom_ai",
        }
        # Trusted sim-library entries (engine/sim_library.py) pass through
        # as "lib:<name>"; pipeline.apply_sim_library expands them to code.
        lib_sims = {
            "lib:orbit", "lib:gravitational_lensing", "lib:redshift",
            "lib:cosmic_expansion", "lib:time_dilation", "lib:wave_interference",
        }
        if sim_raw not in valid_sims and sim_raw not in lib_sims:
            sim_raw = ""
        clean_text = strip_stage_directions(_coerce_str(c.get("text"), ""))
        raw_chapter = _coerce_str(c.get("chapter"), "").strip()
        raw_wb_peek = _coerce_str(c.get("whiteboard_text"), "").strip()
        if not clean_text and not (mode == "chapter_card" and (raw_chapter or raw_wb_peek)):
            continue
        valid_emotions = {
            "neutral", "playful", "excited", "amazed", "sarcastic", "angry",
            "shocked", "laughing", "facepalm", "skeptical", "confused",
        }
        valid_arms = {
            "rest", "explain_open", "both_hands_open", "point_up", "point_friend",
            "hip", "shrug", "fist", "wave", "hands_on_head", "facepalm", "scratch_head",
        }
        valid_sfx = {
            "", "pop", "whoosh", "ding", "cosmic_boom", "sparkle", "sci_fi_blip",
            "chalk", "boing", "wow_shimmer", "gasp_whoosh", "comic_pop",
        }
        valid_cameras = {
            "auto_speaker_focus", "dramatic_punch_in", "none",
            "slow_zoom_in", "focus_speaker", "zoom_to_board",
        }
        valid_moves = {"none", "walk_to_board", "step_forward", "step_back"}
        valid_overlay_formats = {"green_screen", "transparent"}
        valid_sketch_styles = {"diagram", "photo"}
        wb_text = _coerce_str(c.get("whiteboard_text"), "").strip()
        if mode in ("whiteboard_ref", "whiteboard_sketch") and not wb_text:
            wb_text = _extract_highlight_board_text(clean_text)

        sketch_prompt = _coerce_str(c.get("sketch_prompt"), "").strip()
        if mode == "whiteboard_sketch" and not sketch_prompt:
            sketch_prompt = _default_sketch_prompt(clean_text, wb_text)
        elif mode != "whiteboard_sketch":
            sketch_prompt = ""

        raw_sp = c.get("sim_params")
        clean_sim_params: dict[str, float] = {}
        if isinstance(raw_sp, dict):
            for sp_k, sp_v in raw_sp.items():
                if isinstance(sp_k, str) and sp_k.isidentifier():
                    num_v = _coerce_float(sp_v, float("nan"))
                    if math.isfinite(num_v):
                        clean_sim_params[sp_k] = num_v
        normalized.append(
            {
                "mode": mode,
                "background": bg,
                "speaker": "friend" if speaker_raw == "friend" else "doc",
                "guest": guest_raw,
                "chapter": _coerce_str(c.get("chapter"), "").strip(),
                "citation": _coerce_str(c.get("citation"), "").strip(),
                "chart_data": _coerce_str(c.get("chart_data"), "").strip(),
                "board_sim": sim_raw,
                "sim_params": clean_sim_params,
                "custom_sim_code": "",  # never pass model-supplied code through
                "quiz_card": _coerce_str(c.get("quiz_card"), "").strip(),
                "show_nameplate": _coerce_bool(c.get("show_nameplate"), False),
                "text": clean_text,
                "doc_emotion": _coerce_choice(c.get("doc_emotion"), valid_emotions, "neutral"),
                "friend_emotion": _coerce_choice(c.get("friend_emotion"), valid_emotions, "neutral"),
                "doc_arm": _coerce_choice(c.get("doc_arm"), valid_arms, "explain_open"),
                "friend_arm": _coerce_choice(c.get("friend_arm"), valid_arms, "hip"),
                "whiteboard_text": wb_text,
                "whiteboard_image": "",  # never pass model-supplied media paths through
                "sketch_video": "",  # never pass model-supplied media paths through
                "sketch_prompt": sketch_prompt,
                "board_reveal_delay": min(30.0, max(0.0, _coerce_float(c.get("board_reveal_delay"), 0.0))),
                "sfx": _coerce_choice(c.get("sfx"), valid_sfx, ""),
                "prop_icon": prop_raw,
                "camera": _coerce_choice(c.get("camera"), valid_cameras, "auto_speaker_focus"),
                "move_action": _coerce_choice(c.get("move_action"), valid_moves, "none"),
                "sketch_style": _coerce_choice(c.get("sketch_style"), valid_sketch_styles, "diagram"),
                "show_hand": _coerce_bool(c.get("show_hand"), True),
                "reveal_color": _coerce_bool(c.get("reveal_color"), True),
                "overlay_format": _coerce_choice(c.get("overlay_format"), valid_overlay_formats, "green_screen"),
            }
        )
    return normalized


def _rank_model(name: str) -> tuple:
    """Rank fast, high-quota flash-lite and flash models highest."""
    lower = name.lower()
    is_flash = "flash" in lower
    is_lite = "lite" in lower
    is_preview_or_exp = ("preview" in lower) or ("exp" in lower)

    m = re.search(r"gemini-(\d+(?:\.\d+)?)", lower)
    version = float(m.group(1)) if m else 0.0

    # Prefer stable 2.5+ flash-lite first (highest free quota & fastest JSON), then flash
    is_25_plus_lite = is_flash and is_lite and version >= 2.5 and not is_preview_or_exp
    is_25_plus_flash = is_flash and not is_lite and version >= 2.5 and not is_preview_or_exp

    return (
        1 if is_25_plus_lite else 0,
        1 if is_25_plus_flash else 0,
        1 if is_flash else 0,
        version,
        0 if is_preview_or_exp else 1,
        name,
    )


def get_available_gemini_models(base_dir: Path | None = None) -> list[str]:
    """
    Query Gemini models.list(), filter for generateContent models (excluding
    embedding, imagen, veo, tts, audio, robotics, etc.), and rank fast flash models first.
    """
    base = base_dir or Path(__file__).resolve().parent
    pool = get_key_pool(base)
    if not pool.has_keys():
        return []

    url = "https://generativelanguage.googleapis.com/v1beta/models"
    try:
        def _list(api_key: str) -> list[dict]:
            resp = requests.get(url, params={"pageSize": 100}, headers={"x-goog-api-key": api_key}, timeout=MODELS_LIST_TIMEOUT)
            if not resp.ok:
                raise RuntimeError(f"models.list failed ({resp.status_code})")
            return resp.json().get("models", [])
        raw_models = pool.execute_with_failover(_list)
    except Exception:
        return []

    models: list[str] = []
    for item in raw_models:
        if not isinstance(item, dict):
            continue
        methods = item.get("supportedGenerationMethods") or []
        if "generateContent" not in methods:
            continue
        raw_name = _coerce_str(item.get("name"), "")
        short_name = raw_name.replace("models/", "").strip()
        lower = short_name.lower()
        if not lower.startswith("gemini"):
            continue
        if any(bad in lower for bad in EXCLUDED_MODEL_SUBSTRINGS):
            continue
        models.append(short_name)

    models.sort(key=_rank_model, reverse=True)
    return models


class _EmptyResponseError(RuntimeError):
    """Raised when Gemini returns an empty response (e.g., safety/token stop or missing text)."""


class _InvalidResponseError(RuntimeError):
    """Raised when Gemini returns unparseable JSON; retryable with another model/key."""


def _call_gemini(prompt: str, api_key: str, model: str) -> list[dict]:
    """Call Gemini REST API with 75s timeout, JSON mode, and thinkingBudget=0 for fast output."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": f"{SYSTEM_PROMPT}\n\n{prompt}"}]}],
        "generationConfig": {
            "temperature": 0.35,
            "maxOutputTokens": 32768,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    resp = requests.post(url, headers={"x-goog-api-key": api_key}, json=payload, timeout=HTTP_TIMEOUT_SECONDS)
    if resp.status_code == 400 and "thinking" in (getattr(resp, "text", None) or "").lower():
        payload["generationConfig"].pop("thinkingConfig", None)
        resp = requests.post(url, headers={"x-goog-api-key": api_key}, json=payload, timeout=HTTP_TIMEOUT_SECONDS)
    if not resp.ok:
        try:
            err_msg = _coerce_str(resp.json().get("error", {}).get("message"), (getattr(resp, "text", None) or "")[:300])
        except Exception:
            err_msg = (getattr(resp, "text", None) or "")[:300]
        raise RuntimeError(f"Gemini API error ({resp.status_code}) on model '{model}': {err_msg}")

    data = resp.json() or {}
    candidates = data.get("candidates") or []
    if not candidates:
        block_reason = (data.get("promptFeedback") or {}).get("blockReason") or "NO_CANDIDATES"
        raise _EmptyResponseError(f"Gemini model '{model}' returned no candidates (finish_reason={block_reason}).")

    cand = candidates[0] if isinstance(candidates[0], dict) else {}
    finish_reason = _coerce_str(cand.get("finishReason"), "UNKNOWN")
    content = cand.get("content") or {}
    parts = content.get("parts") or []
    raw_text = "".join(_coerce_str(p.get("text"), "") for p in parts if isinstance(p, dict)).strip()
    if not raw_text:
        raw_text = (getattr(cand, "text", None) or _coerce_str(cand.get("text"), "")).strip()

    if not raw_text:
        raise _EmptyResponseError(
            f"Gemini model '{model}' returned empty text (finish_reason={finish_reason})."
        )

    try:
        parsed = json.loads(_strip_json_fences(raw_text))
    except json.JSONDecodeError as exc:
        raise _InvalidResponseError(
            f"Gemini model '{model}' returned invalid JSON ({exc}); retrying with another model/key."
        ) from exc
    if not isinstance(parsed, list) or len(parsed) == 0:
        raise _EmptyResponseError(
            f"Gemini model '{model}' returned an empty or non-array JSON response (finish_reason={finish_reason})."
        )
    return _normalize_clips(parsed, force_all_sketch=False)


def _call_ollama(prompt: str, model: str = "llama3.2") -> list[dict]:
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model,
        "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}",
        "format": "json",
        "stream": False,
    }
    resp = requests.post(url, json=payload, timeout=90)
    resp.raise_for_status()
    raw = _strip_json_fences(_coerce_str(resp.json().get("response"), "").strip())
    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end == -1:
        raise RuntimeError("Ollama did not return a JSON array.")
    return _normalize_clips(json.loads(raw[start : end + 1]), force_all_sketch=False)


def _offline_parse(
    raw_script: str | None,
    instructions: str | None = "",
    lock_episode_guest: bool = True,
    academic_level: str = "university",
) -> list[dict]:
    """
    Smart local rule-based splitter that produces a realistic mix of:
      - two_shot (tea room banter)
      - solo_focus (punchy Friend reactions / reveals)
      - whiteboard_ref (key factual Doc lines with [[highlighted]] text)
      - whiteboard_sketch (ONLY ~20% / up to 4-5 longest visual Doc explanations)
    Only assigns whiteboard_sketch to all clips when it's a single clip or explicitly requested.
    """
    safe_script = _coerce_str(raw_script, "")
    safe_inst = _coerce_str(instructions, "")
    lines = [ln.strip() for ln in safe_script.strip().splitlines() if ln.strip()]
    if not lines:
        return []

    guest_tag_map = {
        "dr. nova": "dr_nova", "dr nova": "dr_nova", "nova": "dr_nova",
        "commander": "commander", "cmdr": "commander", "cmdr. marcus": "commander", "marcus": "commander", "astronaut": "commander",
        "prof. orion": "prof_orion", "prof orion": "prof_orion", "orion": "prof_orion", "prof": "prof_orion", "professor": "prof_orion",
        "eng. lyra": "eng_lyra", "eng lyra": "eng_lyra", "lyra": "eng_lyra", "engineer": "eng_lyra",
        "friend": "friend", "sam": "friend", "guest": "",
        "aria": "aria_ai", "a.r.i.a.": "aria_ai", "ai": "aria_ai", "hologram": "aria_ai",
        "pulse": "dj_pulse", "dj pulse": "dj_pulse", "seti": "dj_pulse",
        "dr. nightshift": "dr_nightshift", "dr nightshift": "dr_nightshift", "nightshift": "dr_nightshift",
        "leo": "leo_viz", "leo viz": "leo_viz", "artist": "leo_viz",
        "max": "max_thrust", "max thrust": "max_thrust", "thrust": "max_thrust",
        "quanta": "quanta", "nerd": "quanta",
    }
    parsed_lines: list[tuple[str, str, str]] = []
    last_guest = ""
    for idx, line in enumerate(lines):
        speaker = "doc" if idx % 2 == 0 else "friend"
        guest_id = last_guest
        text = line
        m = re.match(
            r"^(astro|host|doc|doctor|dr\.?\s*nova|nova|commander|cmdr\.?\s*marcus|cmdr|marcus|astronaut|prof\.?\s*orion|orion|prof|professor|eng\.?\s*lyra|lyra|engineer|a\.r\.i\.a\.|aria|ai|hologram|friend|sam|guest|dj\s*pulse|pulse|seti|dr\.?\s*nightshift|nightshift|leo\s*viz|leo|artist|max\s*thrust|max|thrust|quanta)\s*:\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if m:
            tag = re.sub(r"\s+", " ", m.group(1).strip().lower())
            if tag in ("astro", "host", "doc", "doctor"):
                speaker = "doc"
            else:
                speaker = "friend"
                if tag in guest_tag_map and guest_tag_map[tag]:
                    guest_id = guest_tag_map[tag]
                    last_guest = guest_id
            text = m.group(2).strip()
        parsed_lines.append((speaker, guest_id, strip_stage_directions(text)))

    force_all = _wants_all_clips_sketch(safe_inst, len(parsed_lines))
    prefer_sketch = _wants_whiteboard_sketch(safe_inst)

    # Pick a balanced subset of explanation lines for whiteboard_sketch
    sketch_indices: set[int] = set()
    if force_all:
        sketch_indices = set(range(len(parsed_lines)))
    elif prefer_sketch and len(parsed_lines) > 1:
        target_sketches = min(5, max(1, round(len(parsed_lines) * 0.20)))
        scored_doc: list[tuple[int, int]] = []
        for idx, (spk, _gid, txt) in enumerate(parsed_lines):
            if spk != "doc":
                continue
            low = txt.lower()
            cue_hits = sum(1 for cue in _DIAGRAM_CUES if cue in low)
            score = cue_hits * 40 + min(len(txt), 280)
            scored_doc.append((score, idx))
        scored_doc.sort(reverse=True)
        for _score, idx in scored_doc:
            if len(sketch_indices) >= target_sketches:
                break
            # Prefer spacing diagrams apart so we don't stack them back-to-back
            if any(abs(idx - chosen) <= 1 for chosen in sketch_indices) and len(scored_doc) > target_sketches + 2:
                continue
            sketch_indices.add(idx)

    clips: list[dict] = []
    ref_count = 0
    for idx, (speaker, guest_id, text) in enumerate(parsed_lines):
        low = text.lower()
        if idx in sketch_indices:
            mode = "whiteboard_sketch"
            bg = "astro_whiteboard"
            wb_text = _extract_highlight_board_text(text)
            camera = "none"
            move_action = "none"
        elif speaker == "doc" and ref_count < 4 and (
            idx == 0 or any(cue in low for cue in _HIGHLIGHT_FACT_CUES)
        ) and idx not in sketch_indices:
            mode = "whiteboard_ref"
            bg = "physics_chalkboard" if ref_count % 2 == 1 else "astro_whiteboard"
            wb_text = _extract_highlight_board_text(text)
            camera = "none"
            move_action = "none"
            ref_count += 1
        elif speaker == "friend" and (idx % 3 == 1 or "?" in text or "!" in text) and len(text) < 170:
            mode = "solo_focus"
            bg = "deep_space_stage"
            wb_text = ""
            camera = "focus_speaker"
            move_action = "none"
        else:
            mode = "two_shot"
            bg = "observatory_lounge"
            wb_text = ""
            camera = "auto_speaker_focus"
            move_action = "none"

        # Keep prop_icon empty by default for a clean documentary look (user can enable per clip if desired)
        prop_icon = ""

        # Lively emotion choreography & reactive listener pairing (never flat neutral!)
        if any(k in low for k in ("mind blown", "amazing", "incredible", "beautiful", "universe", "galax", "imagine", "wonder")):
            spk_em, lst_em = "amazed", "excited"
        elif any(k in low for k in ("crazy", "insane", "billion", "trillion", "never", "impossible", "spaghett", "freight train", "exploded")):
            spk_em, lst_em = "shocked", "shocked"
            if mode in ("two_shot", "solo_focus"):
                camera = "dramatic_punch_in"
        elif any(k in low for k in ("haha", "cheat code", "good luck", "lunch", "funny", "joke", "wait")):
            spk_em, lst_em = "playful", "laughing"
            if mode == "solo_focus":
                camera = "dramatic_punch_in"
        elif "?" in text:
            spk_em, lst_em = "confused", "playful"
        elif idx == 0:
            spk_em, lst_em = "excited", "playful"
        else:
            cycle = [("excited", "amazed"), ("playful", "skeptical"), ("amazed", "excited")]
            spk_em, lst_em = cycle[idx % len(cycle)]

        doc_em = spk_em if speaker == "doc" else lst_em
        fr_em = spk_em if speaker == "friend" else lst_em

        sfx = ""
        if guest_id == "aria_ai" and speaker == "friend":
            sfx = "sci_fi_blip"
        elif mode == "whiteboard_ref" and bg == "physics_chalkboard":
            sfx = "chalk"
        elif mode in ("whiteboard_ref", "whiteboard_sketch"):
            sfx = "pop"
        elif camera == "dramatic_punch_in" and spk_em == "shocked":
            sfx = "gasp_whoosh"
        elif spk_em == "amazed":
            sfx = "wow_shimmer"
        elif spk_em == "playful" and lst_em == "laughing":
            sfx = "comic_pop"
        elif any(k in low for k in ("black hole", "event horizon", "supernova", "singularity")):
            sfx = "cosmic_boom"
        elif idx == 0:
            sfx = "whoosh"

        # Assign clean university documentary chapters & optional citations
        n_total = max(1, len(parsed_lines))
        if idx < max(1, n_total // 3):
            chapter = "01. Phenomenon"
        elif idx < max(2, (2 * n_total) // 3):
            chapter = "02. Physics & Math"
        else:
            chapter = "03. Observations"

        citation = ""
        if academic_level == "university":
            if any(k in low for k in ("einstein", "relativity", "time dilation", "spacetime")):
                citation = "Ref: A. Einstein (1905 / 1915), Relativity"
            elif any(k in low for k in ("black hole", "event horizon", "schwarzschild", "photon sphere")):
                citation = "Ref: Schwarzschild (1916) • EHT Collaboration (2019)"
            elif any(k in low for k in ("gps", "atomic clock", "satellite")):
                citation = "Ref: Ashby (2003), Relativity in the GPS"
            elif any(k in low for k in ("neutron star", "pulsar", "supernova")):
                citation = "Ref: Hewish et al. (1968), Nature"

        board_sim = ""
        if mode == "whiteboard_ref":
            if any(k in low for k in ("black hole", "event horizon", "schwarzschild", "accretion", "photon sphere")):
                board_sim = "black_hole_sim"
            elif any(k in low for k in ("spacetime", "relativity", "gravity", "curvature", "einstein", "time dilation")):
                board_sim = "spacetime_well"
            elif any(k in low for k in ("orbit", "kepler", "planet", "perihelion", "satellite")):
                board_sim = "kepler_orbit"
            elif any(k in low for k in ("redshift", "blueshift", "doppler", "wavelength", "spectrum", "light")):
                board_sim = "doppler_wave"
            elif any(k in low for k in ("neutron star", "scale", "compare", "sun", "earth", "mass")):
                board_sim = "cosmic_scale"

        clips.append(
            {
                "mode": mode,
                "background": bg,
                "speaker": speaker,
                "guest": "" if lock_episode_guest else guest_id,
                "chapter": chapter if academic_level == "university" else "",
                "citation": citation,
                "chart_data": "",
                "board_sim": board_sim,
                "show_nameplate": False,
                "text": text,
                "doc_emotion": doc_em,
                "friend_emotion": fr_em,
                "doc_arm": "explain_open" if speaker == "doc" else "rest",
                "friend_arm": "shrug" if speaker == "friend" else "hip",
                "whiteboard_text": wb_text,
                "whiteboard_image": "",
                "sketch_video": "",
                "sketch_prompt": _default_sketch_prompt(text, wb_text) if mode == "whiteboard_sketch" else "",
                "board_reveal_delay": 1.0 if camera == "zoom_to_board" else 0.0,
                "sfx": sfx,
                "prop_icon": prop_icon,
                "camera": camera,
                "move_action": move_action,
                "sketch_style": "diagram",
                "show_hand": True,
                "reveal_color": True,
                "overlay_format": "green_screen",
            }
        )
    return _normalize_clips(clips, force_all_sketch=force_all, lock_episode_guest=lock_episode_guest)


def _log_mode_summary_and_sketch_prompts(clips: list[dict], log) -> None:
    counts: dict[str, int] = {}
    for c in clips:
        m = c.get("mode", "two_shot")
        counts[m] = counts.get(m, 0) + 1
    summary = ", ".join(f"{k}={v}" for k, v in counts.items())
    log(f"[Director] Mode breakdown: {summary}")

    sketch_clips = [(i + 1, c) for i, c in enumerate(clips) if c.get("mode") == "whiteboard_sketch"]
    if sketch_clips:
        log(f"[Director] === {len(sketch_clips)} Diagram Prompt(s) for Manual Board Media ===")
        for num, c in sketch_clips:
            prompt_txt = c.get("sketch_prompt") or _default_sketch_prompt(c.get("text", ""), c.get("whiteboard_text", ""))
            log(f"[Sketch Prompt #{num:02d}] {prompt_txt}")


def generate_clips(
    raw_script: str | None,
    instructions: str | None = "",
    backend: str = "gemini",
    base_dir: Path | None = None,
    model_choice: str | None = "Auto (Latest Flash)",
    academic_level: str = "university",
    lock_episode_guest: bool = True,
    log_cb=None,
) -> tuple[list[dict], str]:
    """
    Generate structured clips from raw script + director instructions.
    Dynamically discovers available Gemini models and auto-retries or falls back cleanly.
    """
    log = log_cb or print
    base = base_dir or Path(__file__).resolve().parent
    load_dotenv(base / ".env", override=True)

    safe_script = _coerce_str(raw_script, "").strip()
    safe_instructions = _coerce_str(instructions, "").strip()
    safe_model_choice = _coerce_str(model_choice, "Auto (Latest Flash)").strip() or "Auto (Latest Flash)"
    safe_backend = _coerce_str(backend, "gemini").strip().lower() or "gemini"

    acad_note = (
        "ACADEMIC DEPTH: UNIVERSITY ASTROPHYSICS DOCUMENTARY. Include real LaTeX equations in $$...$$ on physics_chalkboard, "
        "tag every clip with a concise 'chapter' (e.g. '01. Phenomenon', '02. Formulation', '03. Evidence'), "
        "add credible 'citation' footnotes where relevant, and include quantitative 'chart_data' on at least 1 comparison board."
        if academic_level == "university"
        else "ACADEMIC DEPTH: GENERAL EDUTAINMENT. Keep concepts intuitive, playful, and accessible."
    )
    guest_note = (
        "GUEST RULE: STRICT SINGLE GUEST PER VIDEO. Leave 'guest' as '' on EVERY clip so the entire video uses the episode's single chosen guest."
        if lock_episode_guest
        else "GUEST RULE: Multi-guest documentary allowed if the script names specific guests."
    )
    retention_note = ""
    try:
        from engine.analytics import build_director_retention_prompt
        retention_note = build_director_retention_prompt(base / "channel_profile.json")
    except Exception:
        retention_note = ""
    retention_block = f"{retention_note}\n\n" if retention_note else ""
    prompt = (
        f"RAW SCRIPT:\n{safe_script}\n\n"
        f"{acad_note}\n{guest_note}\n\n"
        f"{retention_block}"
        f"DIRECTOR INSTRUCTIONS:\n{safe_instructions or 'Create a lively, rigorous astrophysics documentary with varied modes.'}"
    )

    line_count = len([ln for ln in safe_script.splitlines() if ln.strip()])
    force_all = _wants_all_clips_sketch(safe_instructions, line_count)

    if safe_backend == "offline":
        clips = _offline_parse(safe_script, safe_instructions, lock_episode_guest=lock_episode_guest, academic_level=academic_level)
        _log_mode_summary_and_sketch_prompts(clips, log)
        return clips, f"Offline Parser: created {len(clips)} clips."

    if safe_backend == "ollama":
        try:
            clips = _call_ollama(prompt)
            clips = _normalize_clips(clips, force_all_sketch=force_all, lock_episode_guest=lock_episode_guest)
            _log_mode_summary_and_sketch_prompts(clips, log)
            return clips, f"AI Director (Ollama): generated {len(clips)} clips."
        except Exception as exc:
            raise RuntimeError(f"Ollama failed: {exc}") from exc

    pool = get_key_pool(base)
    if not pool.has_keys():
        log("[Director] Warning: No Gemini API keys configured; falling back to local rule-based splitter.")
        clips = _offline_parse(safe_script, safe_instructions, lock_episode_guest=lock_episode_guest, academic_level=academic_level)
        _log_mode_summary_and_sketch_prompts(clips, log)
        return clips, f"Rule-Based Fallback (No API Key): created {len(clips)} clips."

    available = get_available_gemini_models(base)
    env_model = _coerce_str(os.environ.get("GEMINI_MODEL"), "").strip()

    if safe_model_choice != "Auto (Latest Flash)":
        primary_model = safe_model_choice
    elif env_model:
        primary_model = env_model
    elif available:
        primary_model = available[0]
    else:
        log("[Director] Warning: Could not discover Gemini models; falling back to local rule-based splitter.")
        clips = _offline_parse(safe_script, safe_instructions, lock_episode_guest=lock_episode_guest, academic_level=academic_level)
        _log_mode_summary_and_sketch_prompts(clips, log)
        return clips, f"Rule-Based Fallback (Model Discovery Failed): created {len(clips)} clips."

    candidates = [primary_model] + [m for m in available if m != primary_model][:3]
    last_err: Exception | None = None
    for idx, model_name in enumerate(candidates):
        try:
            clips = pool.execute_with_failover(lambda k, m=model_name: _call_gemini(prompt, k, model=m))
            clips = _normalize_clips(clips, force_all_sketch=force_all, lock_episode_guest=lock_episode_guest)
            log(f"[Director] Used Gemini model: {model_name}")
            _log_mode_summary_and_sketch_prompts(clips, log)
            return clips, f"AI Director ({model_name}): generated {len(clips)} clips."
        except (_EmptyResponseError, _InvalidResponseError) as empty_err:
            last_err = empty_err
            log(f"[Director] Warning: {empty_err}")
            if idx < len(candidates) - 1:
                log("[Director] Retrying with next model...")
                continue
        except Exception as err:
            last_err = err
            err_lower = str(err).lower()
            is_retryable = isinstance(err, (TimeoutError, requests.exceptions.Timeout)) or any(
                k in err_lower
                for k in (
                    "404", "not found", "deprecated", "no longer available",
                    "503", "high demand", "429", "quota", "resource_exhausted",
                    "timed out", "timeout",
                )
            )
            if is_retryable and idx < len(candidates) - 1:
                log(f"[Director] Warning: Model '{model_name}' failed ({str(err)[:140]}); trying next model...")
                continue
            log(f"[Director] Warning: Gemini failed ({str(err)[:160]}); falling back to local rule-based splitter.")
            break

    log("[Director] All Gemini attempts failed; falling back to OFFLINE rule-based script splitter.")
    clips = _offline_parse(safe_script, safe_instructions, lock_episode_guest=lock_episode_guest, academic_level=academic_level)
    _log_mode_summary_and_sketch_prompts(clips, log)
    reason = str(last_err) if last_err else "Gemini unavailable"
    return clips, f"Rule-Based Fallback ({reason}): created {len(clips)} clips."