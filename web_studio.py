"""
AstroLab Studio — Modern Web Desktop Server (web_studio.py).
Serves a sleek, native-RTL/LTR Glassmorphism Dark-Cosmic Studio UI (web_ui/index.html)
on http://127.0.0.1:8765 and opens it in a frameless native desktop app window
(Edge/Chrome --app mode, zero browser tabs/address bar, ultra-low RAM).
Zero extra Python dependencies required (uses stdlib ThreadingHTTPServer).
"""
from __future__ import annotations

import json
import mimetypes
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

from engine.proc_utils import install_silent_subprocess_patch

install_silent_subprocess_patch()

from director import _normalize_clips, generate_clips, get_available_gemini_models
from engine.gemini_keys import get_key_pool
from engine.lab_tools import (
    ASTRO_FORMULAS,
    estimate_video_duration_sec,
    format_mmss,
    generate_youtube_seo_pack,
    get_system_telemetry,
    render_ctr_thumbnail,
    render_single_preview_frame,
)
from engine.renderer import merge_project_clips, render_project_clips
from engine.sketch_animator import generate_astro_sketch_image
from engine.svg_puppet import (
    BOARD_SIMS,
    GUEST_CAST,
    GUEST_LABELS,
    HOST_PROFILE,
    PROP_ICONS,
    get_guest_info,
    normalize_guest_id,
    normalize_theme,
)
from engine.voice import (
    KOKORO_VOICE_OPTIONS,
    list_voicestudio_voices,
    parse_kokoro_voice_id,
    preview_voice,
)
from tools.gen_sfx import get_builtin_music_path

BASE_DIR = Path(__file__).resolve().parent
WEB_UI_DIR = BASE_DIR / "web_ui"
HOST = "127.0.0.1"
PORT = 8765

_AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac"}
_MAX_JSON_BODY = 2 * 1024 * 1024


def _safe_join(base: Path, rel: str) -> Path | None:
    """Resolve rel inside base; return None if it escapes base."""
    base_resolved = base.resolve()
    target = (base_resolved / urllib.parse.unquote(rel)).resolve()
    if target == base_resolved or base_resolved in target.parents:
        return target
    return None


def _safe_project_name(name) -> str:
    """Sanitize a project name for use as a single path component."""
    cleaned = "".join(
        ch if (ch.isalnum() or ch in ("_", "-")) else "_"
        for ch in str(name or "").strip()
    ).strip("._-")
    return cleaned or "astro_demo"


def _atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)

# Global live job state for background Director / Render / Sketch tasks
STATE_LOCK = threading.Lock()
JOB_STATE = {
    "rendering": False,
    "director_running": False,
    "pipeline_running": False,
    "queue_running": False,
    "progress": 0.0,
    "status": "Ready",
    "logs": ["AstroLab Web Studio ready."],
    "last_video": "",
}


def _append_log(msg: str) -> None:
    with STATE_LOCK:
        JOB_STATE["logs"].append(str(msg))
        if len(JOB_STATE["logs"]) > 250:
            JOB_STATE["logs"] = JOB_STATE["logs"][-250:]


def _job_progress(msg: str) -> None:
    with STATE_LOCK:
        JOB_STATE["status"] = str(msg)
    _append_log(msg)


def _claim_render_slot(flag: str) -> bool:
    """One heavy job at a time: pipeline/queue share the render slot."""
    with STATE_LOCK:
        if JOB_STATE["rendering"] or JOB_STATE["pipeline_running"] or JOB_STATE["queue_running"]:
            return False
        JOB_STATE[flag] = True
        JOB_STATE["rendering"] = True
        JOB_STATE["progress"] = 0.0
        return True


def _release_render_slot(flag: str) -> None:
    with STATE_LOCK:
        JOB_STATE[flag] = False
        JOB_STATE["rendering"] = False


def _default_session() -> dict:
    clips = []
    sb = BASE_DIR / "storyboard.json"
    if sb.exists():
        try:
            clips = json.loads(sb.read_text(encoding="utf-8"))
        except Exception:
            clips = []
    return {
        "project_name": "astro_demo",
        "episode_title": "Event Horizons & Relativity",
        "script_text": (
            "Astro: Welcome back to AstroLab! Today we explore how general relativity defines the exact boundary of a black hole.\n"
            "Dr. Nova: When a massive star collapses past its Schwarzschild radius, the escape velocity exceeds the speed of light and an event horizon forms.\n"
            "Astro: How does that compare to the escape velocity of Earth, the Sun, or even a neutron star?\n"
            "Dr. Nova: Earth needs just eleven kilometers per second, a neutron star requires half the speed of light, and at the horizon nothing escapes—confirmed directly by the Event Horizon Telescope.\n"
        ),
        "instructions": "",
        "episode_guest": "dr_nova",
        "lock_guest": True,
        "academic_level": "university",
        "backend": "gemini",
        "gemini_model": "Auto (Latest Flash)",
        "voice_engine": "kokoro",
        "host_voice": KOKORO_VOICE_OPTIONS[0],
        "guest_voice": "af_bella (US Female - Expressive Astrophysicist)",
        "music_style": "interstellar_organ",
        "music_volume": 0.18,
        "custom_music_path": "",
        "export_mode": "both",
        "show_captions": True,
        "show_chapter_bar": True,
        "include_title_card": True,
        "include_summary_card": True,
        "include_end_screen": True,
        "end_screen_hook": "",
        "bg_music_enabled": True,
        "smooth_transitions": True,
        "lively_mode": True,
        "show_nameplates": False,
        "bg_theme": "cosmic",
        "resume_render": False,
        "export_shorts_9x16": False,
        "char_fx": {
            "rim_lighting": True,
            "held_props": True,
            "listener_react": True,
            "secondary_motion": True,
            "podcast_mics": True,
            "custom_colors": False,
            "host_outfit": "#344B75",
            "host_hair": "#2B2A33",
            "host_glasses": False,
            "guest_outfit": "#4A3F6B",
            "guest_hair": "#3A2A24",
        },
        "clips": clips,
    }


