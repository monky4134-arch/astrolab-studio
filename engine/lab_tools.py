"""
AstroLab Observatory Lab Tools (engine/lab_tools.py):
- 12 University Astrophysics LaTeX Formula Presets (with matching live board simulations)
- Instant Single-Frame Live Preview renderer (for the in-app Observatory Monitor)
- Automatic YouTube Creator Pack generator:
    * subtitles.srt (timed SRT captions)
    * youtube_chapters.txt (ready-to-paste timestamps + description)
    * thumbnail.png (1280x720 high-impact YouTube thumbnail)
- 9:16 Vertical YouTube Shorts / Reels converter
- Lightweight Live Telemetry (Free RAM + VoiceStudio health ping)
"""
from __future__ import annotations

import ctypes
import json
import re
import socket
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
import requests
from PIL import Image
from playwright.sync_api import sync_playwright

from engine.gemini_keys import get_key_pool
from engine.proc_utils import silent_popen_kwargs
from engine.svg_puppet import (
    HOST_PROFILE,
    background_image_uri,
    build_stage_html,
    get_guest_info,
    normalize_background,
    normalize_guest_id,
    normalize_theme,
)

# Curated University Astrophysics Formula Bank: (Label, whiteboard_text, suggested_board_sim)
ASTRO_FORMULAS: list[tuple[str, str, str]] = [
    ("Schwarzschild Radius (Event Horizon)", "[[SCHWARZSCHILD RADIUS]]\n$$r_s = \\frac{2GM}{c^2}$$", "black_hole_sim"),
    ("Einstein Field Equations (GR)", "[[GENERAL RELATIVITY]]\n$$G_{\\mu\\nu} + \\Lambda g_{\\mu\\nu} = \\frac{8\\pi G}{c^4} T_{\\mu\\nu}$$", "spacetime_well"),
    ("Gravitational Time Dilation", "[[TIME DILATION]]\n$$\\Delta t' = \\Delta t \\sqrt{1 - \\frac{r_s}{r}}$$", "black_hole_sim"),
    ("Hawking Radiation Temperature", "[[HAWKING TEMPERATURE]]\n$$T_H = \\frac{\\hbar c^3}{8\\pi G M k_B}$$", "black_hole_sim"),
    ("Escape Velocity", "[[ESCAPE VELOCITY]]\n$$v_e = \\sqrt{\\frac{2GM}{r}}$$", "spacetime_well"),
    ("Kepler's Third Law (Orbits)", "[[KEPLER'S THIRD LAW]]\n$$T^2 = \\frac{4\\pi^2}{GM} a^3$$", "kepler_orbit"),
    ("Hubble-Lemaître Law (Expansion)", "[[COSMIC EXPANSION]]\n$$v = H_0 \\cdot d$$", "cosmic_scale"),
    ("Relativistic Doppler Redshift", "[[DOPPLER REDSHIFT]]\n$$1 + z = \\frac{\\lambda_{obs}}{\\lambda_{emit}}$$", "doppler_wave"),
    ("Mass-Energy Equivalence", "[[MASS-ENERGY]]\n$$E = mc^2$$", "cosmic_scale"),
    ("Planck-Einstein Photon Energy", "[[PHOTON ENERGY]]\n$$E = h\\nu = \\frac{hc}{\\lambda}$$", "doppler_wave"),
    ("Stefan-Boltzmann Luminosity", "[[STELLAR LUMINOSITY]]\n$$L = 4\\pi R^2 \\sigma T^4$$", "cosmic_scale"),
    ("Chandrasekhar Limit (White Dwarf)", "[[CHANDRASEKHAR LIMIT]]\n$$M_{Ch} \\approx 1.44 \\, M_\\odot$$", "spacetime_well"),
]

ASTRO_FORMULA_LABELS = [item[0] for item in ASTRO_FORMULAS]
ASTRO_FORMULA_MAP = {item[0]: (item[1], item[2]) for item in ASTRO_FORMULAS}


