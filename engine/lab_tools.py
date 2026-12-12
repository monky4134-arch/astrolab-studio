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
import re
import socket
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from engine.proc_utils import silent_popen_kwargs
from engine.svg_puppet import HOST_PROFILE, build_stage_html, get_guest_info, normalize_guest_id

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
) -> Path:
    """Render a single crisp 16:9 PNG preview of the selected clip for the in-app Observatory Monitor."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    stage_html = build_stage_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(stage_html)
        stage_path = Path(tf.name)

    mode = clip_cfg.get("mode") or "two_shot"
    speaker = clip_cfg.get("speaker") or "doc"
    ep_guest = normalize_guest_id(default_guest, fallback="dr_nova")
    guest_id = ep_guest if lock_episode_guest else normalize_guest_id(clip_cfg.get("guest"), fallback=ep_guest)
    bg = clip_cfg.get("background") or ("astro_whiteboard" if mode in ("whiteboard_ref", "whiteboard_sketch") else "observatory_lounge")

    clean_text = _strip_stage_directions(clip_cfg.get("text") or "Welcome to AstroLab!")
    words = clean_text.split()[:4]
    wb_text = (clip_cfg.get("whiteboard_text") or "").strip()
    media_str = (clip_cfg.get("whiteboard_image") or "").strip()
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
            chart_items = [{"label": l, "display": d, "pct": max(6.0, min(100.0, (v / max_v) * 100.0))} for l, d, v in vals[:5]]

    payload = {
        "t": 1.6,
        "duration": 3.0,
        "mode": mode,
        "background": bg,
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
            "lArm": [1358, 446, 1300, 575, 1218, 526],
            "rArm": [1505, 446, 1552, 542, 1572, 648],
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
                args=["--disable-dev-shm-usage", "--no-sandbox", "--renderer-process-limit=1"],
            )
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(stage_path.resolve().as_uri())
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

    # 2. Render crisp 1280x720 YouTube Thumbnail from Title Card stage
    stage_html = build_stage_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(stage_html)
        stage_path = Path(tf.name)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--disable-dev-shm-usage", "--no-sandbox"])
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto(stage_path.resolve().as_uri())
            page.wait_for_timeout(120)
            page.evaluate(
                "window.applyFrame",
                {
                    "t": 1.3,
                    "duration": 2.6,
                    "mode": "title_card",
                    "title_badge": "ASTROLAB DOCUMENTARIES",
                    "title_text": (episode_title or "EXPLORING THE COSMOS").upper(),
                    "title_subtitle": f"with Astro & {guest_info['name']}",
                },
            )
            page.screenshot(path=str(thumb_path), type="png", timeout=30000)
            browser.close()
    finally:
        stage_path.unlink(missing_ok=True)

    return {"srt": srt_path, "chapters": chap_path, "thumbnail": thumb_path}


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
