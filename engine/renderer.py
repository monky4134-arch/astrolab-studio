import bisect
import hashlib
import json
import gc
import math
import random
import re
import subprocess
import tempfile
import wave as _wave
from pathlib import Path
from typing import Callable

import imageio_ffmpeg
import numpy as np
from moviepy.editor import AudioFileClip, CompositeAudioClip
from playwright.sync_api import sync_playwright

from engine.lab_tools import convert_to_shorts_9x16, export_youtube_pack
from engine.lipsync import analyze_phonemes, get_mouth_shape_at, smooth_phoneme_cues
from engine.proc_utils import install_silent_subprocess_patch, silent_popen_kwargs
from engine.sketch_animator import render_whiteboard_sketch
from engine.svg_puppet import (
    HOST_PROFILE,
    background_image_uri,
    build_stage_html,
    get_guest_info,
    normalize_background,
    normalize_guest_id,
    normalize_theme,
)
from engine.voice import synthesize_voice
from tools.gen_sfx import generate_default_sfx, get_builtin_music_path

install_silent_subprocess_patch()

WIDTH, HEIGHT = 1920, 1080
FPS = 30
SAMPLE_RATE = 22050
XFADE_DURATION = 0.22

AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".m4a")
VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm", ".mkv")

DOC_ARM_POSES = {
    "rest":            ([415, 446, 368, 542, 348, 648], [562, 446, 608, 545, 622, 646], "relaxed", "relaxed", False),
    "explain_open":    ([415, 446, 362, 535, 346, 648], [562, 446, 618, 575, 702, 526], "relaxed", "open", False),
    "both_hands_open": ([415, 446, 332, 545, 276, 495], [562, 446, 648, 545, 708, 495], "open", "open", False),
    "point_up":        ([415, 446, 368, 542, 348, 648], [562, 446, 650, 490, 672, 360], "relaxed", "point_up", False),
    "point_friend":    ([415, 446, 368, 542, 348, 648], [562, 446, 650, 468, 745, 442], "relaxed", "point_right", False),
    "hip":             ([415, 446, 315, 540, 386, 618], [562, 446, 618, 575, 702, 526], "fist", "open", False),
    "shrug":           ([415, 446, 325, 530, 275, 470], [562, 446, 655, 530, 708, 470], "open", "open", False),
    "fist":            ([415, 446, 342, 520, 322, 455], [562, 446, 640, 520, 665, 450], "fist", "fist", False),
    "wave":            ([415, 446, 368, 542, 348, 648], [562, 446, 675, 440, 705, 310], "relaxed", "wave", False),
    "hands_on_head":   ([415, 446, 290, 380, 348, 245], [562, 446, 695, 380, 636, 245], "open", "open", True),
    "facepalm":        ([415, 446, 368, 542, 348, 648], [562, 446, 668, 520, 538, 258], "relaxed", "palm_flat", True),
    "scratch_head":    ([415, 446, 305, 360, 365, 210], [562, 446, 608, 545, 622, 646], "open", "relaxed", True),
}

FRIEND_ARM_POSES = {
    "rest":            ([418, 450, 374, 540, 362, 654], [576, 452, 625, 542, 635, 650], "relaxed", "relaxed", False),
    "hip":             ([418, 450, 374, 535, 362, 654], [576, 452, 682, 535, 612, 624], "relaxed", "fist", False),
    "explain_open":    ([418, 450, 348, 555, 278, 510], [576, 452, 682, 535, 612, 624], "open", "fist", False),
    "both_hands_open": ([418, 450, 330, 540, 272, 490], [576, 452, 664, 540, 722, 490], "open", "open", False),
    "point_up":        ([418, 450, 328, 490, 308, 365], [576, 452, 682, 535, 612, 624], "point_up", "fist", False),
    "point_friend":    ([418, 450, 330, 468, 240, 445], [576, 452, 682, 535, 612, 624], "point_left", "fist", False),
    "shrug":           ([418, 450, 325, 535, 275, 475], [576, 452, 668, 535, 718, 475], "open", "open", False),
    "fist":            ([418, 450, 335, 515, 308, 450], [576, 452, 650, 515, 672, 450], "fist", "fist", False),
    "wave":            ([418, 450, 315, 440, 285, 315], [576, 452, 682, 535, 612, 624], "wave", "fist", False),
    "hands_on_head":   ([418, 450, 290, 380, 342, 250], [576, 452, 700, 380, 646, 250], "open", "open", True),
    "facepalm":        ([418, 450, 328, 420, 448, 288], [576, 452, 682, 535, 612, 624], "palm_flat", "fist", True),
    "scratch_head":    ([418, 450, 374, 540, 362, 654], [576, 452, 685, 365, 620, 215], "relaxed", "open", True),
}

SPEAK_GESTURE_CYCLE = ["explain_open", "both_hands_open", "point_up", "point_friend", "hip", "explain_open"]