def _strip_stage_directions(text: str) -> str:
    cleaned = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", text or "")
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def estimate_video_duration_sec(clips: list[dict], include_title: bool = True, include_summary: bool = True) -> float:
    """Estimate total video duration from dialogue word count (~2.45 words/sec + pauses)."""
    total = 2.6 if include_title else 0.0
    for c in clips or []:
        if c.get("mode") == "chapter_card":
            total += 1.8
        else:
            words = len(_strip_stage_directions(c.get("text") or "").split())
            total += max(2.2, words / 2.45 + 0.5)
    if include_summary and clips:
        total += 3.8
    return total


def format_mmss(seconds: float) -> str:
    secs = max(0, int(round(seconds)))
    m, s = divmod(secs, 60)
    return f"{m:02d}:{s:02d}"


def _format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms_total, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def get_system_telemetry() -> dict:
    """Return free RAM in GB and live VoiceStudio local port 3900 reachability."""
    free_gb = 0.0
    total_gb = 0.0
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        free_gb = mem.ullAvailPhys / (1024 ** 3)
        total_gb = mem.ullTotalPhys / (1024 ** 3)
    except Exception:
        pass

    vs_online = False
    try:
        with socket.create_connection(("127.0.0.1", 3900), timeout=0.35):
            vs_online = True
    except OSError:
        vs_online = False

    return {"free_gb": free_gb, "total_gb": total_gb, "voicestudio_online": vs_online}