def _load_session(project_name: str | None = None) -> dict:
    base = _default_session()
    if project_name:
        sf = BASE_DIR / "projects" / f"{_safe_project_name(project_name)}.json"
    else:
        sf = BASE_DIR / "session_state.json"
    if sf.exists():
        try:
            loaded = json.loads(sf.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                base.update(loaded)
        except Exception:
            pass
    # Normalize voice_engine to canonical id
    ve = str(base.get("voice_engine") or "kokoro")
    if "VoiceStudio" in ve:
        base["voice_engine"] = "voicestudio"
    elif "Kokoro" in ve:
        base["voice_engine"] = "kokoro"
    elif "Gemini" in ve:
        base["voice_engine"] = "gemini_tts"
    elif "Edge" in ve:
        base["voice_engine"] = "edge_tts"
    base["bg_theme"] = normalize_theme(base.get("bg_theme"))
    return base


def _save_session(state: dict) -> list[str]:
    proj_name = _safe_project_name(state.get("project_name"))
    state["project_name"] = proj_name
    _atomic_write_text(
        BASE_DIR / "session_state.json",
        json.dumps(state, indent=2, ensure_ascii=False),
    )
    proj_dir = BASE_DIR / "projects"
    proj_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(
        proj_dir / f"{proj_name}.json",
        json.dumps(state, indent=2, ensure_ascii=False),
    )
    if isinstance(state.get("clips"), list) and state["clips"]:
        _atomic_write_text(
            BASE_DIR / "storyboard.json",
            json.dumps(state["clips"], indent=2, ensure_ascii=False),
        )
    return _list_projects(proj_name)


def _list_projects(current: str = "astro_demo") -> list[str]:
    proj_dir = BASE_DIR / "projects"
    proj_dir.mkdir(parents=True, exist_ok=True)
    names = sorted({p.stem for p in proj_dir.glob("*.json")})
    if current and current not in names:
        names.insert(0, current)
    return names


def _open_windows_file_dialog(filetypes: list[tuple[str, str]]) -> str:
    """Open native Windows file picker from a short-lived tkinter root."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(filetypes=filetypes)
        root.destroy()
        return path or ""
    except Exception:
        return ""


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return  # keep console silent

    def _send_json(self, obj: dict | list, status: int = 200) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if length < 0 or length > _MAX_JSON_BODY:
            raise ValueError("Request body too large")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Invalid JSON body")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            return self._send_file(WEB_UI_DIR / "index.html", "text/html; charset=utf-8")
        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            target = _safe_join(WEB_UI_DIR, rel)
            if target is None:
                return self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return self._send_file(target)

        if path == "/api/bootstrap":
            session = _load_session()
            models = ["Auto (Latest Flash)"]
            try:
                models += get_available_gemini_models(BASE_DIR)[:15]
            except Exception:
                pass
            guests = [{"id": gid, "label": info["label"], "name": info["name"], "kokoro_voice": info["kokoro_voice"]} for gid, info in GUEST_CAST.items()]
            formulas = [{"label": lbl, "wb": wb, "sim": sim} for lbl, wb, sim in ASTRO_FORMULAS]
            return self._send_json({
                "session": session,
                "projects": _list_projects(session.get("project_name", "astro_demo")),
                "guests": guests,
                "kokoro_voices": KOKORO_VOICE_OPTIONS,
                "gemini_models": models,
                "board_sims": list(BOARD_SIMS) + ["lib:orbit", "lib:gravitational_lensing", "lib:redshift", "lib:cosmic_expansion", "lib:time_dilation", "lib:wave_interference"],
                "prop_icons": PROP_ICONS,
                "formulas": formulas,
                "gemini_keys": get_key_pool(BASE_DIR).count,
            })

        if path == "/api/project":
            name = (qs.get("name") or [""])[0].strip()
            return self._send_json({"session": _load_session(name)})

        if path == "/api/telemetry":
            info = get_system_telemetry()
            with STATE_LOCK:
                job = {
                    "rendering": JOB_STATE["rendering"],
                    "director_running": JOB_STATE["director_running"],
                    "pipeline_running": JOB_STATE["pipeline_running"],
                    "queue_running": JOB_STATE["queue_running"],
                    "progress": JOB_STATE["progress"],
                    "status": JOB_STATE["status"],
                    "logs": JOB_STATE["logs"][-80:],
                    "last_video": JOB_STATE["last_video"],
                }
            return self._send_json({"telemetry": info, "job": job})

        if path == "/api/queue":
            try:
                from engine.render_queue import list_jobs
                return self._send_json({"ok": True, "jobs": list_jobs(BASE_DIR)})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc), "jobs": []}, status=500)

        if path == "/api/voicestudio/voices":
            try:
                voices = list_voicestudio_voices()
                return self._send_json({"ok": True, "voices": voices})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc), "voices": []})

        if path == "/api/nasa/search":
            q = (qs.get("q") or [""])[0].strip() or "black hole"
            try:
                r = requests.get(
                    "https://images-api.nasa.gov/search",
                    params={"q": q, "media_type": "image", "page_size": 8},
                    timeout=10,
                )
                r.raise_for_status()
                items = (r.json().get("collection") or {}).get("items") or []
                results = []
                for it in items:
                    data0 = (it.get("data") or [{}])[0]
                    links = it.get("links") or []
                    thumb = next((lk.get("href") for lk in links if lk.get("render") == "image" and lk.get("href")), "")
                    if not thumb:
                        continue
                    results.append({
                        "nasa_id": str(data0.get("nasa_id") or ""),
                        "title": str(data0.get("title") or "NASA Space Image")[:70],
                        "center": str(data0.get("center") or "NASA"),
                        "year": str(data0.get("date_created") or "")[:4],
                        "thumb": thumb,
                    })
                    if len(results) >= 8:
                        break
                return self._send_json({"ok": True, "items": results})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc), "items": []})

        if path == "/api/audio/music_preview":
            preset = (qs.get("preset") or ["interstellar_organ"])[0]
            custom = (qs.get("path") or [""])[0].strip()
            if preset == "custom":
                custom_path = Path(custom)
                if custom_path.suffix.lower() not in _AUDIO_EXTS or not custom_path.is_file():
                    return self._send_json(
                        {"ok": False, "error": "Custom music must be an existing audio file"},
                        status=400,
                    )
                return self._send_file(custom_path)
            wav = get_builtin_music_path(BASE_DIR / "assets" / "music", preset=preset)
            return self._send_file(wav, "audio/wav")

        if path == "/api/preview_image":
            return self._send_file(BASE_DIR / "cache" / "live_preview.png", "image/png")

        if path == "/api/thumb_image":
            return self._send_file(BASE_DIR / "cache" / "ctr_thumbnail.png", "image/png")

        if path == "/api/audio/voice_preview":
            f = (qs.get("file") or [""])[0]
            target = BASE_DIR / "cache" / "voice" / Path(f).name
            return self._send_file(target, "audio/wav")

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        allowed_hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        if (self.headers.get("Host") or "") not in allowed_hosts:
            return self._send_json({"ok": False, "error": "Forbidden host"}, status=403)
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}:
            return self._send_json({"ok": False, "error": "Forbidden origin"}, status=403)
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json()
        except ValueError as exc:
            status = 413 if "too large" in str(exc) else 400
            return self._send_json({"ok": False, "error": str(exc)}, status=status)

        if path == "/api/save":
            projects = _save_session(body)
            _append_log(f"Saved project: {body.get('project_name', 'astro_demo')}")
            return self._send_json({"ok": True, "projects": projects})

        if path == "/api/browse":
            kind = body.get("kind", "music")
            if kind == "music":
                ft = [("Audio Files", "*.mp3;*.wav;*.ogg;*.m4a")]
            elif kind == "csv":
                ft = [("CSV Files", "*.csv")]
            elif kind == "json":
                ft = [("Storyboard JSON", "*.json")]
            elif kind == "media":
                ft = [("Board Media", "*.png;*.jpg;*.jpeg;*.webp;*.mp4;*.mov;*.webm")]
            else:
                ft = [("Audio Files", "*.wav;*.mp3;*.ogg;*.m4a")]
            chosen = _open_windows_file_dialog(ft)
            return self._send_json({"ok": True, "path": chosen})

        if path == "/api/storyboard/import":
            # Import a storyboard JSON: either {"clips": [...]} inline or
            # {"path": "..."} for a file the user picked in the native
            # dialog. Validates + normalizes only; the UI saves via
            # /api/save after putting the clips into its state.
            try:
                raw_clips = body.get("clips")
                if raw_clips is None and body.get("path"):
                    sb_path = Path(str(body["path"]).strip())
                    if sb_path.suffix.lower() != ".json":
                        raise ValueError("Storyboard file must be a .json file")
                    if not sb_path.is_file():
                        raise ValueError(f"Storyboard file not found: {sb_path}")
                    if sb_path.stat().st_size >= 5 * 1024 * 1024:
                        raise ValueError("Storyboard file is too large (limit 5MB)")
                    try:
                        raw_clips = json.loads(sb_path.read_text(encoding="utf-8-sig"))
                    except (OSError, json.JSONDecodeError) as exc:
                        raise ValueError(f"Could not read storyboard JSON: {exc}")
                if not isinstance(raw_clips, list) or not raw_clips:
                    raise ValueError(
                        "Storyboard must be a non-empty JSON list of clips "
                        '(send {"clips": [...]} or {"path": "file.json"})'
                    )
                if len(raw_clips) > 1000:
                    raise ValueError("Storyboard has too many clips (limit 1000)")
                clips = _normalize_clips(raw_clips)
                if not clips:
                    raise ValueError("No usable clips found in storyboard "
                                     "(each clip needs dialogue text)")
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=400)
            _append_log(f"Imported storyboard: {len(clips)} scenes")
            return self._send_json({"ok": True, "clips": clips, "count": len(clips)})

        if path == "/api/open_folder":
            project = _safe_project_name(body.get("project_name"))
            out_dir = BASE_DIR / "output" / project
            out_dir.mkdir(parents=True, exist_ok=True)
            os.startfile(str(out_dir))
            return self._send_json({"ok": True})

        if path == "/api/voice/preview":
            try:
                wav = preview_voice(
                    voice_label=body.get("voice") or "",
                    speaker=body.get("speaker") or "doc",
                    base_dir=BASE_DIR,
                    engine=body.get("engine") or "kokoro",
                )
                return self._send_json({"ok": True, "url": f"/api/audio/voice_preview?file={urllib.parse.quote(wav.name)}&t={int(time.time())}"})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=400)

        if path == "/api/preview_frame":
            try:
                out_png = BASE_DIR / "cache" / "live_preview.png"
                render_single_preview_frame(
                    clip_cfg=body.get("clip") or {},
                    out_png=out_png,
                    default_guest=body.get("default_guest") or "dr_nova",
                    lock_episode_guest=bool(body.get("lock_guest", True)),
                    show_captions=bool(body.get("show_captions", True)),
                    show_chapter_bar=bool(body.get("show_chapter_bar", True)),
                    ordered_chapters=body.get("chapters") or [],
                    char_fx=body.get("char_fx") or {},
                    bg_theme=normalize_theme(body.get("bg_theme")),
                )
                return self._send_json({"ok": True, "url": f"/api/preview_image?t={int(time.time()*1000)}"})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/youtube/thumbnail":
            try:
                out_png = BASE_DIR / "cache" / "ctr_thumbnail.png"
                project = _safe_project_name(body.get("project_name"))
                render_ctr_thumbnail(
                    out_png=out_png,
                    hook_text=body.get("hook_text") or "TIME STOPS?",
                    subtitle=body.get("subtitle") or "",
                    badge=body.get("badge") or "ASTROLAB",
                    character=body.get("character") or "doc",
                    guest_id=body.get("guest_id") or "dr_nova",
                    emotion=body.get("emotion") or "shocked",
                    bg_image_path=body.get("bg_image_path") or "",
                    char_fx=body.get("char_fx") or {},
                    bg_theme=normalize_theme(body.get("bg_theme")),
                )
                proj_thumb = BASE_DIR / "output" / project / "thumbnail.png"
                proj_thumb.parent.mkdir(parents=True, exist_ok=True)
                proj_thumb.write_bytes(out_png.read_bytes())
                return self._send_json({
                    "ok": True,
                    "url": f"/api/thumb_image?t={int(time.time()*1000)}",
                    "saved_path": str(proj_thumb),
                })
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/youtube/seo":
            try:
                seo = generate_youtube_seo_pack(
                    episode_title=body.get("episode_title") or "Exploring the Cosmos",
                    clips=body.get("clips") or [],
                    default_guest=body.get("episode_guest") or "dr_nova",
                    raw_script=body.get("script_text") or "",
                )
                return self._send_json({"ok": True, "seo": seo})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/generate_sim":
            topic = (body.get("topic") or "").strip()
            if not topic:
                return self._send_json({"ok": False, "error": "Enter a physics/astronomy topic first!"}, status=400)
            prompt = (
                f"Create a clean, visually stunning, animated 2D SVG physics/astronomy simulation for: {topic}\n"
                "(Even if the topic is in Arabic, all labels inside the SVG MUST be in crisp English.)\n\n"
                "OUTPUT RULES (STRICT):\n"
                "- Output ONLY the body of a JavaScript function that takes parameter `t` (time in seconds, float >= 0) "
                "and returns a template literal string containing `<svg width=\"640\" height=\"250\" viewBox=\"0 0 640 250\">...</svg>`.\n"
                "- Do NOT wrap in markdown ``` fences, do NOT include `function(...) {` or `}` wrapper — ONLY the inner JS statements ending with `return `<svg ...>...</svg>`;`.\n"
                "- Use smooth animations driven by `t` (e.g. `Math.sin(t * ...)`, `(t * 60) % 360`, pulsing glow, orbiting bodies, flowing waves/particles).\n"
                "- Design for a dark cosmic observatory chalkboard (#0C162C): use bright cyan (#38BDF8 / #4CC9F0), gold (#FFE66D / #E9C46A), coral (#F4A261), emerald (#34D399), purple (#A78BFA), and crisp white (#FAF7F2) labels.\n"
                "- Include 2-4 clear short English scientific labels inside the 640x250 canvas (keep all text inside x=30..610, y=28..238).\n"
                "- Keep it self-contained, fast, and 100% syntax-error free (no external URLs, no DOM access, only pure JS + Math + SVG string)."
            )
            try:
                pool = get_key_pool(BASE_DIR)
                if pool.count == 0:
                    raise RuntimeError("No Gemini API keys configured in .env")
                avail = get_available_gemini_models(BASE_DIR) or []
                candidates: list[str] = []
                for m in avail + ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.0-flash-lite"]:
                    if m and m not in candidates:
                        candidates.append(m)
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.55},
                }
                raw_code = ""
                last_err: Exception | None = None
                for model_id in candidates[:6]:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"

                    def _call_sim(api_key: str, _u: str = url) -> str:
                        resp = requests.post(_u, headers={"x-goog-api-key": api_key}, json=payload, timeout=75)
                        if not resp.ok:
                            raise RuntimeError(f"Gemini error ({resp.status_code}) on {model_id}")
                        cands = resp.json().get("candidates") or []
                        if not cands:
                            raise RuntimeError("Empty Gemini response")
                        parts = (cands[0].get("content") or {}).get("parts") or []
                        return "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()

                    try:
                        raw_code = pool.execute_with_failover(_call_sim)
                        if raw_code:
                            break
                    except Exception as err:
                        last_err = err
                        time.sleep(0.8)
                if not raw_code:
                    raise last_err or RuntimeError("All Gemini models busy; try again shortly.")
                # Strip markdown fences & accidental function wrapper
                def _clean_sim_code(raw: str) -> str:
                    c = re.sub(r"^```[a-zA-Z]*\s*", "", (raw or "").strip())
                    c = re.sub(r"\s*```$", "", c).strip()
                    m_fn = re.match(r"^(?:function\s*\w*\s*\([^)]*\)|(?:\([^)]*\)|t)\s*=>)\s*\{([\s\S]*)\}\s*;?$", c)
                    if m_fn:
                        c = m_fn.group(1).strip()
                    return c

                def _validate_sim_code(c: str) -> str | None:
                    if "<svg" not in c or "</svg>" not in c:
                        return "Missing <svg>...</svg> tag in returned template literal."
                    if "return" not in c:
                        return "Missing `return` statement."
                    if c.count("`") % 2 != 0:
                        return "Unbalanced template-literal backticks (`)."
                    if c.count("{") != c.count("}") or c.count("(") != c.count(")"):
                        return "Unbalanced braces or parentheses."
                    return None

                code = _clean_sim_code(raw_code)
                err_msg = _validate_sim_code(code)
                # Manim-Generator style Self-Healing Reviewer Pass (auto-fixes broken AI code once!)
                if err_msg:
                    _append_log(f"[Live Sim AI] Reviewer caught issue ({err_msg}); auto-fixing...")
                    fix_prompt = (
                        f"Fix this JavaScript SVG simulation function body for '{topic}'.\n"
                        f"Error found: {err_msg}\n\nBroken code:\n{code}\n\n"
                        "Return ONLY the fixed inner JS function body (no markdown fences, no function wrapper) "
                        "that takes `t` and ends with `return `<svg width=\"640\" height=\"250\" viewBox=\"0 0 640 250\">...</svg>`;`."
                    )
                    fix_payload = {"contents": [{"parts": [{"text": fix_prompt}]}], "generationConfig": {"temperature": 0.2}}
                    try:
                        fix_url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidates[0]}:generateContent"

                        def _call_fix(api_key: str) -> str:
                            r2 = requests.post(fix_url, headers={"x-goog-api-key": api_key}, json=fix_payload, timeout=60)
                            if not r2.ok:
                                raise RuntimeError(f"Fix error {r2.status_code}")
                            parts2 = (r2.json().get("candidates", [{}])[0].get("content") or {}).get("parts") or []
                            return "\n".join(p.get("text", "") for p in parts2 if p.get("text")).strip()

                        code = _clean_sim_code(pool.execute_with_failover(_call_fix))
                        err_msg = _validate_sim_code(code)
                    except Exception:
                        pass
                if err_msg:
                    raise RuntimeError(f"AI simulation validation failed: {err_msg}")
                _append_log(f"[Live Sim AI] Verified & ready: custom 30fps simulation for '{topic}'")
                return self._send_json({"ok": True, "code": code, "topic": topic})
            except Exception as exc:
                _append_log(f"[Live Sim AI Error] {exc}")
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/nasa/download":
            url = (body.get("url") or "").strip()
            nasa_id = re.sub(r"[^A-Za-z0-9_-]", "_", (body.get("nasa_id") or "nasa_img").strip()) or "nasa_img"
            project = _safe_project_name(body.get("project_name"))
            if not url.startswith(("https://images-assets.nasa.gov/", "https://images-api.nasa.gov/")):
                return self._send_json({"ok": False, "error": "Invalid NASA image URL"}, status=400)
            try:
                dest_dir = BASE_DIR / "output" / project / "assets" / "nasa"
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / f"{nasa_id}.jpg"
                if not dest.exists() or dest.stat().st_size < 1024:
                    resp = requests.get(url, timeout=20)
                    resp.raise_for_status()
                    dest.write_bytes(resp.content)
                _append_log(f"[NASA] Attached image: {dest.name}")
                return self._send_json({"ok": True, "path": str(dest)})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/sketch":
            try:
                project = _safe_project_name(body.get("project_name"))
                cache_dir = BASE_DIR / "output" / project / "assets" / "sketches"
                gen_path = generate_astro_sketch_image(
                    text=(body.get("text") or "").strip(),
                    whiteboard_text=(body.get("whiteboard_text") or "").strip(),
                    director_instructions=(body.get("instructions") or "").strip(),
                    cache_dir=cache_dir,
                    base_dir=BASE_DIR,
                    force_regenerate=bool(body.get("force", False)),
                    log_cb=_append_log,
                )
                if gen_path and gen_path.exists():
                    return self._send_json({"ok": True, "path": str(gen_path)})
                return self._send_json({"ok": False, "error": "Could not generate AI sketch."}, status=500)
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/generate_script":
            topic = (body.get("topic") or "").strip()
            if not topic:
                return self._send_json({"ok": False, "error": "Please enter a topic first."}, status=400)
            dur_min = float(body.get("duration_min") or 3)
            acad = (body.get("academic_level") or "university").strip().lower()
            guest_info = get_guest_info(body.get("episode_guest") or "dr_nova")
            guest_name = guest_info["name"]
            target_words = max(120, int(dur_min * 150))
            turns = max(6, int(dur_min * 4.5))
            if acad == "general":
                style_note = (
                    "GENERAL PUBLIC EDUTAINMENT: Keep it super simple, warm, funny, and crystal-clear for everyday viewers "
                    "with ZERO intimidating math jargon. Use vivid everyday analogies (bowling balls, race cars, flashlights), "
                    "mind-blowing cosmic comparisons, playful banter, and pure curiosity."
                )
            elif acad == "advanced":
                style_note = (
                    "ADVANCED UNIVERSITY / ASTROPHYSICS SEMINAR: Target physics & astronomy undergraduates/graduates. "
                    "Walk step-by-step through real mathematical relationships, scaling laws, physical derivations, exact SI/CGS values, "
                    "and explicit named equations (e.g., Schwarzschild metric, Einstein field equations, Hawking temperature T_H = hbar c^3 / (8 pi G M k_B), "
                    "virial theorem, hydrostatic equilibrium, Friedmann equation) with real peer-reviewed citations (Einstein 1915, Hawking 1974, EHT 2019, LIGO 2015, JWST). "
                    "Keep the dialogue lively and conversational while remaining 100% mathematically rigorous."
                )
            else:
                style_note = (
                    "UNIVERSITY DOCUMENTARY (BALANCED): Designed for university students & serious science lovers. "
                    "Combine intuitive visual explanations with 2–4 real physics equations explained clearly in words (plus exact numerical comparisons "
                    "in km/s, Kelvin, or solar masses) and real citations to landmark papers/telescopes (Einstein, Hawking, EHT, JWST, LIGO). "
                    "Keep Astro energetic and curious so it never feels like a dry lecture."
                )
            prompt = (
                f"Write a complete English TV-STYLE SCIENCE INTERVIEW SHOW script about: {topic}\n"
                f"(Even if the topic above is written in Arabic or another language, write the entire script in natural, vivid English.)\n\n"
                f"SHOW FORMAT (TV TALK-SHOW / DOCUMENTARY INTERVIEW):\n"
                f"- Think of a lively, charismatic TV science show (like StarTalk / Neil deGrasse Tyson / PBS Space Time).\n"
                f"- Astro (THE TV HOST): Energetic, witty, space-obsessed interviewer. Astro's job is to OPEN the show with a gripping hook, welcome {guest_name}, and ASK sharp, curious, relatable QUESTIONS and follow-up reactions that guide the viewer step-by-step.\n"
                f"- {guest_name} (THE EXPERT GUEST — {guest_info['role']}): The star guest who ANSWERS Astro's questions clearly, vividly, and memorably, breaking down the physics with crisp explanations, analogies, and mind-blowing facts.\n\n"
                f"REQUIREMENTS:\n"
                f"- Target length: ~{target_words} words (~{dur_min:g} minutes spoken), roughly {turns} dialogue lines.\n"
                f"- Style: {style_note}\n"
                f"- STRICTLY ALTERNATE every single turn in Q&A interview style:\n"
                f"  Line 1 — Astro: <Gripping TV hook + welcomes {guest_name} + asks the opening big question>\n"
                f"  Line 2 — {guest_name}: <Clear, fascinating answer to Astro's question>\n"
                f"  Line 3 — Astro: <Engaged host reaction + asks the next deeper follow-up question>\n"
                f"  Line 4 — {guest_name}: <Explains the physics/concept behind that question>\n"
                f"  ...continue alternating Q&A smoothly, ending with Astro thanking {guest_name} and teasing the next episode!\n"
                f"- Format EVERY line strictly as either:\n"
                f"  Astro: <spoken dialogue>\n"
                f"  {guest_name}: <spoken dialogue>\n"
                f"- Do NOT include markdown bold/asterisks, stage directions in brackets, slashes (/), backslashes (\\), LaTeX symbols, or scene headings—ONLY clean, natural spoken English 'Speaker: dialogue' lines (write 'kilometers per second' instead of 'km/s', and spell out equations in spoken words).\n"
                f"- On the VERY FIRST line, output: TITLE: <Short Catchy English Episode Title>\n"
                f"- Then a blank line, then the dialogue lines."
            )
            try:
                pool = get_key_pool(BASE_DIR)
                if pool.count == 0:
                    raise RuntimeError("No Gemini API keys configured in .env")
                model_choice = (body.get("gemini_model") or "").strip()
                avail = get_available_gemini_models(BASE_DIR) or []
                candidates: list[str] = []
                if model_choice and "Auto" not in model_choice:
                    candidates.append(model_choice)
                for m in avail + ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.0-flash-lite"]:
                    if m and m not in candidates:
                        candidates.append(m)

                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.75},
                }

                raw_text = ""
                last_err: Exception | None = None
                for model_id in candidates[:6]:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"

                    def _call_gen(api_key: str, _u: str = url) -> str:
                        resp = requests.post(_u, headers={"x-goog-api-key": api_key}, json=payload, timeout=90)
                        if not resp.ok:
                            raise RuntimeError(f"Gemini error ({resp.status_code}) on {model_id}: {resp.text[:250]}")
                        cands = resp.json().get("candidates") or []
                        if not cands:
                            raise RuntimeError("Gemini returned empty response.")
                        parts = (cands[0].get("content") or {}).get("parts") or []
                        return "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()

                    try:
                        raw_text = pool.execute_with_failover(_call_gen)
                        if raw_text:
                            break
                    except Exception as err:
                        last_err = err
                        _append_log(f"[Script AI] {model_id} busy/unavailable, trying fallback model...")
                        time.sleep(1.0)
                if not raw_text:
                    raise last_err or RuntimeError("All Gemini models are currently busy. Please try again in a few seconds.")
                lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
                ep_title = topic
                script_lines = []
                for ln in lines:
                    if ln.upper().startswith("TITLE:"):
                        ep_title = ln.split(":", 1)[1].strip().strip('"').strip("*")
                    else:
                        script_lines.append(ln.replace("**", ""))
                script_out = "\n".join(script_lines)
                slug = re.sub(r"[^a-z0-9]+", "_", ep_title.lower()).strip("_")[:28] or "astro_episode"
                _append_log(f"[Script AI] Generated ~{len(script_out.split())} words for '{ep_title}'")
                return self._send_json({
                    "ok": True,
                    "script": script_out,
                    "title": ep_title,
                    "slug": slug,
                    "word_count": len(script_out.split()),
                })
            except Exception as exc:
                _append_log(f"[Script AI Error] {exc}")
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/director":
            with STATE_LOCK:
                if JOB_STATE["director_running"]:
                    return self._send_json({"ok": False, "error": "Director already running"}, status=409)
                JOB_STATE["director_running"] = True
            try:
                clips, msg = generate_clips(
                    body.get("script_text") or "",
                    body.get("instructions") or "",
                    backend="offline" if body.get("offline_fast") else (body.get("backend") or "gemini"),
                    base_dir=BASE_DIR,
                    model_choice=body.get("gemini_model") or "Auto (Latest Flash)",
                    academic_level=body.get("academic_level") or "university",
                    lock_episode_guest=bool(body.get("lock_guest", True)),
                    log_cb=_append_log,
                )
                _append_log(msg)
                return self._send_json({"ok": True, "clips": clips, "message": msg})
            except Exception as exc:
                _append_log(f"Director Error: {exc}")
                return self._send_json({"ok": False, "error": str(exc)}, status=500)
            finally:
                with STATE_LOCK:
                    JOB_STATE["director_running"] = False

        if path == "/api/merge":
            try:
                project = _safe_project_name(body.get("project_name"))
                preset = body.get("music_style") or "interstellar_organ"
                custom_path = (body.get("custom_music_path") or "").strip() if preset == "custom" else ""
                full_path = merge_project_clips(
                    BASE_DIR,
                    project,
                    include_overlays=False,
                    bg_music_enabled=bool(body.get("bg_music_enabled", True)),
                    bg_music_path=custom_path,
                    bg_music_preset=preset if preset != "custom" else "interstellar_organ",
                    bg_music_volume=float(body.get("music_volume", 0.18)),
                    smooth_transitions=bool(body.get("smooth_transitions", True)),
                )
                _append_log(f"Merged full video: {full_path}")
                os.startfile(str(full_path.parent))
                return self._send_json({"ok": True, "path": str(full_path)})
            except Exception as exc:
                _append_log(f"Merge Error: {exc}")
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/render":
            with STATE_LOCK:
                if JOB_STATE["rendering"]:
                    return self._send_json({"ok": False, "error": "Render already in progress"}, status=409)
                JOB_STATE["rendering"] = True
                JOB_STATE["progress"] = 0.0
                JOB_STATE["status"] = "Starting render..."

            state = body.get("state") or {}
            selected_only = bool(body.get("selected_only", False))
            selected_idx = body.get("selected_idx")
            _save_session(state)

            def worker() -> None:
                try:
                    clips = state.get("clips") or []
                    indices = [int(selected_idx)] if (selected_only and selected_idx is not None) else list(range(len(clips)))
                    project = _safe_project_name(state.get("project_name"))
                    export_mode = "separate" if selected_only else (state.get("export_mode") or "both")
                    ve = state.get("voice_engine") or "kokoro"
                    voice_overrides = None
                    if ve in ("kokoro", "voicestudio"):
                        fb_doc = "demo0001" if ve == "voicestudio" else HOST_PROFILE["kokoro_voice"]
                        fb_fr = "demo0001" if ve == "voicestudio" else "af_bella"
                        voice_overrides = {
                            "doc": parse_kokoro_voice_id(state.get("host_voice") or "", fb_doc),
                            "friend": parse_kokoro_voice_id(state.get("guest_voice") or "", fb_fr),
                        }
                    preset = state.get("music_style") or "interstellar_organ"
                    custom_m = (state.get("custom_music_path") or "").strip() if preset == "custom" else ""

                    def _prog(pct: float, msg: str) -> None:
                        with STATE_LOCK:
                            JOB_STATE["progress"] = max(0.0, min(1.0, float(pct)))
                            JOB_STATE["status"] = msg
                        _append_log(msg)

                    render_project_clips(
                        base_dir=BASE_DIR,
                        project_name=project,
                        clips=clips,
                        clip_indices=indices,
                        export_mode=export_mode,
                        voice_engine=ve,
                        voice_overrides=voice_overrides,
                        director_instructions=state.get("instructions") or "",
                        default_guest=normalize_guest_id(state.get("episode_guest") or "dr_nova"),
                        lock_episode_guest=bool(state.get("lock_guest", True)),
                        show_nameplates=bool(state.get("show_nameplates", False)),
                        show_captions=bool(state.get("show_captions", True)),
                        show_chapter_bar=bool(state.get("show_chapter_bar", True)),
                        include_title_card=bool(state.get("include_title_card", True)) and not selected_only,
                        include_summary_card=bool(state.get("include_summary_card", True)) and not selected_only,
                        include_end_screen=bool(state.get("include_end_screen", True)) and not selected_only,
                        end_screen_hook=(state.get("end_screen_hook") or "").strip(),
                        episode_title=(state.get("episode_title") or project.replace("_", " ")).strip(),
                        bg_music_enabled=bool(state.get("bg_music_enabled", True)),
                        bg_music_path=custom_m,
                        bg_music_preset=preset if preset != "custom" else "interstellar_organ",
                        bg_music_volume=float(state.get("music_volume", 0.18)),
                        smooth_transitions=bool(state.get("smooth_transitions", True)),
                        lively_mode=bool(state.get("lively_mode", True)),
                        resume_existing=bool(state.get("resume_render", False)) and not selected_only,
                        export_shorts_9x16=bool(state.get("export_shorts_9x16", False)) and not selected_only,
                        char_fx=state.get("char_fx") or {},
                        bg_theme=normalize_theme(state.get("bg_theme")),
                        progress_cb=_prog,
                    )
                    out_dir = BASE_DIR / "output" / project
                    with STATE_LOCK:
                        JOB_STATE["progress"] = 1.0
                        JOB_STATE["status"] = "Render complete!"
                        JOB_STATE["last_video"] = str(out_dir / "full_video.mp4")
                    os.startfile(str(out_dir))
                except Exception as exc:
                    _append_log(f"Render Error: {exc}")
                    with STATE_LOCK:
                        JOB_STATE["status"] = f"Error: {exc}"
                finally:
                    with STATE_LOCK:
                        JOB_STATE["rendering"] = False

            threading.Thread(target=worker, daemon=True).start()
            return self._send_json({"ok": True})

        if path == "/api/pipeline":
            topic = str(body.get("topic") or "").strip()
            if not topic:
                return self._send_json({"ok": False, "error": "topic required"}, status=400)
            project = _safe_project_name(body.get("project_name"))
            if not _claim_render_slot("pipeline_running"):
                return self._send_json({"ok": False, "error": "Another render/pipeline job is running"}, status=409)

            def pipeline_worker() -> None:
                try:
                    from engine.pipeline import run_episode
                    _job_progress(f"Pipeline started: {topic}")
                    result = run_episode(
                        BASE_DIR, topic, project,
                        script=str(body.get("script") or ""),
                        make_shorts=bool(body.get("make_shorts", True)),
                        voice_engine=str(body.get("voice_engine") or "kokoro"),
                        bg_theme=normalize_theme(body.get("bg_theme")),
                        progress_cb=_job_progress,
                    )
                    with STATE_LOCK:
                        JOB_STATE["progress"] = 1.0
                        JOB_STATE["status"] = "Pipeline complete!" if not result.get("errors") else "Pipeline finished with errors (see log)"
                        if result.get("video"):
                            JOB_STATE["last_video"] = result["video"]
                    _append_log(f"Pipeline result: {result}")
                except Exception as exc:
                    _append_log(f"Pipeline Error: {exc}")
                    with STATE_LOCK:
                        JOB_STATE["status"] = f"Error: {exc}"
                finally:
                    _release_render_slot("pipeline_running")

            threading.Thread(target=pipeline_worker, daemon=True).start()
            return self._send_json({"ok": True})

        if path == "/api/queue/add":
            try:
                from engine.render_queue import add_job
                job = add_job(BASE_DIR, {
                    "topic": str(body.get("topic") or "").strip(),
                    "project_name": _safe_project_name(body.get("project_name")),
                    "script": str(body.get("script") or ""),
                    "make_shorts": bool(body.get("make_shorts", True)),
                    "voice_engine": str(body.get("voice_engine") or "kokoro"),
                    "bg_theme": normalize_theme(body.get("bg_theme")),
                })
                _append_log(f"Queued episode: {job['project_name']} — {job['topic']}")
                return self._send_json({"ok": True, "job": job})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=400)

        if path == "/api/queue/run":
            if not _claim_render_slot("queue_running"):
                return self._send_json({"ok": False, "error": "Another render/pipeline job is running"}, status=409)

            def queue_worker() -> None:
                try:
                    from engine.render_queue import run_all
                    _job_progress("Render queue started")
                    jobs = run_all(BASE_DIR, progress_cb=_job_progress)
                    done = sum(1 for j in jobs if j.get("status") == "done")
                    with STATE_LOCK:
                        JOB_STATE["progress"] = 1.0
                        JOB_STATE["status"] = f"Queue finished: {done}/{len(jobs)} done"
                except Exception as exc:
                    _append_log(f"Queue Error: {exc}")
                    with STATE_LOCK:
                        JOB_STATE["status"] = f"Error: {exc}"
                finally:
                    _release_render_slot("queue_running")

            threading.Thread(target=queue_worker, daemon=True).start()
            return self._send_json({"ok": True})

        if path == "/api/voice_qc":
            project = _safe_project_name(body.get("project_name"))
            out_root = BASE_DIR / "output" / project
            # Renderer keeps per-clip mixes in output/<project>/temp/clip_*_mix.wav
            wavs = sorted((out_root / "temp").glob("clip_*_mix.wav"))
            if not wavs and out_root.is_dir():
                wavs = sorted(out_root.rglob("*.wav"))
            if not wavs:
                return self._send_json(
                    {"ok": False, "error": f"No WAV files under output/{project} — render first"},
                    status=404)
            try:
                from engine.voice_qc import analyze_clips_audio
                report = analyze_clips_audio(wavs)
                return self._send_json({"ok": True, "project_name": project,
                                        "files": len(wavs), "report": report})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        if path == "/api/analytics":
            raw = str(body.get("csv_path") or "").strip()
            # Only CSVs inside the project folder (e.g. chosen via browse
            # into output/ or dropped at the root); no arbitrary reads.
            target = _safe_join(BASE_DIR, raw) if raw and not Path(raw).is_absolute() else None
            if target is None and raw:
                cand = Path(raw).resolve()
                if BASE_DIR.resolve() in cand.parents:
                    target = cand
            if target is None or target.suffix.lower() != ".csv" or not target.is_file():
                return self._send_json(
                    {"ok": False, "error": "csv_path must be an existing .csv inside the project folder"},
                    status=400)
            chapters = []
            for ch in body.get("chapters") or []:
                try:
                    if isinstance(ch, dict):
                        chapters.append((float(ch.get("start_sec", ch.get("at_sec", 0))), str(ch.get("title", ""))))
                    else:
                        chapters.append((float(ch[0]), str(ch[1])))
                except Exception:
                    continue
            try:
                from engine.analytics import analyze_retention
                report = analyze_retention(target, chapters=chapters or None)
                return self._send_json({"ok": True, "report": report})
            except Exception as exc:
                return self._send_json({"ok": False, "error": str(exc)}, status=500)

        self.send_error(HTTPStatus.NOT_FOUND)


def _launch_app_window(url: str) -> None:
    """Open the studio in a clean frameless desktop app window (Edge/Chrome --app mode)."""
    candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    for exe in candidates:
        if exe.exists():
            subprocess.Popen([str(exe), f"--app={url}", "--window-size=1320,840"])
            return
    webbrowser.open(url)


def main(open_window: bool = True) -> None:
    url = f"http://{HOST}:{PORT}"
    try:
        server = ThreadingHTTPServer((HOST, PORT), StudioHandler)
    except OSError:
        # Server is already running on this port — just open the app window.
        if open_window:
            _launch_app_window(url)
        return
    print(f"[AstroLab Web Studio] Running on {url}")
    if open_window:
        threading.Timer(0.6, lambda: _launch_app_window(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    import sys
    main(open_window=("--no-open" not in sys.argv))
