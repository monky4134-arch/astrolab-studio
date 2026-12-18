"""Shorts factory: pick the strongest hook clip and cut a 9:16 short.

Deterministic hook scoring (no randomness) so it is unit-testable.
Video cutting shells out to ffmpeg (imageio-ffmpeg build if available,
else system ffmpeg) with a center 9:16 crop that keeps both characters
in frame, scaled to 1080x1920.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

_WONDER_WORDS = (
    "impossible", "insane", "mind-blowing", "mind blowing", "wait",
    "what if", "never", "always", "secret", "hidden", "strange",
    "paradox", "infinity", "infinite", "zero", "nothing", "everything",
    "faster than light", "time travel", "black hole", "event horizon",
    "singularity", "dark matter", "dark energy", "multiverse",
)
_HOOK_EMOTIONS = {"excited": 3.0, "shocked": 3.0, "surprised": 2.5,
                  "playful": 1.0, "curious": 1.5, "amazed": 3.0}
_NUMBER_RE = re.compile(r"\d")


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
    # Length: a hook should be punchy. Prefer ~40-140 spoken characters.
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
            "or put ffmpeg on PATH")
    return exe


def _escape_drawtext(text: str) -> str:
    # Escape for ffmpeg drawtext filter argument.
    out = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    out = out.replace("%", "\\%").replace("[", "\\[").replace("]", "\\]")
    out = out.replace(",", "\\,").replace(";", "\\;")
    return out


def make_short(base_dir, video_path, out_path, start: float = 0.0,
               duration: float = 40.0, hook_text: str = "") -> Path:
    """Cut [start, start+duration] from video_path into a 1080x1920 short.

    Center-crops to 9:16 (both characters sit near frame center in the
    two-shot layout), scales to 1080x1920, optionally burns hook_text as
    a top title. Raises RuntimeError with a clear message on failure.
    """
    src = Path(video_path)
    if not src.is_file():
        raise FileNotFoundError(f"make_short: video not found: {src}")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _ffmpeg_exe()

    vf = "crop='min(iw,ih*9/16)':ih,scale=1080:1920:flags=lanczos,setsar=1"
    if hook_text.strip():
        title = _escape_drawtext(hook_text.strip()[:80])
        vf += (f",drawtext=text='{title}':fontsize=64:fontcolor=white:"
               "borderw=3:bordercolor=black:x=(w-text_w)/2:y=80")

    def run(filtergraph: str) -> subprocess.CompletedProcess:
        cmd = [ffmpeg, "-y", "-ss", f"{max(0.0, start):.3f}", "-i", str(src),
               "-t", f"{max(1.0, duration):.3f}", "-vf", filtergraph,
               "-c:v", "libx264", "-preset", "medium", "-crf", "19",
               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
               str(out)]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=1800)

    proc = run(vf)
    if proc.returncode != 0 and hook_text.strip():
        # drawtext can fail on builds without libfreetype / missing fonts:
        # retry without the title rather than failing the whole short.
        print("[Shorts] drawtext failed, retrying without hook title")
        proc = run("crop='min(iw,ih*9/16)':ih,scale=1080:1920:flags=lanczos,setsar=1")
    if proc.returncode != 0 or not out.is_file():
        tail = (proc.stderr or "")[-800:]
        raise RuntimeError(f"make_short: ffmpeg failed ({proc.returncode}): {tail}")
    return out