def render_single_preview_frame(
    clip_cfg: dict,
    out_png: Path,
    default_guest: str = "dr_nova",
    lock_episode_guest: bool = True,
    show_captions: bool = True,
    show_chapter_bar: bool = True,
    ordered_chapters: list[str] | None = None,
    char_fx: dict | None = None,
    bg_theme: str = "cosmic",
) -> Path:
    """Render a single crisp 16:9 PNG preview of the selected clip for the in-app Observatory Monitor."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    mode = clip_cfg.get("mode") or "two_shot"
    speaker = clip_cfg.get("speaker") or "doc"
    ep_guest = normalize_guest_id(default_guest, fallback="dr_nova")
    guest_id = ep_guest if lock_episode_guest else normalize_guest_id(clip_cfg.get("guest"), fallback=ep_guest)
    bg = normalize_background(clip_cfg.get("background"), mode)
    theme = normalize_theme(bg_theme)
    # Embed this scene's themed photo background (only that one image)
    stage_html = build_stage_html(background=bg, mode=mode, theme=theme)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(stage_html)
        stage_path = Path(tf.name)

    clean_text = _strip_stage_directions(clip_cfg.get("text") or "Welcome to AstroLab!")
    words = clean_text.split()[:4]
    wb_text = (clip_cfg.get("whiteboard_text") or "").strip()
    media_str = (clip_cfg.get("whiteboard_image") or clip_cfg.get("whiteboard_media") or "").strip()
    media_uri = Path(media_str).resolve().as_uri() if (media_str and Path(media_str).exists()) else ""

    # Parse simple chart_data if present
    chart_items = []
    raw_chart = (clip_cfg.get("chart_data") or "").strip()
    if raw_chart:
        vals = []
        for part in raw_chart.split("|"):
            if ":" in part:
                lbl, rhs = part.split(":", 1)
                m = re.search(r"[-+]?\d*\.?\d+", rhs.replace(",", ""))
                if m:
                    vals.append((lbl.strip(), rhs.strip(), float(m.group(0))))
        if vals:
            max_v = max(v[2] for v in vals) or 1.0
            chart_items = [{"label": l, "display": d, "value": v, "pct": max(6.0, min(100.0, (v / max_v) * 100.0))} for l, d, v in vals[:5]]

    payload = {
        "t": 1.6,
        "duration": 3.0,
        "mode": mode,
        "background": bg,
        "bg_theme": theme,
        "overlay_format": clip_cfg.get("overlay_format") or "green_screen",
        "speaker": speaker,
        "guest_id": guest_id,
        "show_nameplate": False,
        "prop_icon": (clip_cfg.get("prop_icon") or "").strip(),
        "show_captions": bool(show_captions),
        "caption_words": words,
        "caption_active_idx": min(1, max(0, len(words) - 1)),
        "show_chapter_bar": bool(show_chapter_bar and ordered_chapters),
        "chapters": ordered_chapters or [],
        "active_chapter": (clip_cfg.get("chapter") or "").strip(),
        "citation": (clip_cfg.get("citation") or "").strip(),
        "chart_items": chart_items,
        "board_sim": (clip_cfg.get("board_sim") or "").strip(),
        "trusted_sim_code": (clip_cfg.get("trusted_sim_code") or "").strip(),
        "custom_sim_code": (clip_cfg.get("custom_sim_code") or "").strip(),
        "whiteboard_text": wb_text,
        "whiteboard_media_uri": media_uri,
        "board_revealed": True,
        "reveal_progress": 1.0,
        "line_boil": False,
        "boil_seed": 1,
        "cam_zoom": 1.0,
        "cam_ox": 960.0,
        "cam_oy": 540.0,
        "cam_shake_x": 0.0,
        "cam_shake_y": 0.0,
        "doc_dx": 0.0,
        "friend_dx": 0.0,
        "char_fx": char_fx if isinstance(char_fx, dict) else {},
        "quiz_card": (clip_cfg.get("quiz_card") or "").strip(),
        "title_badge": "CHAPTER",
        "title_text": (clip_cfg.get("chapter") or clean_text).upper()[:40],
        "title_subtitle": wb_text.replace("\n", " • ")[:60],
        "doc": {
            "headAngle": 2.0 if speaker == "doc" else -1.5,
            "breathScale": 1.0,
            "emotion": clip_cfg.get("doc_emotion") or "neutral",
            "mouth": "open" if speaker == "doc" else "closed",
            "blinking": False,
            "lArm": [415, 446, 362, 535, 346, 648],
            "rArm": [562, 446, 618, 575, 702, 526],
            "lStyle": "relaxed",
            "rStyle": "open",
            "frontArm": False,
            "legSwing": 0.0,
            "walkBob": 0.0,
            "bodyY": 0.0,
            "scaleX": 1.0,
            "scaleY": 1.0,
            "bodyLean": 1.5 if speaker == "doc" else 0.0,
            "gazeX": 3.5,
            "gazeY": 0.0,
        },
        "friend": {
            "headAngle": -2.0 if speaker == "friend" else 1.5,
            "breathScale": 1.0,
            "emotion": clip_cfg.get("friend_emotion") or "neutral",
            "mouth": "open" if speaker == "friend" else "closed",
            "blinking": False,
            "lArm": [418, 450, 352, 545, 294, 522],
            "rArm": [576, 452, 636, 542, 616, 632],
            "lStyle": "open",
            "rStyle": "relaxed",
            "frontArm": False,
            "legSwing": 0.0,
            "walkBob": 0.0,
            "bodyY": 0.0,
            "scaleX": 1.0,
            "scaleY": 1.0,
            "bodyLean": -1.5 if speaker == "friend" else 0.0,
            "gazeX": -3.5,
            "gazeY": 0.0,
        },
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox", "--renderer-process-limit=1"],
            )
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(stage_path.resolve().as_uri())
            # Wait for the embedded photo background to decode before shooting,
            # otherwise the first preview can capture the SVG fallback.
            try:
                page.evaluate(
                    "() => { const i = document.getElementById('photo_bg');"
                    " return (i && i.getAttribute('src')) ? i.decode().catch(() => {}) : null; }"
                )
            except Exception:
                pass
            page.wait_for_timeout(120)
            page.evaluate("window.applyFrame", payload)
            page.screenshot(path=str(out_png), type="png", timeout=30000)
            browser.close()
    finally:
        stage_path.unlink(missing_ok=True)
    return out_png


def export_youtube_pack(
    out_root: Path,
    episode_title: str,
    clips: list[dict],
    clip_durations: list[tuple[int, float]],
    title_card_dur: float = 0.0,
    default_guest: str = "dr_nova",
    bg_theme: str = "cosmic",
) -> dict[str, Path]:
    """
    Generate ready-to-upload YouTube Creator Pack in output/<project>/:
      - subtitles.srt
      - youtube_chapters.txt
      - thumbnail.png (1280x720)
    """
    out_root.mkdir(parents=True, exist_ok=True)
    srt_path = out_root / "subtitles.srt"
    chap_path = out_root / "youtube_chapters.txt"
    thumb_path = out_root / "thumbnail.png"

    # 1. Build timed SRT + YouTube Chapters
    srt_lines: list[str] = []
    chapters_out: list[str] = ["00:00 Intro"]
    seen_chapters = {"intro"}
    srt_idx = 1
    cur_t = float(title_card_dur)

    for idx, dur in clip_durations:
        if idx < 0 or idx >= len(clips):
            cur_t += dur
            continue
        c = clips[idx]
        ch = (c.get("chapter") or "").strip()
        if ch and ch.lower() not in seen_chapters:
            seen_chapters.add(ch.lower())
            chapters_out.append(f"{format_mmss(cur_t)} {ch}")

        spoken = _strip_stage_directions(c.get("text") or "")
        if spoken and c.get("mode") != "chapter_card":
            words = spoken.split()
            chunk_size = 7
            chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
            seg_d = max(0.4, (dur - 0.25) / max(1, len(chunks)))
            st = cur_t + 0.10
            for ch_txt in chunks:
                en = min(cur_t + dur - 0.05, st + seg_d)
                srt_lines.append(f"{srt_idx}\n{_format_srt_time(st)} --> {_format_srt_time(en)}\n{ch_txt}\n")
                srt_idx += 1
                st = en
        cur_t += dur

    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    guest_info = get_guest_info(default_guest)
    desc_text = (
        f"{episode_title} | AstroLab Documentaries\n"
        f"Host: {HOST_PROFILE['name']}  |  Guest: {guest_info['name']} ({guest_info['role']})\n\n"
        f"CHAPTERS:\n" + "\n".join(chapters_out) + "\n\n"
        f"#Astrophysics #SpaceDocumentary #Physics #Astronomy #AstroLab\n"
    )
    chap_path.write_text(desc_text, encoding="utf-8")

    # 2. Render crisp 1280x720 High-CTR YouTube Thumbnail
    short_hook = " ".join((episode_title or "EXPLORING THE COSMOS").split()[:3]).upper()
    if not short_hook.endswith(("?", "!")):
        short_hook += "?"
    render_ctr_thumbnail(
        out_png=thumb_path,
        hook_text=short_hook,
        subtitle=f"{episode_title} • with Astro & {guest_info['name']}"[:56],
        badge="ASTROLAB",
        character="doc",
        guest_id=default_guest,
        emotion="shocked",
        bg_theme=bg_theme,
    )

    # 3. Auto-save YouTube SEO Pack (3 High-CTR titles, description, tags, pinned comment)
    seo_path = out_root / "youtube_seo.txt"
    seo = generate_youtube_seo_pack(episode_title, clips, default_guest=default_guest, chapters_lines=chapters_out)
    seo_txt = (
        "=== 3 HIGH-CTR YOUTUBE TITLES ===\n"
        + "\n".join(f"{i+1}. {t}" for i, t in enumerate(seo["titles"]))
        + "\n\n=== YOUTUBE DESCRIPTION ===\n"
        + seo["description"]
        + "\n\n=== YOUTUBE TAGS (COPY & PASTE) ===\n"
        + seo["tags"]
        + "\n\n=== PINNED COMMENT (ENGAGEMENT BOOST) ===\n"
        + seo["pinned_comment"]
        + "\n\n=== END SCREEN NEXT-VIDEO HOOK ===\n"
        + seo["next_video_hook"]
        + "\n"
    )
    seo_path.write_text(seo_txt, encoding="utf-8")

    # 4. Auto-export Pro CMX 3600 Timeline EDL (Premiere Pro / DaVinci Resolve / Final Cut)
    edl_path = out_root / "timeline.edl"

    def _tc(sec: float, fps: int = 30) -> str:
        total_f = max(0, int(round(sec * fps)))
        h = total_f // (3600 * fps)
        rem = total_f % (3600 * fps)
        m = rem // (60 * fps)
        rem %= (60 * fps)
        s = rem // fps
        f = rem % fps
        return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"

    edl_lines = [f"TITLE: {(episode_title or 'ASTROLAB').upper()}", "FCM: NON-DROP FRAME", ""]
    rec_t = float(title_card_dur)
    ev = 1
    for idx, dur in clip_durations:
        if idx < 0 or idx >= len(clips):
            rec_t += dur
            continue
        mode = clips[idx].get("mode") or "two_shot"
        clip_name = f"clip_{idx + 1:02d}_{mode}.mp4"
        edl_lines.append(f"{ev:03d}  AX       AA/V  C        {_tc(0.0)} {_tc(dur)} {_tc(rec_t)} {_tc(rec_t + dur)}")
        edl_lines.append(f"* FROM CLIP NAME: {clip_name}")
        edl_lines.append("")
        rec_t += dur
        ev += 1
    edl_path.write_text("\n".join(edl_lines), encoding="utf-8")

    return {"srt": srt_path, "chapters": chap_path, "thumbnail": thumb_path, "seo": seo_path, "edl": edl_path}


def render_ctr_thumbnail(
    out_png: Path,
    hook_text: str = "TIME STOPS?",
    subtitle: str = "The Physics Nobody Explains",
    badge: str = "ASTROLAB",
    character: str = "doc",
    guest_id: str = "dr_nova",
    emotion: str = "shocked",
    bg_image_path: str = "",
    char_fx: dict | None = None,
    bg_theme: str = "cosmic",
) -> Path:
    """Render a crisp 1280x720 High-CTR YouTube Thumbnail with dramatic text + expressive character."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    stage_html = build_stage_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(stage_html)
        stage_path = Path(tf.name)

    bg_uri = ""
    if bg_image_path and Path(bg_image_path).exists():
        bg_uri = Path(bg_image_path).resolve().as_uri()
    if not bg_uri:
        # Default thumbnail backdrop: the themed deep-space stage photo
        bg_uri = background_image_uri("deep_space_stage", normalize_theme(bg_theme))

    speaker = "doc" if character == "doc" else "friend"
    active_guest = normalize_guest_id(guest_id if character == "doc" else character, fallback="dr_nova")
    emo = (emotion or "shocked").strip().lower()

    payload = {
        "t": 1.2,
        "duration": 3.0,
        "mode": "ctr_thumbnail",
        "background": "deep_space_stage",
        "bg_theme": normalize_theme(bg_theme),
        "speaker": speaker,
        "guest_id": active_guest,
        "thumb_hook": (hook_text or "TIME STOPS?").strip(),
        "thumb_sub": (subtitle or "").strip(),
        "thumb_badge": (badge or "ASTROLAB").strip(),
        "thumb_bg_uri": bg_uri,
        "show_captions": False,
        "show_nameplate": False,
        "show_chapter_bar": False,
        "line_boil": False,
        "cam_zoom": 1.0,
        "cam_ox": 960.0,
        "cam_oy": 540.0,
        "cam_shake_x": 0.0,
        "cam_shake_y": 0.0,
        "doc_dx": 0.0,
        "friend_dx": 0.0,
        "char_fx": char_fx if isinstance(char_fx, dict) else {"rim_lighting": True, "held_props": False, "podcast_mics": False},
        "doc": {
            "headAngle": -6.0, "breathScale": 1.0, "emotion": emo, "mouth": "open", "blinking": False,
            "lArm": [415, 446, 330, 390, 345, 315], "rArm": [562, 446, 650, 390, 640, 315],
            "lStyle": "open", "rStyle": "open", "frontArm": False, "legSwing": 0.0, "walkBob": 0.0,
            "bodyY": 0.0, "scaleX": 1.0, "scaleY": 1.0, "bodyLean": -2.0, "gazeX": -4.0, "gazeY": 0.0,
        },
        "friend": {
            "headAngle": -5.0, "breathScale": 1.0, "emotion": emo, "mouth": "open", "blinking": False,
            "lArm": [418, 450, 328, 405, 322, 325], "rArm": [576, 452, 665, 405, 670, 325],
            "lStyle": "open", "rStyle": "open", "frontArm": False, "legSwing": 0.0, "walkBob": 0.0,
            "bodyY": 0.0, "scaleX": 1.0, "scaleY": 1.0, "bodyLean": -2.0, "gazeX": -4.0, "gazeY": 0.0,
        },
    }

    tmp_hd = out_png.with_suffix(".hd.png")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox", "--renderer-process-limit=1"],
            )
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(stage_path.resolve().as_uri())
            # Wait for the embedded photo background to decode before shooting,
            # otherwise the first preview can capture the SVG fallback.
            try:
                page.evaluate(
                    "() => { const i = document.getElementById('photo_bg');"
                    " return (i && i.getAttribute('src')) ? i.decode().catch(() => {}) : null; }"
                )
            except Exception:
                pass
            page.wait_for_timeout(120)
            page.evaluate("window.applyFrame", payload)
            page.screenshot(path=str(tmp_hd), type="png", timeout=30000)
            browser.close()
        im = Image.open(tmp_hd).resize((1280, 720), Image.Resampling.LANCZOS)
        im.save(out_png, "PNG")
    finally:
        stage_path.unlink(missing_ok=True)
        tmp_hd.unlink(missing_ok=True)
    return out_png