def _ease_in_out_cubic(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 4 * p * p * p if p < 0.5 else 1 - ((-2 * p + 2) ** 3) / 2


def _lerp_vec(a: list[float], b: list[float], t: float) -> list[float]:
    return [x + (y - x) * t for x, y in zip(a, b)]


def _find_audio(directory: Path, stem: str | None) -> Path | None:
    if not stem or not directory.exists():
        return None
    for ext in AUDIO_EXTENSIONS:
        c = directory / f"{Path(stem).stem}{ext}"
        if c.exists():
            return c
    return None


def _strip_stage_directions(text: str) -> str:
    cleaned = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", text)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _trim_clip(clip: AudioFileClip) -> AudioFileClip:
    chunks = list(clip.iter_chunks(fps=SAMPLE_RATE, quantize=False, nbytes=2, chunksize=50000))
    if not chunks:
        return clip
    samples = np.vstack(chunks)
    if samples.ndim == 2:
        samples = samples.mean(axis=1)
    non_silent = np.where(np.abs(samples) > 0.015)[0]
    if len(non_silent) > 0:
        end_t = min(clip.duration, (int(non_silent[-1]) / SAMPLE_RATE) + 0.06)
        if 0.2 < end_t < clip.duration - 0.05:
            return clip.subclip(0, end_t)
    return clip


def _extract_video_frames(video_path: Path, out_dir: Path, fps: int = FPS) -> list[Path]:
    """Extract frames from a board video at 30 FPS for crisp synchronized playback inside the whiteboard."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink(missing_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe, "-y", "-i", str(video_path),
        "-vf", f"fps={fps},scale=1088:604:force_original_aspect_ratio=decrease",
        "-q:v", "3",
        str(out_dir / "frame_%05d.jpg"),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
    return sorted(out_dir.glob("frame_*.jpg"))


class LivePuppetTrack:
    """
    V7 Puppet Track:
    - Active Listener Life: randomized blinking (2.5-4.5s + double-blinks), gentle chest breathing,
      subtle slow head sway, and occasional reactive listener nods.
    - Speech-Driven Hand Gestures for BOTH Doc & Friend: smoothly transitions arms every 1.1-1.7s
      while speaking so neither character stands stiffly.
    """

    def __init__(self, role: str, seed: int = 42) -> None:
        self.role = role
        self.poses = DOC_ARM_POSES if role == "doc" else FRIEND_ARM_POSES
        default_pose = "explain_open" if role == "doc" else "hip"

        l, r, ls, rs, fr = self.poses[default_pose]
        self.cur_l, self.cur_r = list(l), list(r)
        self.start_l, self.start_r = list(l), list(r)
        self.target_pose_name = default_pose
        self.pose_start_t = 0.0
        self.pose_dur = 0.42

        self.head_start = 0.0
        self.head_target = 0.0
        self.head_start_t = 0.0
        self.head_dur = 0.40

        self.cur_lean = 0.0
        self.cur_gaze_x = 0.0
        self.cur_gaze_y = 0.0

        self.rng = random.Random(seed)
        self.breath_phase = self.rng.uniform(0.0, math.tau)
        self.sway_phase = self.rng.uniform(0.0, math.tau)

        self.blinks: list[tuple[float, float]] = []
        tc = self.rng.uniform(1.8, 3.2)
        while tc < 600.0:
            self.blinks.append((tc, tc + 0.12))
            if self.rng.random() < 0.22:
                self.blinks.append((tc + 0.30, tc + 0.42))
            tc += self.rng.uniform(2.8, 4.5)
        self._blink_starts = [s for s, _ in self.blinks]

        self.listener_nods: list[float] = []
        tn = self.rng.uniform(1.8, 3.6)
        while tn < 600.0:
            self.listener_nods.append(tn)
            tn += self.rng.uniform(3.2, 5.8)

        self.speak_schedule: list[tuple[float, str]] = []
        ts = 0.0
        prev_g = ""
        while ts < 600.0:
            choices = [g for g in SPEAK_GESTURE_CYCLE if g != prev_g]
            g = self.rng.choice(choices)
            self.speak_schedule.append((ts, g))
            prev_g = g
            ts += self.rng.uniform(1.1, 1.7)
        self._speak_starts = [s for s, _ in self.speak_schedule]
        self._nod_starts = list(self.listener_nods)

        self.cur_head = 0.0
        self.cur_body_y = 0.0
        self.cur_pulse = 0.0
        self.cur_sacc_x = 0.0
        self.cur_sacc_y = 0.0
        self._prev_mouth = "closed"

        self.saccades: list[tuple[float, float, float]] = []
        tsc = self.rng.uniform(0.4, 1.0)
        while tsc < 600.0:
            self.saccades.append((tsc, self.rng.uniform(-1.3, 1.3), self.rng.uniform(-0.7, 0.7)))
            tsc += self.rng.uniform(0.8, 1.6)
        self._sacc_starts = [s for s, _, _ in self.saccades]

    def _is_blinking(self, t: float) -> bool:
        idx = bisect.bisect_right(self._blink_starts, t) - 1
        return idx >= 0 and self.blinks[idx][0] <= t < self.blinks[idx][1]

    def _get_speak_gesture(self, scene_t: float) -> str:
        idx = bisect.bisect_right(self._speak_starts, scene_t) - 1
        return self.speak_schedule[idx][1] if idx >= 0 else "explain_open"

    def _nod_amount(self, t: float) -> float:
        idx = bisect.bisect_right(self._nod_starts, t) - 1
        if idx < 0:
            return 0.0
        dt = t - self.listener_nods[idx]
        if dt > 0.55:
            return 0.0
        return math.sin(math.pi * dt / 0.55)

    def _set_target_pose(self, t: float, pose_name: str) -> None:
        if pose_name not in self.poses:
            pose_name = "explain_open" if self.role == "doc" else "hip"
        if pose_name == self.target_pose_name:
            return
        self.start_l = list(self.cur_l)
        self.start_r = list(self.cur_r)
        self.target_pose_name = pose_name
        self.pose_start_t = t

    def _set_target_head(self, t: float, angle: float) -> None:
        angle = max(-7.0, min(7.0, angle))
        if abs(angle - self.head_target) < 0.2:
            return
        p = _ease_in_out_cubic((t - self.head_start_t) / self.head_dur)
        self.head_start = self.head_start + (self.head_target - self.head_start) * p
        self.head_target = angle
        self.head_start_t = t

    def sample(
        self,
        t: float,
        is_speaking: bool,
        emotion: str,
        gesture: str | None,
        mouth_shape: str,
        scene_t: float,
        scene_dur: float = 4.0,
        leg_swing: float = 0.0,
        walk_bob: float = 0.0,
        mode: str = "two_shot",
        is_board_bg: bool = False,
        lively_mode: bool = True,
    ) -> dict:
        active_emotion = emotion
        if is_speaking and emotion in ("facepalm", "shocked") and scene_t > 1.3:
            active_emotion = "excited" if emotion == "shocked" else "neutral"

        if gesture and gesture in self.poses and (scene_t < 1.3 or gesture not in ("facepalm", "hands_on_head")):
            desired_pose = gesture
        elif active_emotion == "shocked" and scene_t < 1.3:
            desired_pose = "hands_on_head"
        elif active_emotion == "facepalm" and scene_t < 1.3:
            desired_pose = "facepalm"
        elif active_emotion == "angry":
            desired_pose = "fist"
        elif active_emotion == "confused":
            desired_pose = "scratch_head"
        elif active_emotion in ("amazed", "excited") and is_speaking and scene_t < 1.2:
            desired_pose = "both_hands_open"
        elif is_speaking:
            desired_pose = self._get_speak_gesture(scene_t)
        else:
            desired_pose = "rest" if self.role == "doc" else "hip"

        self._set_target_pose(t, desired_pose)
        p_arm = _ease_in_out_cubic((t - self.pose_start_t) / self.pose_dur)
        tgt_l, tgt_r, ls, rs, tgt_front = self.poses[self.target_pose_name]
        self.cur_l = _lerp_vec(self.start_l, tgt_l, p_arm)
        self.cur_r = _lerp_vec(self.start_r, tgt_r, p_arm)
        front_arm = tgt_front if p_arm > 0.35 else False

        breath_scale = 1.0 + 0.011 * math.sin(t * 2.2 + self.breath_phase)

        sign = 1.0 if self.role == "doc" else -1.0
        target_head = 0.0
        if lively_mode:
            if active_emotion == "confused":
                target_head = 3.6 * sign + math.sin(t * 1.6 + self.sway_phase) * 0.7
            elif active_emotion == "laughing":
                target_head = math.sin(t * 7.0) * 1.8
            elif is_speaking:
                amp = 1.5 if active_emotion in ("excited", "amazed") else 1.0
                target_head = amp * (
                    math.sin(t * 2.6 + self.sway_phase) * 1.35
                    + math.sin(t * 5.3 + self.breath_phase) * 0.45
                )
            else:
                target_head = math.sin(t * 0.9 + self.sway_phase) * 0.7 + self._nod_amount(t) * 3.0
        target_head = max(-5.0, min(5.0, target_head))
        self.cur_head += (target_head - self.cur_head) * 0.14
        head_angle = self.cur_head

        target_body_y = math.sin(t * 2.2 + self.breath_phase) * 1.8 if lively_mode else 0.0
        self.cur_body_y += (target_body_y - self.cur_body_y) * 0.12
        body_y = self.cur_body_y
        scale_x, scale_y = 1.0, 1.0

        target_lean = math.sin(t * 1.1 + self.sway_phase) * 1.1
        if lively_mode:
            if active_emotion == "laughing":
                target_lean = -1.6 * sign + math.sin(t * 7.0) * 1.4
                scale_y = 1.0 + math.sin(t * 7.0) * 0.012
                scale_x = 1.0 - math.sin(t * 7.0) * 0.010
            elif active_emotion == "shocked" and scene_t < 0.7:
                pop = math.sin((scene_t / 0.7) * math.pi)
                target_lean = -2.8 * sign * pop
                scale_y = 1.0 + pop * 0.016
                scale_x = 1.0 - pop * 0.012
            elif active_emotion in ("excited", "amazed"):
                target_lean = 2.0 * sign + math.sin(t * 2.2) * 0.8
            elif is_speaking:
                target_lean = 1.2 * sign + math.sin(t * 1.8 + self.sway_phase) * 0.9

        if lively_mode:
            dt_pose = t - self.pose_start_t
            squash = 0.0
            if 0.0 <= dt_pose < 0.20:
                squash = math.sin(math.pi * dt_pose / 0.20)
            if is_speaking:
                nxt = bisect.bisect_right(self._speak_starts, scene_t)
                if nxt < len(self._speak_starts):
                    until = self._speak_starts[nxt] - scene_t
                    if 0.0 < until < 0.12:
                        squash = max(squash, math.sin(math.pi * (0.12 - until) / 0.12) * 0.7)
            scale_y *= 1.0 - 0.014 * squash
            scale_x *= 1.0 + 0.010 * squash
            body_y += 1.2 * squash

            open_mouth = is_speaking and mouth_shape in ("wide_open", "open", "round_o", "wide_e")
            if open_mouth and self._prev_mouth not in ("wide_open", "open", "round_o", "wide_e"):
                self.cur_pulse = 1.0
            self._prev_mouth = mouth_shape if is_speaking else "closed"
            self.cur_pulse *= 0.82
            if self.cur_pulse > 0.01:
                target_lean += 0.55 * sign * self.cur_pulse
                scale_y *= 1.0 + 0.008 * self.cur_pulse
                scale_x *= 1.0 + 0.006 * self.cur_pulse

        self.cur_lean += (target_lean - self.cur_lean) * 0.14
        body_lean = self.cur_lean

        if active_emotion == "confused":
            tgt_gx, tgt_gy = 3.0 * sign, -3.5
        elif mode == "solo_focus":
            tgt_gx = math.sin(t * 0.8) * 1.2
            tgt_gy = math.cos(t * 0.6) * 0.8
        elif is_board_bg:
            look_board = (int(scene_t / 2.2) % 2 == 0)
            tgt_gx = (4.8 if look_board else 2.0) * sign
            tgt_gy = -2.0 if look_board else 0.0
        else:
            glance_cam = (int(scene_t / 3.0) % 3 == 2) and is_speaking
            tgt_gx = 0.0 if glance_cam else (4.2 * sign)
            tgt_gy = 0.0

        self.cur_gaze_x += (tgt_gx - self.cur_gaze_x) * 0.16
        self.cur_gaze_y += (tgt_gy - self.cur_gaze_y) * 0.16
        sacc_x = sacc_y = 0.0
        if lively_mode:
            sidx = bisect.bisect_right(self._sacc_starts, t) - 1
            if sidx >= 0:
                _, sacc_x, sacc_y = self.saccades[sidx]
        self.cur_sacc_x += (sacc_x - self.cur_sacc_x) * 0.38
        self.cur_sacc_y += (sacc_y - self.cur_sacc_y) * 0.38
        gaze_x = self.cur_gaze_x + self.cur_sacc_x
        gaze_y = self.cur_gaze_y + self.cur_sacc_y

        return {
            "headAngle": head_angle,
            "breathScale": breath_scale,
            "emotion": active_emotion,
            "mouth": mouth_shape if is_speaking else "closed",
            "blinking": self._is_blinking(t),
            "lArm": self.cur_l,
            "rArm": self.cur_r,
            "lStyle": ls,
            "rStyle": rs,
            "frontArm": front_arm,
            "legSwing": leg_swing,
            "walkBob": walk_bob,
            "bodyY": body_y,
            "scaleX": scale_x,
            "scaleY": scale_y,
            "bodyLean": body_lean,
            "gazeX": gaze_x,
            "gazeY": gaze_y,
        }


def _build_caption_timeline(text: str, speak_start: float, speak_end: float, words_per_chunk: int = 4) -> list[dict]:
    """Build character-weighted word & chunk timings for crisp animated broadcast captions."""
    words = [w for w in text.split() if w]
    if not words or speak_end <= speak_start:
        return []
    weights = [max(2, len(re.sub(r"[^A-Za-z0-9]", "", w))) for w in words]
    total_w = sum(weights)
    dur = speak_end - speak_start
    word_spans: list[tuple[float, float, str]] = []
    cur = speak_start
    for w, wt in zip(words, weights):
        w_dur = dur * (wt / total_w)
        word_spans.append((cur, cur + w_dur, w))
        cur += w_dur

    chunks: list[dict] = []
    for i in range(0, len(word_spans), words_per_chunk):
        grp = word_spans[i : i + words_per_chunk]
        chunks.append({
            "start": grp[0][0],
            "end": grp[-1][1],
            "words": [g[2] for g in grp],
            "spans": [(g[0], g[1]) for g in grp],
        })
    return chunks


def _get_caption_at(chunks: list[dict], t: float) -> tuple[list[str], int]:
    for ch in chunks:
        if ch["start"] <= t <= ch["end"] + 0.08:
            active = 0
            for idx, (ws, we) in enumerate(ch["spans"]):
                if t >= ws:
                    active = idx
            return ch["words"], active
    return [], -1


def _safe_project_root(base_dir: Path, project_name: str) -> Path:
    """Resolve output/<project_name>, rejecting path traversal outside output/."""
    name = (project_name or "").strip()
    if not name or name in {".", ".."} or "/" in name or "\\" in name or Path(name).name != name:
        raise ValueError(f"Invalid project_name: {project_name!r}")
    output_root = (base_dir / "output").resolve()
    out_root = (output_root / name).resolve()
    if out_root.parent != output_root:
        raise ValueError(f"Invalid project_name: {project_name!r}")
    return out_root


def _clip_sort_key(path: Path) -> tuple[int, list[int], str]:
    """Deterministic clip order: title_card -> numeric clips (2 before 10, 100+) -> summary_card -> end_screen."""
    name = path.name.lower()
    if "title_card" in name:
        bucket = 0
    elif "summary_card" in name:
        bucket = 2
    elif "end_screen" in name:
        bucket = 3
    else:
        bucket = 1
    return (bucket, [int(n) for n in re.findall(r"\d+", path.stem)], path.name)


def _probe_duration(ffmpeg_exe: str, media_path: Path) -> float:
    """Get exact media duration in seconds using ffmpeg stderr parsing (no external ffprobe needed)."""
    try:
        proc = subprocess.run(
            [ffmpeg_exe, "-i", str(media_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            **silent_popen_kwargs(),
        )
    except OSError as exc:
        print(f"[Studio] WARNING: could not probe duration of {media_path} ({exc}); treating as 0s")
        return 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        print(f"[Studio] WARNING: could not probe duration of {media_path}; treating as 0s")
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _file_sig(path_str: str | None) -> list:
    s = (path_str or "").strip()
    if not s:
        return []
    p = Path(s)
    if not p.exists():
        return [s, "missing"]
    st = p.stat()
    return [str(p.resolve()), st.st_size, int(st.st_mtime)]


def _compute_clip_hash(
    clip_cfg: dict,
    *,
    voice_engine: str,
    voice_override: str | None,
    guest_id: str,
    line_boil: bool,
    director_instructions: str,
    show_nameplates: bool,
    show_captions: bool,
    show_chapter_bar: bool,
    ordered_chapters: list[str],
    lively_mode: bool,
    char_fx: dict | None,
) -> str:
    """Deterministic 16-char content hash for smart partial re-rendering."""
    payload = {
        "v": 2,
        "clip": clip_cfg,
        "voice_engine": voice_engine,
        "voice_override": voice_override or "",
        "guest_id": guest_id,
        "line_boil": bool(line_boil),
        "director_instructions": director_instructions or "",
        "show_nameplates": bool(show_nameplates),
        "show_captions": bool(show_captions),
        "show_chapter_bar": bool(show_chapter_bar),
        "ordered_chapters": ordered_chapters if show_chapter_bar else [],
        "lively_mode": bool(lively_mode),
        "char_fx": char_fx if isinstance(char_fx, dict) else {},
        "media_sig": _file_sig(clip_cfg.get("whiteboard_image") or clip_cfg.get("whiteboard_media")),
        "audio_sig": _file_sig(clip_cfg.get("custom_audio")),
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _write_clip_hash(out_file: Path, digest: str) -> None:
    try:
        out_file.with_name(out_file.name + ".hash").write_text(digest, encoding="utf-8")
    except OSError:
        pass


def _is_resumable_clip(path: Path, ffmpeg_exe: str) -> bool:
    """A clip is resumable only if it is non-trivial in size AND probeable."""
    return path.exists() and path.stat().st_size > 50_000 and _probe_duration(ffmpeg_exe, path) > 0.5


def _merge_project_clips_impl(
    base_dir: Path,
    project_name: str,
    include_overlays: bool = False,
    bg_music_enabled: bool = True,
    bg_music_path: str = "",
    bg_music_preset: str = "interstellar_organ",
    bg_music_volume: float = 0.18,
    smooth_transitions: bool = True,
) -> tuple[Path, bool]:
    """Internal merge returning (full_video_path, used_xfade)."""
    out_root = _safe_project_root(base_dir, project_name)
    clips_dir = out_root / "clips"
    temp_dir = out_root / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    mp4s = sorted(clips_dir.glob("clip_*.mp4"), key=_clip_sort_key)
    if not include_overlays:
        mp4s = [p for p in mp4s if "floating_overlay" not in p.name]
    if not mp4s:
        raise FileNotFoundError(f"No rendered non-overlay .mp4 clips found in {clips_dir}")

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    stitched_tmp = temp_dir / "stitched_raw.mp4"
    full_out = out_root / "full_video.mp4"

    used_xfade = False
    if smooth_transitions and 1 < len(mp4s) <= 10:
        try:
            fade_d = XFADE_DURATION
            durs = [_probe_duration(ffmpeg_exe, p) for p in mp4s]
            if all(d > fade_d + 0.35 for d in durs):
                inputs: list[str] = []
                for p in mp4s:
                    inputs += ["-i", str(p)]
                v_filters: list[str] = []
                a_filters: list[str] = []
                cur_v = "[0:v]"
                cur_a = "[0:a]"
                offset = durs[0] - fade_d
                for i in range(1, len(mp4s)):
                    v_out = f"[v{i}]" if i < len(mp4s) - 1 else "[vout]"
                    a_out = f"[a{i}]" if i < len(mp4s) - 1 else "[aout]"
                    v_filters.append(f"{cur_v}[{i}:v]xfade=transition=fade:duration={fade_d:.2f}:offset={max(0.0, offset):.3f}{v_out}")
                    a_filters.append(f"{cur_a}[{i}:a]acrossfade=d={fade_d:.2f}:c1=tri:c2=tri{a_out}")
                    cur_v, cur_a = v_out, a_out
                    offset += durs[i] - fade_d
                fc = ";".join(v_filters + a_filters)
                cmd = [
                    ffmpeg_exe, "-y", *inputs,
                    "-filter_complex", fc,
                    "-map", "[vout]", "-map", "[aout]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "superfast",
                    "-threads", "2", "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
                    "-c:a", "aac", "-b:a", "192k",
                    str(stitched_tmp),
                ]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
                used_xfade = True
        except Exception as exc:
            print(f"[Studio] Crossfade fallback to fast concat ({exc})")

    if not used_xfade:
        concat_txt = temp_dir / "concat_list.txt"
        concat_txt.write_text(
            "\n".join(
                "file '" + p.resolve().as_posix().replace("'", "'\\''") + "'"
                for p in mp4s
            ),
            encoding="utf-8",
        )
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(stitched_tmp)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **silent_popen_kwargs(),
        )

    music_file: Path | None = None
    if bg_music_enabled:
        if bg_music_path and Path(bg_music_path).exists():
            music_file = Path(bg_music_path)
        else:
            music_file = get_builtin_music_path(base_dir / "assets" / "music", preset=bg_music_preset)

    if music_file and music_file.exists():
        vol = max(0.02, min(0.80, float(bg_music_volume)))
        fc_music = (
            f"[1:a]volume={vol:.3f}[bgm_raw];"
            f"[0:a]asplit=2[voice_main][voice_sc];"
            f"[bgm_raw][voice_sc]sidechaincompress=threshold=0.02:ratio=5:attack=40:release=380[bgm_ducked];"
            f"[voice_main][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[a_final]"
        )
        cmd_mix = [
            ffmpeg_exe, "-y",
            "-i", str(stitched_tmp),
            "-stream_loop", "-1", "-i", str(music_file),
            "-filter_complex", fc_music,
            "-map", "0:v", "-map", "[a_final]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(full_out),
        ]
        subprocess.run(cmd_mix, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
        stitched_tmp.unlink(missing_ok=True)
    else:
        if full_out.exists():
            full_out.unlink()
        stitched_tmp.replace(full_out)

    print(f"[Studio] Merged {len(mp4s)} clips into {full_out} (xfade={used_xfade}, music={bool(music_file)})")
    return full_out, used_xfade


def merge_project_clips(
    base_dir: Path,
    project_name: str,
    include_overlays: bool = False,
    bg_music_enabled: bool = True,
    bg_music_path: str = "",
    bg_music_preset: str = "interstellar_organ",
    bg_music_volume: float = 0.18,
    smooth_transitions: bool = True,
) -> Path:
    """1-Click Merge: stitches all rendered .mp4 clips into output/<project_name>/full_video.mp4."""
    full_out, _ = _merge_project_clips_impl(
        base_dir=base_dir,
        project_name=project_name,
        include_overlays=include_overlays,
        bg_music_enabled=bg_music_enabled,
        bg_music_path=bg_music_path,
        bg_music_preset=bg_music_preset,
        bg_music_volume=bg_music_volume,
        smooth_transitions=smooth_transitions,
    )
    return full_out


def _parse_chart_data(raw: str | None) -> list[dict]:
    """Parse 'Earth: 11.2 km/s | Sun: 618 km/s | Neutron Star: 150000 km/s' into chart items."""
    text = (raw or "").strip()
    if not text:
        return []
    items: list[dict] = []
    for part in text.split("|"):
        part = part.strip()
        if ":" not in part:
            continue
        label, rhs = part.split(":", 1)
        label = label.strip()
        rhs = rhs.strip()
        if not label or not rhs:
            continue
        m = re.search(r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)", rhs)
        val = float(m.group(1).replace(",", "")) if m else 1.0
        items.append({"label": label, "value": val, "display": rhs})
    return items


def _build_summary_items(clips: list[dict]) -> list[str]:
    """Extract 3-4 concise university-level equations/key takeaways from the storyboard for the closing recap card."""
    items: list[str] = []
    seen: set[str] = set()
    for c in clips:
        wb = (c.get("whiteboard_text") or "").strip()
        if wb:
            for ln in wb.splitlines():
                ln = ln.strip().lstrip("-• ").strip()
                if not ln:
                    continue
                if ("$$" in ln or "$" in ln or "[[" in ln) and ln.lower() not in seen:
                    seen.add(ln.lower())
                    items.append(ln)
                    if len(items) >= 4:
                        return items
    if not items:
        for c in clips:
            ch = (c.get("chapter") or "").strip()
            txt = _strip_stage_directions(c.get("text") or "")
            if txt:
                snippet = " ".join(txt.split()[:14]).rstrip(".,;:") + "..."
                entry = f"[[{ch}]] — {snippet}" if ch else snippet
                if entry.lower() not in seen:
                    seen.add(entry.lower())
                    items.append(entry)
                    if len(items) >= 4:
                        break
    return items[:4]


def _render_summary_card_clip(
    page,
    ffmpeg_exe: str,
    sfx_dir: Path,
    temp_dir: Path,
    out_file: Path,
    title_text: str,
    summary_items: list[str],
    duration: float = 3.8,
) -> Path:
    """Render a closing University Concept & Equations Recap Card."""
    n_samples = int(44100 * duration)
    wav_sil = temp_dir / "summary_card_audio.wav"
    with _wave.open(str(wav_sil), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes((np.zeros(n_samples, dtype=np.int16)).tobytes())

    layers = [AudioFileClip(str(wav_sil))]
    open_clips = list(layers)
    spark = _find_audio(sfx_dir, "sparkle")
    if spark:
        sc = AudioFileClip(str(spark)).volumex(0.55)
        open_clips.append(sc)
        layers.append(sc.set_start(0.15))

    wav_mix = temp_dir / "clip_9998_summary_mix.wav"
    CompositeAudioClip(layers).set_duration(duration).write_audiofile(str(wav_mix), fps=44100, logger=None)
    for oc in open_clips:
        oc.close()

    total_frames = int(math.ceil(duration * FPS))
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
        "-i", str(wav_mix),
        "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
        "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(out_file),
    ]
    err_log_path = temp_dir / "ffmpeg_summary_err.log"
    with open(err_log_path, "wb") as err_f:
        proc = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_f,
            **silent_popen_kwargs(),
        )
        _ffmpeg_done = False
        try:
            for f_idx in range(total_frames):
                t = f_idx / FPS
                payload = {
                    "t": t,
                    "duration": duration,
                    "mode": "summary_card",
                    "title_text": title_text.upper(),
                    "summary_items": summary_items,
                }
                page.evaluate("window.applyFrame", payload)
                try:
                    proc.stdin.write(page.screenshot(type="jpeg", quality=85))
                except BrokenPipeError:
                    break
            _ffmpeg_done = True
        finally:
            if proc.stdin:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            if _ffmpeg_done:
                proc.wait()
            elif proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode != 0:
        err_tail = err_log_path.read_text(encoding="utf-8", errors="replace").strip()[-300:]
        raise RuntimeError(f"ffmpeg failed on summary card clip: {err_tail}")
    return out_file


def _render_end_screen_clip(
    page,
    ffmpeg_exe: str,
    sfx_dir: Path,
    temp_dir: Path,
    out_file: Path,
    hook_text: str,
    duration: float = 6.5,
) -> Path:
    """Render a YouTube End Screen Outro with 16:9 next-video slots."""
    n_samples = int(44100 * duration)
    wav_sil = temp_dir / "end_screen_audio.wav"
    with _wave.open(str(wav_sil), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes((np.zeros(n_samples, dtype=np.int16)).tobytes())

    layers = [AudioFileClip(str(wav_sil))]
    open_clips = list(layers)
    whoosh = _find_audio(sfx_dir, "whoosh")
    if whoosh:
        wc = AudioFileClip(str(whoosh)).volumex(0.55)
        open_clips.append(wc)
        layers.append(wc.set_start(0.1))

    wav_mix = temp_dir / "clip_9999_end_screen_mix.wav"
    CompositeAudioClip(layers).set_duration(duration).write_audiofile(str(wav_mix), fps=44100, logger=None)
    for oc in open_clips:
        oc.close()

    total_frames = int(math.ceil(duration * FPS))
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
        "-i", str(wav_mix),
        "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
        "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(out_file),
    ]
    err_log_path = temp_dir / "ffmpeg_end_screen_err.log"
    with open(err_log_path, "wb") as err_f:
        proc = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_f,
            **silent_popen_kwargs(),
        )
        _ffmpeg_done = False
        try:
            for f_idx in range(total_frames):
                t = f_idx / FPS
                payload = {
                    "t": t,
                    "duration": duration,
                    "mode": "end_screen",
                    "end_screen_hook": hook_text or "WAIT... WHAT HAPPENS NEXT IN THE COSMOS?",
                }
                page.evaluate("window.applyFrame", payload)
                try:
                    proc.stdin.write(page.screenshot(type="jpeg", quality=85))
                except BrokenPipeError:
                    break
            _ffmpeg_done = True
        finally:
            if proc.stdin:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            if _ffmpeg_done:
                proc.wait()
            elif proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode != 0:
        err_tail = err_log_path.read_text(encoding="utf-8", errors="replace").strip()[-300:]
        raise RuntimeError(f"ffmpeg failed on end screen clip: {err_tail}")
    return out_file


def _render_title_card_clip(
    page,
    ffmpeg_exe: str,
    sfx_dir: Path,
    temp_dir: Path,
    out_file: Path,
    title_text: str,
    subtitle_text: str,
    duration: float = 2.6,
    card_mode: str = "title_card",
    badge_text: str = "ASTROLAB DOCUMENTARIES",
) -> Path:
    """Render an animated cosmic documentary title/chapter card clip."""
    n_samples = int(44100 * duration)
    wav_intro = temp_dir / f"{out_file.stem}_audio.wav"
    with _wave.open(str(wav_intro), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes((np.zeros(n_samples, dtype=np.int16)).tobytes())

    layers = [AudioFileClip(str(wav_intro))]
    open_clips = list(layers)
    boom = _find_audio(sfx_dir, "whoosh" if card_mode == "chapter_card" else "cosmic_boom")
    if boom:
        bc = AudioFileClip(str(boom)).volumex(0.60)
        open_clips.append(bc)
        layers.append(bc.set_start(0.08))
    if card_mode != "chapter_card":
        spark = _find_audio(sfx_dir, "sparkle")
        if spark:
            sc = AudioFileClip(str(spark)).volumex(0.55)
            open_clips.append(sc)
            layers.append(sc.set_start(0.45))

    wav_mix = temp_dir / f"{out_file.stem}_mix.wav"
    CompositeAudioClip(layers).set_duration(duration).write_audiofile(str(wav_mix), fps=44100, logger=None)
    for oc in open_clips:
        oc.close()

    total_frames = int(math.ceil(duration * FPS))
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
        "-i", str(wav_mix),
        "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
        "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(out_file),
    ]
    err_log_path = temp_dir / f"ffmpeg_{out_file.stem}_err.log"
    with open(err_log_path, "wb") as err_f:
        proc = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_f,
            **silent_popen_kwargs(),
        )
        _ffmpeg_done = False
        try:
            for f_idx in range(total_frames):
                t = f_idx / FPS
                payload = {
                    "t": t,
                    "duration": duration,
                    "mode": card_mode,
                    "title_badge": badge_text,
                    "title_text": title_text.upper(),
                    "title_subtitle": subtitle_text,
                }
                page.evaluate("window.applyFrame", payload)
                try:
                    proc.stdin.write(page.screenshot(type="jpeg", quality=85))
                except BrokenPipeError:
                    break
            _ffmpeg_done = True
        finally:
            if proc.stdin:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            if _ffmpeg_done:
                proc.wait()
            elif proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode != 0:
        err_tail = err_log_path.read_text(encoding="utf-8", errors="replace").strip()[-300:]
        raise RuntimeError(f"ffmpeg failed on {out_file.name}: {err_tail}")
    return out_file


def render_project_clips(
    base_dir: Path,
    project_name: str,
    clips: list[dict],
    clip_indices: list[int] | None = None,
    export_mode: str = "separate",  # "separate", "full_only", "both"
    voice_engine: str = "gemini_tts",  # "gemini_tts", "kokoro", "edge_tts"
    voice_overrides: dict[str, str] | None = None,
    line_boil: bool = False,
    director_instructions: str = "",
    default_guest: str = "dr_nova",
    lock_episode_guest: bool = True,
    show_nameplates: bool = False,
    show_captions: bool = True,
    show_chapter_bar: bool = True,
    include_title_card: bool = False,
    include_summary_card: bool = False,
    include_end_screen: bool = False,
    end_screen_hook: str = "",
    episode_title: str = "",
    episode_subtitle: str = "University Astrophysics Documentary",
    bg_music_enabled: bool = True,
    bg_music_path: str = "",
    bg_music_preset: str = "interstellar_organ",
    bg_music_volume: float = 0.18,
    smooth_transitions: bool = True,
    lively_mode: bool = True,
    resume_existing: bool = False,
    smart_cache: bool = True,
    export_shorts_9x16: bool = False,
    char_fx: dict | None = None,
    bg_theme: str = "cosmic",
    progress_cb: Callable[[float, str], None] | None = None,
) -> list[Path]:
    """Render selected (or all) clips in V7 AstroLab Studio."""
    theme = normalize_theme(bg_theme)
    assets_dir = base_dir / "assets"
    sfx_dir = assets_dir / "sfx"
    generate_default_sfx(sfx_dir)

    out_root = _safe_project_root(base_dir, project_name)
    clips_dir = out_root / "clips"
    temp_dir = out_root / "temp"
    clips_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    stage_html = build_stage_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(stage_html)
        stage_path = Path(tf.name)

    indices = clip_indices if clip_indices is not None else list(range(len(clips)))
    is_full_render = (clip_indices is None) or (len(indices) == len(clips))

    use_cache = bool(resume_existing or smart_cache)
    if not use_cache:
        if is_full_render:
            for old_clip in list(clips_dir.glob("clip_*.mp4")) + list(clips_dir.glob("clip_*.webm")) + list(clips_dir.glob("clip_*.hash")):
                old_clip.unlink(missing_ok=True)
        else:
            for idx in indices:
                for old_clip in list(clips_dir.glob(f"clip_{idx + 1:02d}_*.mp4")) + list(clips_dir.glob(f"clip_{idx + 1:02d}_*.webm")) + list(clips_dir.glob(f"clip_{idx + 1:02d}_*.hash")):
                    old_clip.unlink(missing_ok=True)
    elif is_full_render:
        # Remove trailing clips if the episode became shorter, and optional cards if disabled.
        for old_clip in list(clips_dir.glob("clip_*.mp4")) + list(clips_dir.glob("clip_*.webm")):
            nm = old_clip.name.lower()
            if "title_card" in nm:
                if not include_title_card:
                    old_clip.unlink(missing_ok=True)
                continue
            if "summary_card" in nm:
                if not include_summary_card or "clip_99_summary" in nm:
                    old_clip.unlink(missing_ok=True)
                continue
            if "end_screen" in nm:
                if not include_end_screen or "clip_99b_end" in nm:
                    old_clip.unlink(missing_ok=True)
                continue
            m_num = re.match(r"clip_(\d+)_", old_clip.name)
            if m_num and int(m_num.group(1)) > len(clips):
                old_clip.unlink(missing_ok=True)
                old_clip.with_name(old_clip.name + ".hash").unlink(missing_ok=True)

    ordered_chapters: list[str] = []
    for c in clips:
        ch = (c.get("chapter") or "").strip()
        if ch and ch not in ordered_chapters:
            ordered_chapters.append(ch)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    rendered_paths: list[Path] = []
    all_clip_durs: dict[int, float] = {}
    actual_title_card_dur = 0.0

    # Step 1: Pre-generate TTS, Rhubarb cues, mixed WAVs, and optional board video frames BEFORE sync_playwright
    prepared: list[dict] = []
    ep_guest = normalize_guest_id(default_guest, fallback="dr_nova")
    for step_i, idx in enumerate(indices):
        clip_cfg = clips[idx]
        mode = (clip_cfg.get("mode") or "two_shot")
        speaker = (clip_cfg.get("speaker") or "doc")
        text = _strip_stage_directions((clip_cfg.get("text") or "").strip())
        overlay_fmt = (clip_cfg.get("overlay_format") or "green_screen")
        is_transparent = (mode == "floating_overlay" and overlay_fmt == "transparent")
        ext = "webm" if is_transparent else "mp4"
        out_file = clips_dir / f"clip_{idx + 1:02d}_{mode}.{ext}"

        clip_guest = ep_guest if lock_episode_guest else normalize_guest_id(clip_cfg.get("guest"), fallback=ep_guest)
        if speaker == "friend" and not lock_episode_guest and clip_guest != ep_guest:
            spk_voice_override = (clip_cfg.get("guest_voice") or "").strip() or None
        else:
            spk_voice_override = (voice_overrides or {}).get(speaker)

        clip_hash = _compute_clip_hash(
            clip_cfg,
            voice_engine=voice_engine,
            voice_override=spk_voice_override,
            guest_id=clip_guest,
            line_boil=line_boil,
            director_instructions=clip_cfg.get("director_instructions") or director_instructions,
            show_nameplates=show_nameplates,
            show_captions=show_captions,
            show_chapter_bar=show_chapter_bar,
            ordered_chapters=ordered_chapters,
            lively_mode=lively_mode,
            char_fx=char_fx,
        )
        hash_file = out_file.with_name(out_file.name + ".hash")

        # Smart cache / Resume: reuse clip only if valid AND content hash matches (or legacy resume)
        if use_cache and _is_resumable_clip(out_file, ffmpeg_exe):
            saved_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.is_file() else ""
            hash_matches = (saved_hash == clip_hash) or (resume_existing and not saved_hash)
            if hash_matches:
                # Remove any stale sibling with a different mode for this same clip index
                for sib in list(clips_dir.glob(f"clip_{idx + 1:02d}_*.mp4")) + list(clips_dir.glob(f"clip_{idx + 1:02d}_*.webm")):
                    if sib != out_file:
                        sib.unlink(missing_ok=True)
                rendered_paths.append(out_file)
                if not is_transparent and mode != "floating_overlay":
                    all_clip_durs[idx] = _probe_duration(ffmpeg_exe, out_file)
                if progress_cb:
                    progress_cb(0.05 * ((step_i + 1) / max(1, len(indices))), f"Clip {idx + 1}/{len(clips)}: Unchanged — cached!")
                continue
        # Content changed or cache disabled: clear stale files for this clip index before re-rendering
        for sib in list(clips_dir.glob(f"clip_{idx + 1:02d}_*.mp4")) + list(clips_dir.glob(f"clip_{idx + 1:02d}_*.webm")):
            sib.unlink(missing_ok=True)

        if mode == "chapter_card":
            all_clip_durs[idx] = 1.8
            prepared.append({
                "idx": idx,
                "cfg": clip_cfg,
                "mode": mode,
                "speaker": speaker,
                "guest_id": clip_guest,
                "overlay_fmt": overlay_fmt,
                "is_transparent": False,
                "out_file": out_file,
            "clip_hash": clip_hash,
                "duration": 1.8,
                "cues": [],
                "wav_mix": None,
                "media_path": None,
                "video_frames": [],
                "reveal_delay": 0.0,
            })
            continue

        if progress_cb:
            progress_cb(0.05 * (step_i / max(1, len(indices))), f"Clip {idx + 1}/{len(clips)}: Voice ({voice_engine}) & Rhubarb...")

        active_emotion = clip_cfg.get("doc_emotion", "neutral") if speaker == "doc" else clip_cfg.get("friend_emotion", "neutral")
        if speaker == "friend" and not lock_episode_guest and clip_guest != ep_guest:
            spk_voice_override = (clip_cfg.get("guest_voice") or "").strip() or None
        else:
            spk_voice_override = (voice_overrides or {}).get(speaker)

        mastered_wav = synthesize_voice(
            text=text,
            speaker=speaker,
            emotion=active_emotion,
            engine=voice_engine,
            base_dir=base_dir,
            custom_audio=clip_cfg.get("custom_audio"),
            voice_override=spk_voice_override,
            guest_id=clip_guest if speaker == "friend" else None,
        )

        raw_audio = AudioFileClip(str(mastered_wav))
        trimmed = _trim_clip(raw_audio)
        duration = trimmed.duration + 0.25

        if mode == "whiteboard_sketch":
            cues = []
        else:
            raw_cues = analyze_phonemes(mastered_wav, text, base_dir, fps=FPS)
            cues = smooth_phoneme_cues(raw_cues, min_hold_sec=2.0 / FPS)

        media_str = (clip_cfg.get("whiteboard_image") or clip_cfg.get("whiteboard_media") or "").strip()
        media_path = Path(media_str) if media_str and Path(media_str).exists() else None
        video_frames: list[Path] = []
        if media_path and media_path.suffix.lower() in VIDEO_EXTENSIONS:
            if progress_cb:
                progress_cb(0.06, f"Clip {idx + 1}: Extracting whiteboard video frames...")
            video_frames = _extract_video_frames(media_path, temp_dir / f"wb_frames_{idx + 1:02d}", fps=FPS)

        reveal_delay = float(clip_cfg.get("board_reveal_delay", 0.0) or 0.0)

        audio_layers = [trimmed.set_start(0.10)]
        open_clips = [raw_audio]
        sfx_path = _find_audio(sfx_dir, clip_cfg.get("sfx"))
        if sfx_path:
            sc = AudioFileClip(str(sfx_path)).volumex(0.55)
            open_clips.append(sc)
            audio_layers.append(sc.set_start(0.05))
        if clip_cfg.get("camera") == "zoom_to_board" and reveal_delay > 0.05:
            pop_sfx = _find_audio(sfx_dir, "pop")
            if pop_sfx:
                psc = AudioFileClip(str(pop_sfx)).volumex(0.50)
                open_clips.append(psc)
                audio_layers.append(psc.set_start(reveal_delay))

        wav_mix = temp_dir / f"clip_{idx + 1:02d}_mix.wav"
        CompositeAudioClip(audio_layers).set_duration(duration).write_audiofile(
            str(wav_mix), fps=44100, logger=None
        )
        for oc in open_clips:
            oc.close()

        if mode != "floating_overlay":
            all_clip_durs[idx] = float(duration)

        prepared.append({
            "idx": idx,
            "cfg": clip_cfg,
            "mode": mode,
            "speaker": speaker,
            "guest_id": clip_guest,
            "overlay_fmt": overlay_fmt,
            "is_transparent": is_transparent,
            "out_file": out_file,
            "clip_hash": clip_hash,
            "duration": duration,
            "cues": cues,
            "wav_mix": wav_mix,
            "media_path": media_path,
            "video_frames": video_frames,
            "reveal_delay": reveal_delay,
        })

    # Step 2: Render frames
    needs_browser = (
        include_title_card
        or include_summary_card
        or include_end_screen
        or any(prep["mode"] != "whiteboard_sketch" for prep in prepared)
    )
    chromium_args = [
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--disable-gpu-sandbox",
        "--no-sandbox",
        "--renderer-process-limit=1",
    ]
    try:
        browser = None
        page = None
        pw_cm = sync_playwright() if needs_browser else None
        p = None

        # Cinematic photo background currently injected into the stage page.
        # One image at a time, swapped only when a clip's background changes.
        stage_bg_state: dict = {"name": None, "theme": None}

        def _open_browser():
            nonlocal browser, page
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass
                browser = None
                page = None
                gc.collect()
            browser = p.chromium.launch(headless=True, args=chromium_args)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            page.goto(stage_path.resolve().as_uri())
            page.wait_for_timeout(150)
            stage_bg_state["name"] = None  # fresh page: no photo injected yet
            stage_bg_state["theme"] = None

        def _ensure_stage_background(bg_name: str) -> None:
            """Inject this clip's photographic background into the stage page
            (base64 data URI, decoded before the first frame is captured).
            A missing photo injects "" and the stage uses its SVG fallback."""
            if page is None or (stage_bg_state["name"] == bg_name and stage_bg_state["theme"] == theme):
                return
            page.evaluate(
                "([uri, name, th]) => window.setBackgroundImage(uri, name, th)",
                [background_image_uri(bg_name, theme), bg_name, theme],
            )
            stage_bg_state["name"] = bg_name
            stage_bg_state["theme"] = theme

        if pw_cm is not None:
            p = pw_cm.__enter__()
            _open_browser()

        try:
            # Optional Documentary Episode Title Card Opener (clip_00_title_card.mp4)
            if include_title_card and page is not None:
                tc_title = (episode_title or project_name.replace("_", " ")).strip() or "EXPLORING THE COSMOS"
                tc_out = clips_dir / "clip_00_title_card.mp4"
                if resume_existing and _is_resumable_clip(tc_out, ffmpeg_exe):
                    rendered_paths.append(tc_out)
                    actual_title_card_dur = _probe_duration(ffmpeg_exe, tc_out) or 2.6
                else:
                    if progress_cb:
                        progress_cb(0.08, f"Rendering Documentary Title Card ({tc_title})...")
                    _render_title_card_clip(
                        page=page,
                        ffmpeg_exe=ffmpeg_exe,
                        sfx_dir=sfx_dir,
                        temp_dir=temp_dir,
                        out_file=tc_out,
                        title_text=tc_title,
                        subtitle_text=episode_subtitle or "Astrophysics & Astronomy Explained",
                    )
                    rendered_paths.append(tc_out)
                    actual_title_card_dur = _probe_duration(ffmpeg_exe, tc_out) or 2.6
                    print(f"[Studio] Rendered title card {tc_out}")

            clips_since_recycle = 0
            total_to_render = max(1, len(prepared))
            for step_i, prep in enumerate(prepared):
                if needs_browser and prep["mode"] != "whiteboard_sketch" and clips_since_recycle >= 3:
                    if progress_cb:
                        progress_cb(step_i / total_to_render, "Refreshing Chromium memory for stability...")
                    _open_browser()
                    clips_since_recycle = 0
                clips_since_recycle += 1

                idx = prep["idx"]
                clip_cfg = prep["cfg"]
                mode = prep["mode"]
                speaker = prep["speaker"]
                guest_id = prep["guest_id"]
                guest_info = get_guest_info(guest_id)
                clip_show_np = bool(show_nameplates and (True if clip_cfg.get("show_nameplate") is None else clip_cfg.get("show_nameplate")))
                np_profile = HOST_PROFILE if speaker == "doc" else guest_info
                overlay_fmt = prep["overlay_fmt"]
                is_transparent = prep["is_transparent"]
                out_file = prep["out_file"]
                duration = prep["duration"]
                cues = prep["cues"]
                wav_mix = prep["wav_mix"]
                media_path = prep["media_path"]
                video_frames = prep["video_frames"]
                reveal_delay = prep["reveal_delay"]

                if mode == "chapter_card" and page is not None:
                    ch_title = (clip_cfg.get("chapter") or clip_cfg.get("text") or f"SECTION {idx + 1}").strip()
                    ch_sub = (clip_cfg.get("whiteboard_text") or "").replace("\n", " • ").strip()
                    _render_title_card_clip(
                        page=page,
                        ffmpeg_exe=ffmpeg_exe,
                        sfx_dir=sfx_dir,
                        temp_dir=temp_dir,
                        out_file=out_file,
                        title_text=ch_title,
                        subtitle_text=ch_sub,
                        duration=1.8,
                        card_mode="chapter_card",
                        badge_text="CHAPTER",
                    )
                    all_clip_durs[idx] = _probe_duration(ffmpeg_exe, out_file) or 1.8
                    _write_clip_hash(out_file, prep["clip_hash"])
                    rendered_paths.append(out_file)
                    print(f"[Studio] Rendered chapter card {out_file}")
                    continue

                if mode == "whiteboard_sketch":
                    sketch_cache_dir = out_root / "assets" / "sketches"
                    _, resolved_img = render_whiteboard_sketch(
                        image_path=media_path,
                        audio_wav_path=wav_mix,
                        output_mp4=out_file,
                        duration_sec=duration,
                        fps=FPS,
                        sketch_style=clip_cfg.get("sketch_style", "diagram"),
                        show_hand=bool(clip_cfg.get("show_hand", True)),
                        reveal_color=bool(clip_cfg.get("reveal_color", True)),
                        whiteboard_text=clip_cfg.get("whiteboard_text", ""),
                        spoken_text=clip_cfg.get("text", ""),
                        director_instructions=clip_cfg.get("director_instructions") or director_instructions,
                        cache_dir=sketch_cache_dir,
                        base_dir=base_dir,
                        progress_cb=(
                            (lambda p, m: progress_cb((step_i + p) / total_to_render, m))
                            if progress_cb
                            else None
                        ),
                    )
                    if resolved_img is not None and not (clip_cfg.get("whiteboard_image") or "").strip():
                        clip_cfg["whiteboard_image"] = str(resolved_img)
                    all_clip_durs[idx] = _probe_duration(ffmpeg_exe, out_file) or float(duration)
                    _write_clip_hash(out_file, prep["clip_hash"])
                    rendered_paths.append(out_file)
                    print(f"[Studio] Rendered sketch {out_file}")
                    continue

                total_frames = int(math.ceil(duration * FPS))
                doc_track = LivePuppetTrack("doc", seed=101 + idx)
                friend_track = LivePuppetTrack("friend", seed=202 + idx)

                if is_transparent:
                    ffmpeg_cmd = [
                        ffmpeg_exe, "-y",
                        "-f", "image2pipe", "-vcodec", "png", "-framerate", str(FPS), "-i", "-",
                        "-i", str(wav_mix),
                        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "2M",
                        "-c:a", "libopus", "-shortest", str(out_file),
                    ]
                else:
                    ffmpeg_cmd = [
                        ffmpeg_exe, "-y",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-i", str(wav_mix),
                        "-c:v", "libx264", "-preset", "superfast", "-threads", "2",
                        "-x264-params", "rc-lookahead=4:bframes=0", "-crf", "19",
                        "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(out_file),
                    ]

                err_log_path = temp_dir / f"ffmpeg_clip_{idx + 1:02d}_err.log"
                err_f = open(err_log_path, "wb")
                proc = subprocess.Popen(
                    ffmpeg_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=err_f,
                    **silent_popen_kwargs(),
                )
                bg = normalize_background(clip_cfg.get("background"), mode)
                is_board_bg = bg in ("astro_whiteboard", "star_map_board", "physics_chalkboard")
                if mode != "floating_overlay":
                    _ensure_stage_background(bg)

                raw_wb_text = (clip_cfg.get("whiteboard_text") or clip_cfg.get("key_fact") or "").strip()
                if is_board_bg and not raw_wb_text and not media_path:
                    words = _strip_stage_directions(clip_cfg.get("text") or "").split()
                    if words:
                        title = " ".join(words[:4]).upper()
                        body = " ".join(words[4:14])
                        raw_wb_text = f"[[{title}]]\n{body}" if body else f"[[{title}]]"

                clean_spoken = _strip_stage_directions(clip_cfg.get("text") or "")
                caption_chunks = (
                    _build_caption_timeline(clean_spoken, 0.10, max(0.35, duration - 0.15))
                    if show_captions and not is_transparent
                    else []
                )
                prop_icon = (clip_cfg.get("prop_icon") or "").strip()
                active_chapter = (clip_cfg.get("chapter") or "").strip()
                citation_txt = (clip_cfg.get("citation") or "").strip()
                chart_items = _parse_chart_data(clip_cfg.get("chart_data"))
                board_sim = (clip_cfg.get("board_sim") or "").strip()

                _ffmpeg_done = False
                try:
                    for f_idx in range(total_frames):
                        t = f_idx / FPS
                        rel_t = max(0.0, t - 0.10)
                        speaking_now = 0.10 <= t < (duration - 0.15)
                        mouth_shape = get_mouth_shape_at(cues, rel_t) if speaking_now else "closed"
                        cap_words, cap_active_idx = _get_caption_at(caption_chunks, t) if caption_chunks else ([], -1)

                        doc_em = clip_cfg.get("doc_emotion", "neutral")
                        fr_em = clip_cfg.get("friend_emotion", "neutral")
                        fx_cfg = char_fx if isinstance(char_fx, dict) else {}
                        if fx_cfg.get("listener_react", True) and t > 0.65:
                            if speaker == "friend" and doc_em == "neutral":
                                if fr_em in ("amazed", "shocked"):
                                    doc_em = "amazed"
                                elif fr_em in ("laughing", "playful", "excited"):
                                    doc_em = "playful"
                            elif speaker == "doc" and fr_em == "neutral":
                                if doc_em in ("amazed", "shocked"):
                                    fr_em = "amazed"
                                elif doc_em in ("laughing", "playful", "excited"):
                                    fr_em = "playful"
                        doc_arm = clip_cfg.get("doc_arm") or clip_cfg.get("doc_gesture")
                        fr_arm = clip_cfg.get("friend_arm") or clip_cfg.get("friend_gesture")
                        wb_text = raw_wb_text

                        board_revealed = t >= reveal_delay
                        reveal_progress = min(1.0, max(0.0, (t - reveal_delay) / max(0.6, duration - reveal_delay)))
                        wb_media_uri = ""
                        if board_revealed:
                            if video_frames:
                                vf_idx = min(len(video_frames) - 1, int((t - reveal_delay) * FPS))
                                wb_media_uri = video_frames[vf_idx].resolve().as_uri()
                            elif media_path and media_path.suffix.lower() not in VIDEO_EXTENSIONS:
                                wb_media_uri = media_path.resolve().as_uri()

                        move_action = clip_cfg.get("move_action", "none")
                        doc_dx, fr_dx = 0.0, 0.0
                        doc_leg, fr_leg = 0.0, 0.0
                        doc_bob, fr_bob = 0.0, 0.0
                        if move_action == "walk_to_board":
                            walk_dur = 1.3
                            wp = _ease_in_out_cubic(t / walk_dur)
                            walking = t < walk_dur
                            swing = math.sin(t * 11.5) * 17.0 if walking else 0.0
                            bob = -abs(math.sin(t * 11.5)) * 7.0 if walking else 0.0
                            if speaker == "doc":
                                doc_dx, doc_leg, doc_bob = 155.0 * wp, swing, bob
                                if not walking and not doc_arm:
                                    doc_arm = "point_friend"
                            else:
                                fr_dx, fr_leg, fr_bob = -155.0 * wp, swing, bob
                                if not walking and not fr_arm:
                                    fr_arm = "point_friend"
                        elif move_action in ("step_forward", "step_back"):
                            step_dur = 0.7
                            sp = _ease_in_out_cubic(t / step_dur)
                            stepping = t < step_dur
                            swing = math.sin(t * 10.0) * 14.0 if stepping else 0.0
                            dist = 75.0 if move_action == "step_forward" else -75.0
                            if speaker == "doc":
                                doc_dx, doc_leg = dist * sp, swing
                            else:
                                fr_dx, fr_leg = -dist * sp, swing

                        cam = clip_cfg.get("camera") or ("none" if (is_board_bg or mode == "whiteboard_ref") else ("auto_speaker_focus" if mode == "two_shot" else "none"))
                        cam_zoom = 1.0
                        cam_ox, cam_oy = WIDTH * 0.5, HEIGHT * 0.5
                        cam_shake_x, cam_shake_y = 0.0, 0.0
                        if is_board_bg or mode == "whiteboard_ref":
                            cam_zoom = 1.0
                        elif cam == "dramatic_punch_in" and mode != "floating_overlay":
                            zp = _ease_in_out_cubic(t / 0.40)
                            cam_zoom = 1.0 + 0.22 * zp
                            if mode == "solo_focus":
                                cam_ox, cam_oy = 960.0, 480.0
                            elif bg == "observatory_lounge":
                                cam_ox, cam_oy = (735.0 if speaker == "doc" else 1185.0), 495.0
                            else:
                                cam_ox, cam_oy = (580.0 if speaker == "doc" else 1340.0), 495.0
                        elif cam == "slow_zoom_in" and mode != "floating_overlay":
                            cam_zoom = 1.0 + 0.06 * _ease_in_out_cubic(t / max(0.1, duration))
                        elif cam in ("auto_speaker_focus", "focus_speaker") and mode != "floating_overlay":
                            cam_zoom = 1.0 + 0.14 * _ease_in_out_cubic(t / 0.65)
                            if bg == "observatory_lounge":
                                cam_ox = 660.0 if speaker == "doc" else 1260.0
                            else:
                                cam_ox = 600.0 if speaker == "doc" else 1320.0
                            cam_oy = 510.0
                            if lively_mode and mode == "two_shot":
                                kb = _ease_in_out_cubic(t / max(0.1, duration))
                                cam_zoom += 0.022 * kb
                                cam_ox += (kb - 0.5) * 36.0
                                cam_oy += (0.5 - kb) * 16.0
                        elif lively_mode and mode == "two_shot" and cam in ("none", ""):
                            kb = _ease_in_out_cubic(t / max(0.1, duration))
                            cam_zoom = 1.0 + 0.04 * kb
                            cam_ox = WIDTH * 0.5 + (kb - 0.5) * 64.0
                            cam_oy = 520.0 + (0.5 - kb) * 28.0

                        clip_sfx = (clip_cfg.get("sfx") or "").strip()
                        if lively_mode and not is_board_bg and mode != "floating_overlay" and t < 0.28:
                            if clip_sfx in ("cosmic_boom", "gasp_whoosh"):
                                decay = (1.0 - t / 0.28) ** 2
                                cam_shake_x = math.sin(t * 58.0) * 4.5 * decay
                                cam_shake_y = math.cos(t * 52.0) * 3.0 * decay

                        payload = {
                            "t": t,
                            "duration": duration,
                            "mode": mode,
                            "background": bg,
                            "bg_theme": theme,
                            "overlay_format": overlay_fmt,
                            "speaker": speaker,
                            "guest_id": guest_id,
                            "show_nameplate": clip_show_np,
                            "nameplate_name": np_profile["name"],
                            "nameplate_role": np_profile["role"],
                            "nameplate_accent": np_profile.get("accent", "#E9C46A"),
                            "prop_icon": prop_icon,
                            "show_captions": bool(show_captions),
                            "caption_words": cap_words,
                            "caption_active_idx": cap_active_idx,
                            "show_chapter_bar": bool(show_chapter_bar and ordered_chapters),
                            "chapters": ordered_chapters,
                            "active_chapter": active_chapter,
                            "citation": citation_txt,
                            "chart_items": chart_items,
                            "board_sim": board_sim,
                            "trusted_sim_code": (clip_cfg.get("trusted_sim_code") or "").strip(),
                            "custom_sim_code": (clip_cfg.get("custom_sim_code") or "").strip(),
                            "whiteboard_text": wb_text,
                            "whiteboard_media_uri": wb_media_uri,
                            "board_revealed": board_revealed,
                            "reveal_progress": reveal_progress,
                            "line_boil": line_boil and not is_transparent,
                            "boil_seed": (f_idx // 5) % 4 + 1,
                            "cam_zoom": cam_zoom,
                            "cam_ox": cam_ox,
                            "cam_oy": cam_oy,
                            "cam_shake_x": cam_shake_x,
                            "cam_shake_y": cam_shake_y,
                            "doc_dx": doc_dx,
                            "friend_dx": fr_dx,
                            "char_fx": fx_cfg,
                            "quiz_card": (clip_cfg.get("quiz_card") or "").strip(),
                            "doc": doc_track.sample(t, speaking_now and speaker == "doc", doc_em, doc_arm, mouth_shape, t, duration, doc_leg, doc_bob, mode=mode, is_board_bg=is_board_bg, lively_mode=lively_mode),
                            "friend": friend_track.sample(t, speaking_now and speaker == "friend", fr_em, fr_arm, mouth_shape, t, duration, fr_leg, fr_bob, mode=mode, is_board_bg=is_board_bg, lively_mode=lively_mode),
                        }

                        frame_bytes = None
                        for attempt in range(3):
                            try:
                                page.evaluate("window.applyFrame", payload)
                                frame_bytes = (
                                    page.screenshot(type="png", omit_background=True, timeout=60000)
                                    if is_transparent
                                    else page.screenshot(type="jpeg", quality=85, timeout=60000)
                                )
                                break
                            except Exception:
                                if attempt == 2:
                                    raise
                                _open_browser()
                                if mode != "floating_overlay":
                                    _ensure_stage_background(bg)
                        try:
                            proc.stdin.write(frame_bytes)
                        except BrokenPipeError:
                            break

                        if progress_cb and (f_idx % 15 == 0 or f_idx + 1 == total_frames):
                            overall = (step_i + (f_idx + 1) / total_frames) / total_to_render
                            progress_cb(overall, f"Rendering {out_file.name} ({f_idx + 1}/{total_frames})")

                    _ffmpeg_done = True
                finally:
                    if proc.stdin:
                        try:
                            proc.stdin.close()
                        except OSError:
                            pass
                    if _ffmpeg_done:
                        proc.wait()
                    elif proc.poll() is None:
                        proc.kill()
                        proc.wait()
                    err_f.close()
                if proc.returncode != 0:
                    err_tail = err_log_path.read_text(encoding="utf-8", errors="replace").strip()[-300:]
                    raise RuntimeError(f"ffmpeg failed on {out_file.name}: {err_tail}")

                if mode != "floating_overlay":
                    all_clip_durs[idx] = _probe_duration(ffmpeg_exe, out_file) or float(duration)
                _write_clip_hash(out_file, prep["clip_hash"])
                rendered_paths.append(out_file)
                print(f"[Studio] Rendered {out_file}")

            # Optional Closing University Concept & Equations Recap Card
            if include_summary_card and is_full_render and page is not None:
                sum_items = _build_summary_items(clips)
                if sum_items:
                    sum_out = clips_dir / "clip_9998_summary_card.mp4"
                    tc_title = (episode_title or project_name.replace("_", " ")).strip() or "KEY TAKEAWAYS"
                    if progress_cb:
                        progress_cb(0.96, "Rendering Closing Concept Recap Card...")
                    _render_summary_card_clip(
                        page=page,
                        ffmpeg_exe=ffmpeg_exe,
                        sfx_dir=sfx_dir,
                        temp_dir=temp_dir,
                        out_file=sum_out,
                        title_text=f"{tc_title} — RECAP",
                        summary_items=sum_items,
                    )
                    rendered_paths.append(sum_out)
                    print(f"[Studio] Rendered summary recap card {sum_out}")

            # Optional YouTube End Screen Outro
            if include_end_screen and is_full_render and page is not None:
                es_out = clips_dir / "clip_9999_end_screen.mp4"
                tc_title = (episode_title or project_name.replace("_", " ")).strip() or "THE COSMOS"
                es_hook = (end_screen_hook or "").strip() or f"WAIT... WHAT HAPPENS BEYOND {tc_title.upper()}?"
                if progress_cb:
                    progress_cb(0.98, "Rendering YouTube End Screen Outro...")
                _render_end_screen_clip(
                    page=page,
                    ffmpeg_exe=ffmpeg_exe,
                    sfx_dir=sfx_dir,
                    temp_dir=temp_dir,
                    out_file=es_out,
                    hook_text=es_hook,
                )
                rendered_paths.append(es_out)
                print(f"[Studio] Rendered YouTube End Screen {es_out}")

            if browser is not None:
                browser.close()
        finally:
            if pw_cm is not None:
                pw_cm.__exit__(None, None, None)
    finally:
        stage_path.unlink(missing_ok=True)

    # Handle Export Mode
    if export_mode in ("full_only", "both"):
        try:
            full_path, used_xfade = _merge_project_clips_impl(
                base_dir,
                project_name,
                include_overlays=False,
                bg_music_enabled=bg_music_enabled,
                bg_music_path=bg_music_path,
                bg_music_preset=bg_music_preset,
                bg_music_volume=bg_music_volume,
                smooth_transitions=smooth_transitions,
            )
            if export_mode == "full_only":
                for p in rendered_paths:
                    if p != full_path and "floating_overlay" not in p.name:
                        p.unlink(missing_ok=True)

            # Auto-export YouTube Creator Pack (.srt + chapters.txt + thumbnail.png + EDL)
            # Adjusted for resumed clips AND exact xfade overlap so timings stay 100% synced!
            try:
                if progress_cb:
                    progress_cb(0.98, "Generating YouTube Pack (.srt, chapters, thumbnail)...")
                overlap = XFADE_DURATION if used_xfade else 0.0
                effective_tc_dur = max(0.0, actual_title_card_dur - overlap) if actual_title_card_dur > 0.0 else 0.0
                ordered_idx = sorted(all_clip_durs.keys())
                clip_durs: list[tuple[int, float]] = []
                for pos, c_idx in enumerate(ordered_idx):
                    raw_d = float(all_clip_durs[c_idx])
                    is_last = (pos == len(ordered_idx) - 1) and not (include_summary_card or include_end_screen)
                    eff_d = raw_d if is_last else max(0.2, raw_d - overlap)
                    clip_durs.append((c_idx, eff_d))

                export_youtube_pack(
                    out_root=out_root,
                    episode_title=(episode_title or project_name.replace("_", " ")).strip(),
                    clips=clips,
                    clip_durations=clip_durs,
                    title_card_dur=effective_tc_dur,
                    default_guest=ep_guest,
                    bg_theme=theme,
                )
            except Exception as yt_exc:
                print(f"[Studio] YouTube pack warning: {yt_exc}")

            if export_shorts_9x16 and full_path.exists():
                try:
                    if progress_cb:
                        progress_cb(0.99, "Exporting 9:16 Vertical Shorts version...")
                    convert_to_shorts_9x16(full_path, out_root / "full_video_shorts_9x16.mp4")
                except Exception as sh_exc:
                    print(f"[Studio] Shorts 9:16 export warning: {sh_exc}")
        except FileNotFoundError:
            pass

    if progress_cb:
        progress_cb(1.0, f"Done! Rendered {len(rendered_paths)} clip(s).")
    return rendered_paths