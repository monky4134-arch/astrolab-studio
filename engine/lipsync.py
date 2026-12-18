import bisect
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import requests

from engine.proc_utils import silent_popen_kwargs

# Map Rhubarb 9 phoneme cues (A-H, X) to 6 distinct hand-drawn mouth shapes
PHONEME_TO_MOUTH = {
    "X": "closed",      # Silence / rest
    "A": "closed",      # Closed lips (M, B, P)
    "B": "small_open",  # Slightly open / clenched (K, S, T, etc.)
    "C": "wide_e",      # Open / wide E (EH, AE)
    "H": "wide_e",      # L / wide tongue
    "D": "wide_open",   # Wide open A (AA)
    "E": "round_o",     # Rounded O (AO, ER)
    "F": "round_o",     # Puckered U / W (UW, OW, W)
    "G": "fv",          # Upper teeth on lower lip (F, V)
}


def find_rhubarb_exe(base_dir: Path) -> Path | None:
    """Locate rhubarb.exe inside tools/rhubarb/."""
    rhubarb_dir = base_dir / "tools" / "rhubarb"
    if not rhubarb_dir.exists():
        return None
    for candidate in rhubarb_dir.rglob("rhubarb.exe"):
        return candidate
    return None


_RHUBARB_DOWNLOAD_FAILED = False


def ensure_rhubarb(base_dir: Path) -> Path | None:
    """Return path to rhubarb.exe, downloading the latest Windows release if missing."""
    global _RHUBARB_DOWNLOAD_FAILED
    existing = find_rhubarb_exe(base_dir)
    if existing is not None:
        return existing
    if _RHUBARB_DOWNLOAD_FAILED:
        return None  # negative cache: don't retry a failed download every clip

    rhubarb_dir = base_dir / "tools" / "rhubarb"
    rhubarb_dir.mkdir(parents=True, exist_ok=True)
    try:
        print("[LipSync] Downloading Rhubarb Lip Sync (Windows) from GitHub...")
        resp = requests.get(
            "https://api.github.com/repos/DanielSWolf/rhubarb-lip-sync/releases/latest",
            headers={"User-Agent": "med-video-agent"},
            timeout=20,
        )
        resp.raise_for_status()
        assets = resp.json().get("assets", [])
        win_asset = next((a for a in assets if a["name"].endswith("Windows.zip")), None)
        if not win_asset:
            print("[LipSync] Could not find Windows release zip on GitHub.")
            _RHUBARB_DOWNLOAD_FAILED = True
            return None

        zip_path = rhubarb_dir / "rhubarb.zip"
        with requests.get(win_asset["browser_download_url"], stream=True, timeout=60) as dl:
            dl.raise_for_status()
            with open(zip_path, "wb") as f:
                for chunk in dl.iter_content(chunk_size=65536):
                    f.write(chunk)

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(rhubarb_dir)
        zip_path.unlink(missing_ok=True)

        exe = find_rhubarb_exe(base_dir)
        if exe:
            print(f"[LipSync] Installed Rhubarb at {exe}")
        return exe
    except Exception as exc:
        print(f"[LipSync] Warning: Failed to download Rhubarb ({exc}). Falling back to RMS lip-sync.")
        _RHUBARB_DOWNLOAD_FAILED = True
        return None