def generate_youtube_seo_pack(
    episode_title: str,
    clips: list[dict] | None = None,
    default_guest: str = "dr_nova",
    raw_script: str = "",
    chapters_lines: list[str] | None = None,
) -> dict:
    """Generate 3 High-CTR YouTube titles, description, tags, pinned comment, and next-video hook."""
    title = (episode_title or "Exploring the Cosmos").strip()
    guest_info = get_guest_info(default_guest)
    clips = clips or []
    chap_block = "\n".join(chapters_lines) if chapters_lines else "00:00 Intro\n00:45 The Core Physics\n02:30 Mind-Blowing Reality"

    # Build a crisp script snippet for Gemini context
    snippet = raw_script.strip()[:1600] if raw_script else "\n".join(
        _strip_stage_directions(c.get("text") or "") for c in clips[:12]
    )[:1600]

    # Try Gemini API for tailored viral YouTube SEO first
    try:
        pool = get_key_pool()
        if pool and pool.has_keys():
            prompt = (
                "You are a top YouTube growth strategist for an astrophysics & astronomy edutainment channel (AstroLab).\n"
                f"Episode topic/title: {title}\n"
                f"Guest character: {guest_info['name']} ({guest_info['role']})\n"
                f"Script excerpt:\n{snippet}\n\n"
                "Return ONLY valid JSON with these exact keys:\n"
                '{"titles": ["title 1 (curiosity gap)", "title 2 (paradox/shock)", "title 3 (university doc)"], '
                '"hook_paragraph": "2-sentence intriguing description opening", '
                '"tags": "15 comma-separated SEO tags", '
                '"pinned_comment": "1 engaging question to spark comments", '
                '"next_video_hook": "short 6-10 word teaser for the End Screen"}'
            )
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

            def _call_seo(api_key: str) -> dict:
                resp = requests.post(
                    url,
                    headers={"x-goog-api-key": api_key},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json"},
                    },
                    timeout=22,
                )
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:220]}")
                txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(txt)

            data = pool.execute_with_failover(_call_seo)
            titles = [str(t).strip() for t in (data.get("titles") or []) if str(t).strip()][:3]
            if len(titles) >= 3:
                desc = (
                    f"{data.get('hook_paragraph', '')}\n\n"
                    f"Host: Astro  |  Guest: {guest_info['name']} ({guest_info['role']})\n\n"
                    f"CHAPTERS:\n{chap_block}\n\n"
                    f"#Astrophysics #SpaceDocumentary #Astronomy #Physics #AstroLab"
                )
                return {
                    "titles": titles,
                    "description": desc,
                    "tags": str(data.get("tags") or ""),
                    "pinned_comment": str(data.get("pinned_comment") or ""),
                    "next_video_hook": str(data.get("next_video_hook") or f"WAIT... WHAT HAPPENS NEXT WITH {title.upper()}?"),
                }
    except Exception:
        pass

    # High-craft offline fallback (always succeeds instantly)
    clean_t = title.rstrip("?!.")
    titles = [
        f"Why {clean_t} Breaks Everything We Know About Physics",
        f"What ACTUALLY Happens With {clean_t}? (Physics Explained)",
        f"{clean_t}: The University-Level Astrophysics Documentary",
    ]
    description = (
        f"Think you understand {clean_t}? In this AstroLab documentary, Astro sits down with "
        f"{guest_info['name']} ({guest_info['role']}) to unpack the real equations, paradoxes, "
        f"and mind-bending cosmic physics behind {clean_t}.\n\n"
        f"CHAPTERS:\n{chap_block}\n\n"
        f"Subscribe to AstroLab for weekly astrophysics & space documentaries!\n"
        f"#Astrophysics #SpaceDocumentary #Astronomy #Physics #Science #AstroLab"
    )
    tags = (
        f"{clean_t.lower()}, astrophysics, astronomy, space documentary, physics explained, "
        f"general relativity, quantum physics, nasa, james webb, cosmos, black holes, "
        f"university physics, science animation, astrolab, space facts"
    )
    pinned_comment = (
        f"Quick question for you: Which part of {clean_t} blew your mind the most? "
        f"Drop your answer below — and tell us what cosmic mystery Astro & {guest_info['name']} should tackle next!"
    )
    next_video_hook = f"WAIT... WHAT HAPPENS BEYOND {clean_t.upper()[:28]}?"
    return {
        "titles": titles,
        "description": description,
        "tags": tags,
        "pinned_comment": pinned_comment,
        "next_video_hook": next_video_hook,
    }


