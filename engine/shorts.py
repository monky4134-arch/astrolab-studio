"""Shorts factory: pick the strongest hook clip and cut a 9:16 short.

Deterministic hook scoring (no randomness) so it is unit-testable.
Supports smart vertical layouts for AstroLab 16:9 episodes:
  - "auto"        : split_board for whiteboard/sim clips, speaker for dialogue, blur_fit fallback
  - "split_board" : whiteboard zoomed in top half (1080x960) + active speaker in bottom half (1080x960)
  - "speaker"     : active-speaker-centered 9:16 crop (doc left, friend right)
  - "blur_fit"    : full 16:9 frame centered over blurred dark cosmic backdrop
  - "center"      : classic center 9:16 crop
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

try:
    from engine.proc_utils import silent_popen_kwargs
except Exception:
    def silent_popen_kwargs() -> dict:
        return {}

_WONDER_WORDS = (
    "impossible", "insane", "mind-blowing", "mind blowing", "wait",
    "what if", "never", "always", "secret", "hidden", "strange",
    "paradox", "infinity", "infinite", "zero", "nothing", "everything",
    "faster than light", "time travel", "black hole", "event horizon",
    "singularity", "dark matter", "dark energy", "multiverse",
)
_HOOK_EMOTIONS = {
    "excited": 3.0, "shocked": 3.0, "surprised": 2.5,
    "playful": 1.0, "curious": 1.5, "amazed": 3.0,
}
_NUMBER_RE = re.compile(r"\d")
_BOARD_BGS = {
    "astro_whiteboard", "star_map_board", "physics_chalkboard",
    "vanilla_whiteboard", "whiteboard_studio", "cork_evidence_board", "slate_gray_board",
}


def score_clip(clip: dict, duration: float | None = None) -> float:
    """Deterministic hook score for one storyboard clip."""
    text = str(clip.get("text") or "")
    low = text.lower()
    score = 0.0
    if "?" in text:
        score += 4.0
    if _NUMBER_RE.search(text):
        score += 2.0
    score += 1.5 * sum(1 for w in _WONDER_WORDS if w in low)
    for key in ("doc_emotion", "friend_emotion"):
        score += _HOOK_EMOTIONS.get(str(clip.get(key) or "").lower(), 0.0)
    if str(clip.get("mode") or "") in ("chapter_card", "summary_card", "end_screen"):
        score -= 10.0
    n = len(text.strip())
    if n == 0:
        score -= 10.0
    elif 40 <= n <= 140:
        score += 2.0
    elif n < 25:
        score -= 1.0
    elif n > 260:
        score -= 2.0
    if duration is not None:
        if 3.0 <= duration <= 9.0:
            score += 2.0
        elif duration > 15.0:
            score -= 2.0
    return score


def pick_hook(clips: list[dict], durations: list[float] | None = None) -> tuple[int, float]:
    """Return (index, score) of the strongest hook clip. Ties -> earliest."""
    if not clips:
        raise ValueError("pick_hook: no clips")
    best_i, best_s = 0, float("-inf")
    for i, clip in enumerate(clips):
        dur = durations[i] if durations and i < len(durations) else None
        s = score_clip(clip, dur)
        if s > best_s:
            best_i, best_s = i, s
    return best_i, best_s


def _ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe:
            return exe
    except Exception:
        pass
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError(
            "ffmpeg not found: install imageio-ffmpeg (in requirements.txt) "
            "or put ffmpeg on PATH"
        )
    return exe


def _escape_drawtext(text: str) -> str:
    out = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    out = out.replace("%", "\\%").replace("[", "\\[").replace("]", "\\]")
    out = out.replace(",", "\\,").replace(";", "\\;")
    return out


def _resolve_layout(layout: str, clip: dict | None, speaker: str) -> tuple[str, str]:
    spk = (speaker or (clip.get("speaker") if isinstance(clip, dict) else "") or "").strip().lower()
    chosen = (layout or "auto").strip().lower()
    if chosen != "auto":
        return chosen, spk

    if isinstance(clip, dict):
        mode = str(clip.get("mode") or "").strip().lower()
        bg = str(clip.get("background") or "").strip().lower()
        has_board = (
            mode in ("whiteboard_ref", "whiteboard_sketch")
            or bg in _BOARD_BGS
            or bool(str(clip.get("board_sim") or "").strip())
            or bool(str(clip.get("whiteboard_text") or "").strip())
        )
        if has_board:
            return "split_board", spk
        if mode == "solo_focus":
            return "center", spk
        if spk in ("doc", "friend"):
            return "speaker", spk
    elif spk in ("doc", "friend"):
        return "speaker", spk
    return "blur_fit", spk


def _build_filtergraph(layout: str, speaker: str, hook_text: str = "") -> str:
    if layout == "split_board":
        # Top half: crisp whiteboard area; bottom half: active speaker framing.
        if speaker == "doc":
            x_expr = "iw*0.04"
        elif speaker == "friend":
            x_expr = "iw*0.48"
        else:
            x_expr = "iw*0.24"
        base = (
            "[0:v]split=2[bsrc][ssrc];"
            "[bsrc]crop=iw*0.60:ih*0.60:iw*0.20:ih*0.08,"
            "scale=1080:960:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=1080:960:(ow-iw)/2:(oh-ih)/2:color=#0B101D[top];"
            f"[ssrc]crop=iw*0.48:ih*0.76:{x_expr}:ih*0.18,"
            "scale=1080:960:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1080:960[bot];"
            "[top][bot]vstack=inputs=2,setsar=1[vbase]"
        )
    elif layout == "speaker":
        if speaker == "doc":
            x_expr = "'max(0,min(iw-ow,iw*0.32-ow/2))'"
        elif speaker == "friend":
            x_expr = "'max(0,min(iw-ow,iw*0.68-ow/2))'"
        else:
            x_expr = "(iw-ow)/2"
        base = (
            f"[0:v]crop='min(iw,ih*9/16)':ih:{x_expr}:0,"
            "scale=1080:1920:flags=lanczos,setsar=1[vbase]"
        )
    elif layout == "blur_fit":
        base = (
            "[0:v]split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=18:2,eq=brightness=-0.12[bg_blur];"
            "[fg]scale=1080:-2:flags=lanczos[fg_fit];"
            "[bg_blur][fg_fit]overlay=(W-w)/2:(H-h)/2,setsar=1[vbase]"
        )
    else:
        base = "[0:v]crop='min(iw,ih*9/16)':ih,scale=1080:1920:flags=lanczos,setsar=1[vbase]"

    if hook_text.strip():
        title = _escape_drawtext(hook_text.strip()[:72])
        return (
            f"{base};[vbase]drawtext=text='{title}':fontsize=56:fontcolor=white:"
            "borderw=4:bordercolor=black:x=(w-text_w)/2:y=68[vout]"
        )
    return base.replace("[vbase]", "[vout]")


def make_short(
    base_dir,
    video_path,
    out_path,
    start: float = 0.0,
    duration: float = 40.0,
    hook_text: str = "",
    *,
    layout: str = "auto",
    clip: dict | None = None,
    speaker: str = "",
) -> Path:
    """Cut [start, start+duration] from video_path into a 1080x1920 vertical short."""
    src = Path(video_path)
    if not src.is_file():
        raise FileNotFoundError(f"make_short: video not found: {src}")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _ffmpeg_exe()

    resolved_layout, resolved_speaker = _resolve_layout(layout, clip, speaker)
    fc_with_title = _build_filtergraph(resolved_layout, resolved_speaker, hook_text)
    fc_no_title = _build_filtergraph(resolved_layout, resolved_speaker, "")

    def run(filtergraph: str) -> subprocess.CompletedProcess:
        cmd = [
            ffmpeg, "-y",
            "-ss", f"{max(0.0, start):.3f}",
            "-i", str(src),
            "-t", f"{max(1.0, duration):.3f}",
            "-filter_complex", filtergraph,
            "-map", "[vout]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
            "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(out),
        ]
        return subprocess.run(
            cmd, capture_output=True, text=True, timeout=1800, **silent_popen_kwargs()
        )

    proc = run(fc_with_title)
    if proc.returncode != 0 and hook_text.strip():
        print("[Shorts] drawtext failed, retrying without hook title")
        proc = run(fc_no_title)
    if proc.returncode != 0 or not out.is_file():
        tail = (proc.stderr or "")[-800:]
        raise RuntimeError(f"make_short: ffmpeg failed ({proc.returncode}): {tail}")
    return out