def convert_to_wav(audio_path: Path, wav_path: Path) -> Path:
    """Convert an MP3/audio file to mono 16kHz WAV using bundled ffmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        str(audio_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
    return wav_path


def _fallback_cues_from_rms(rms: np.ndarray, fps: int) -> list[dict]:
    """Clean fallback if Rhubarb is unavailable."""
    if not fps or fps <= 0:
        fps = 30
    # Normalize by the 95th percentile so one loud transient doesn't flatten the rest.
    peak = float(np.percentile(rms, 95)) if len(rms) > 0 else 1.0
    if peak <= 0:
        peak = float(np.max(rms)) if len(rms) > 0 else 1.0
    if peak <= 0:
        peak = 1.0
    cues: list[dict] = []
    dt = 1.0 / fps
    for idx, val in enumerate(rms):
        norm = min(1.0, float(val) / peak)
        if norm < 0.14:
            shape = "closed"
        elif norm < 0.35:
            shape = "small_open"
        elif norm < 0.65:
            shape = "wide_e"
        else:
            shape = "wide_open"
        cues.append({"start": idx * dt, "end": (idx + 1) * dt, "mouth": shape, "raw": "X"})
    return cues


def analyze_phonemes(
    audio_path: Path,
    dialogue_text: str,
    base_dir: Path,
    fallback_rms: np.ndarray | None = None,
    fps: int = 30,
) -> list[dict]:
    """
    Run Rhubarb Lip Sync on an audio file with dialogue text for maximum accuracy.
    Returns a list of cues: [{"start": float, "end": float, "mouth": str, "raw": str}, ...]
    """
    rhubarb_exe = ensure_rhubarb(base_dir)
    if rhubarb_exe is None:
        return _fallback_cues_from_rms(fallback_rms if fallback_rms is not None else np.zeros(1), fps)

    cache_json = audio_path.with_suffix(".rhubarb.json")
    if cache_json.exists() and cache_json.stat().st_size > 20:
        try:
            cached = json.loads(cache_json.read_text(encoding="utf-8"))
            if isinstance(cached, list) and cached:
                return cached
        except Exception:
            pass

    wav_path = audio_path.with_suffix(".rhubarb16k.wav")
    try:
        convert_to_wav(audio_path, wav_path)
    except Exception as exc:
        print(f"[LipSync] WAV conversion failed on {audio_path.name} ({exc}); using RMS fallback.")
        return _fallback_cues_from_rms(fallback_rms if fallback_rms is not None else np.zeros(1), fps)

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write(dialogue_text)
        dialog_path = Path(tf.name)

    def _run_rhubarb(recognizer: str, timeout_sec: int) -> list[dict]:
        cmd = [
            str(rhubarb_exe),
            "-f",
            "json",
            "--threads",
            "2",
            "-r",
            recognizer,
        ]
        if recognizer == "pocketSphinx":
            cmd.extend(["-d", str(dialog_path)])
        cmd.append(str(wav_path))
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout_sec,
            **silent_popen_kwargs(),
        )
        data = json.loads(result.stdout)
        raw_cues = data.get("mouthCues", [])
        return [
            {
                "start": float(c["start"]),
                "end": float(c["end"]),
                "mouth": PHONEME_TO_MOUTH.get(c["value"], "closed"),
                "raw": c["value"],
            }
            for c in raw_cues
        ]

    try:
        try:
            cues = _run_rhubarb("pocketSphinx", timeout_sec=25)
        except subprocess.TimeoutExpired:
            print(f"[LipSync] PocketSphinx timed out on {audio_path.name}; retrying fast phonetic mode...")
            cues = _run_rhubarb("phonetic", timeout_sec=20)
        if cues:
            try:
                cache_json.write_text(json.dumps(cues), encoding="utf-8")
            except Exception:
                pass
        return cues
    except Exception as exc:
        print(f"[LipSync] Rhubarb failed on {audio_path.name} ({exc}); using RMS fallback.")
        return _fallback_cues_from_rms(fallback_rms if fallback_rms is not None else np.zeros(1), fps)
    finally:
        dialog_path.unlink(missing_ok=True)


def smooth_phoneme_cues(cues: list[dict], min_hold_sec: float = 2.0 / 30.0) -> list[dict]:
    """
    Merge consecutive identical mouth shapes and enforce a minimum hold duration
    (>= 2 frames at 30 FPS) so the mouth never flickers rapidly.
    """
    if not cues:
        return []
    merged: list[dict] = [dict(cues[0])]
    for cue in cues[1:]:
        prev = merged[-1]
        if cue["mouth"] == prev["mouth"]:
            prev["end"] = cue["end"]
        elif (cue["end"] - cue["start"]) < min_hold_sec:
            prev["end"] = cue["end"]
        else:
            merged.append(dict(cue))
    return merged


def get_mouth_shape_at(cues: list[dict], rel_t: float) -> str:
    """Return the active mouth shape name at relative timestamp rel_t."""
    idx = bisect.bisect_right(cues, rel_t, key=lambda c: c["start"]) - 1
    if idx >= 0 and cues[idx]["start"] <= rel_t < cues[idx]["end"]:
        return cues[idx]["mouth"]
    return "closed"