def convert_to_shorts_9x16(full_video_mp4: Path, out_shorts_mp4: Path) -> Path:
    """Create a 1080x1920 vertical YouTube Shorts / Reels version with blurred cosmic background + crisp 16:9 center."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    fc = (
        "[0:v]split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=18:2,eq=brightness=-0.12[bg_blur];"
        "[fg]scale=1080:-2[fg_fit];"
        "[bg_blur][fg_fit]overlay=(W-w)/2:(H-h)/2[vout]"
    )
    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(full_video_mp4),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "superfast", "-threads", "2", "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        str(out_shorts_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
    return out_shorts_mp4


def render_thumbnail_variants(
    out_dir: Path,
    hook_text: str,
    subtitle: str = "",
    guest_id: str = "dr_nova",
    bg_image_path: str = "",
    bg_theme: str = "cosmic",
) -> list[Path]:
    """Render three CTR thumbnail variants for A/B testing.

    A: original hook, host shocked.  B: question angle, guest amazed.
    C: number/shock angle (existing digits kept, otherwise a bold claim
    prefix), host excited.  A failing variant never sinks the others;
    only successfully written paths are returned.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hook = (hook_text or "TIME STOPS?").strip()
    question = hook if hook.endswith("?") else hook.rstrip(".!") + "?"
    if any(ch.isdigit() for ch in hook):
        shock = hook
    else:
        shock = "99% GET THIS WRONG: " + hook
    variants = [
        ("thumb_a.png", hook, "doc", guest_id, "shocked"),
        ("thumb_b.png", question, "friend", guest_id, "amazed"),
        ("thumb_c.png", shock, "doc", guest_id, "excited"),
    ]
    written: list[Path] = []
    for filename, text, character, guest, emotion in variants:
        try:
            path = render_ctr_thumbnail(
                out_dir / filename,
                hook_text=text,
                subtitle=subtitle,
                character=character,
                guest_id=guest,
                emotion=emotion,
                bg_image_path=bg_image_path,
                bg_theme=bg_theme,
            )
            if path and Path(path).exists():
                written.append(Path(path))
        except Exception:
            continue
    return written
