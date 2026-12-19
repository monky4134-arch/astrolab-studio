"""
Studio Voice & Audio Mastering Engine (engine/voice.py) for AstroLab Studio.
Supports 3 TTS backends + automatic SHA-256 caching + Custom Audio override + FFmpeg podcast mastering:
  1. kokoro     : Offline high-realism CPU TTS via kokoro-onnx (selectable per-character voices)
  2. gemini_tts : Expressive acting TTS via Gemini 2.5 Flash Preview TTS (Charon / Puck)
  3. edge_tts   : Natural fallback (en-US-AndrewMultilingualNeural / en-US-BrianMultilingualNeural)
"""
import asyncio
import base64
import hashlib
import json
import re
import subprocess
import threading
import uuid
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import requests

from engine.gemini_keys import get_key_pool
from engine.proc_utils import silent_popen_kwargs
from engine.svg_puppet import HOST_PROFILE, get_guest_info

KOKORO_MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx"
KOKORO_VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
VOICESTUDIO_BASE_URL = "http://127.0.0.1:3900"

GEMINI_VOICES = {
    "doc": HOST_PROFILE["gemini_voice"],
    "friend": "Kore",
}

# Default Kokoro voices: young energetic host (am_echo) + default documentary guest Dr. Nova (af_bella)
KOKORO_VOICES = {
    "doc": HOST_PROFILE["kokoro_voice"],
    "friend": "af_bella",
}

# Curated Kokoro v1.0 English voice catalog for GUI dropdowns
KOKORO_VOICE_OPTIONS = [
    "am_echo (US Male - Crisp Youthful Host)",
    "am_puck (US Male - Lively Curious)",
    "af_bella (US Female - Expressive Astrophysicist)",
    "am_fenrir (US Male - Bold Commander)",
    "bm_george (UK Male - Wise Professor)",
    "af_nova (US Female - Clear Engineer)",
    "bf_emma (UK Female - Crisp AI)",
    "am_onyx (US Male - Deep Calm)",
    "bm_fable (UK Male - Expressive)",
    "bm_daniel (UK Male - Clear Narrator)",
    "bm_lewis (UK Male - Smooth)",
    "am_eric (US Male - Steady)",
    "am_liam (US Male - Casual)",
    "am_michael (US Male - Classic)",
    "am_adam (US Male - Classic)",
    "af_heart (US Female - Warm)",
]


def get_kokoro_option_for_voice(voice_id: str) -> str:
    """Return the full dropdown label matching a Kokoro voice ID."""
    vid = parse_kokoro_voice_id(voice_id, fallback="am_echo")
    for opt in KOKORO_VOICE_OPTIONS:
        if opt.startswith(vid + " ") or opt == vid:
            return opt
    return KOKORO_VOICE_OPTIONS[0]


EDGE_VOICES = {
    "doc": dict(HOST_PROFILE["edge_voice"]),
    "friend": {"voice": "en-US-AriaNeural", "rate": "+0%", "pitch": "+0Hz"},
}

EMOTION_ACTING_PROMPTS = {
    "neutral": "in a natural, warm, conversational documentary tone",
    "playful": "in a playful, amused, lighthearted tone",
    "excited": "in an energetic, enthusiastic, bright and lively tone",
    "amazed": "in an awestruck, wonder-filled, fascinated tone",
    "sarcastic": "in a dry, sarcastic, slightly amused tone",
    "angry": "in a frustrated, emphatic, slightly angry tone",
    "shocked": "in a shocked, incredulous, surprised tone",
    "laughing": "in a cheerful, chuckling, warmly amused tone",
    "facepalm": "in an exasperated, mildly exhausted tone",
    "skeptical": "in a skeptical, questioning, curious tone",
    "confused": "in a puzzled, confused, questioning tone",
}

EMOTION_KOKORO_SPEED = {
    "excited": 1.07,
    "playful": 1.06,
    "laughing": 1.07,
    "shocked": 1.05,
    "amazed": 0.95,
    "confused": 0.97,
    "skeptical": 0.98,
    "angry": 1.05,
}

MASTERING_FILTER = (
    "highpass=f=75,"
    "equalizer=f=150:t=q:w=1.2:g=2,"
    "equalizer=f=3200:t=q:w=1.2:g=2,"
    "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=120,"
    "loudnorm=I=-16:TP=-1.5:LRA=11"
)

_KOKORO_INSTANCE = None
_KOKORO_LOCK = threading.Lock()


def parse_kokoro_voice_id(label_or_id: str, fallback: str = "bm_george") -> str:
    """Extract clean Kokoro voice ID (e.g. 'bm_george') from dropdown label."""
    raw = (label_or_id or "").strip()
    if not raw:
        return fallback
    return raw.split()[0].strip()


def strip_stage_directions(text: str) -> str:
    """Sanitize dialogue text for natural TTS speech (no slashes, backslashes, markdown, or stage cues)."""
    s = (text or "").strip()
    # Keep inner text of [[highlighted]] spans before stripping single [stage directions]
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    # Strip parenthetical & bracketed stage directions
    s = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]\s*", " ", s)
    # Strip accidental speaker tags at the start of a line
    s = re.sub(r"^(?:astro|host|doc|doctor|dr\.?\s*\w+|prof\.?\s*\w+|eng\.?\s*\w+|cmdr\.?\s*\w+|commander|guest|friend|sam|aria|a\.r\.i\.a\.|pulse|leo|max|quanta)\s*:\s*", "", s, flags=re.IGNORECASE)
    # Convert common LaTeX/math symbols so TTS never says "backslash"
    s = s.replace("\\pi", " pi ").replace("\\Delta", " delta ").replace("\\approx", " approximately ")
    s = s.replace("\\times", " times ").replace("\\cdot", " times ").replace("\\infty", " infinity ")
    s = re.sub(r"\\[A-Za-z]+", " ", s)
    s = s.replace("\\", " ")
    # Convert common physics slash units into natural spoken English
    s = re.sub(r"\bkm\s*/\s*s\b", "kilometers per second", s, flags=re.IGNORECASE)
    s = re.sub(r"\bm\s*/\s*s\b", "meters per second", s, flags=re.IGNORECASE)
    s = re.sub(r"\bkm\s*/\s*h\b", "kilometers per hour", s, flags=re.IGNORECASE)
    s = re.sub(r"\band\s*/\s*or\b", "and or", s, flags=re.IGNORECASE)
    # Replace any remaining forward slashes so TTS never reads "slash"
    s = re.sub(r"\s*/+\s*", " ", s)
    # Remove markdown & raw math punctuation (*, **, `, #, $, {, }, |, _, ~)
    s = re.sub(r"[\*`#\$\{\}\|_~]+", " ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def _tmp_sibling(path: Path) -> Path:
    """Unique temp path next to `path` (same suffix) for atomic write-then-replace."""
    return path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp{path.suffix}")


def master_audio_ffmpeg(input_path: Path, output_wav: Path) -> Path:
    """Apply studio podcast FFmpeg mastering chain and output clean 44.1kHz WAV (atomic)."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    tmp_wav = _tmp_sibling(output_wav)
    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(input_path),
        "-af", MASTERING_FILTER,
        "-ar", "44100",
        "-ac", "1",
        str(tmp_wav),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **silent_popen_kwargs())
        tmp_wav.replace(output_wav)
    finally:
        tmp_wav.unlink(missing_ok=True)
    return output_wav


def _ensure_kokoro(base_dir: Path):
    """Load kokoro-v1.0.int8.onnx and voices-v1.0.bin from tools/kokoro/ (thread-safe)."""
    global _KOKORO_INSTANCE
    if _KOKORO_INSTANCE is not None:
        return _KOKORO_INSTANCE
    with _KOKORO_LOCK:
        if _KOKORO_INSTANCE is not None:
            return _KOKORO_INSTANCE
        return _ensure_kokoro_locked(base_dir)


def _ensure_kokoro_locked(base_dir: Path):
    global _KOKORO_INSTANCE
    from kokoro_onnx import Kokoro

    kokoro_dir = base_dir / "tools" / "kokoro"
    kokoro_dir.mkdir(parents=True, exist_ok=True)
    model_path = kokoro_dir / "kokoro-v1.0.int8.onnx"
    voices_path = kokoro_dir / "voices-v1.0.bin"

    for url, dest in ((KOKORO_MODEL_URL, model_path), (KOKORO_VOICES_URL, voices_path)):
        if not dest.exists() or dest.stat().st_size < 10000:
            print(f"[Voice/Kokoro] Downloading {dest.name} into tools/kokoro/...")
            tmp_dest = dest.with_suffix(dest.suffix + ".part")
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(tmp_dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=262144):
                        f.write(chunk)
            tmp_dest.replace(dest)

    _KOKORO_INSTANCE = Kokoro(str(model_path), str(voices_path))
    return _KOKORO_INSTANCE


def load_channel_profile(base_dir: Path) -> dict:
    """Load locked channel voice profile from channel_profile.json."""
    profile_path = base_dir / "channel_profile.json"
    if profile_path.exists():
        try:
            data = json.loads(profile_path.read_text(encoding="utf-8"))
            chars = data.get("characters", {})
            for role in ("doc", "friend"):
                if role in chars and chars[role].get("voice"):
                    GEMINI_VOICES[role] = chars[role]["voice"]
            return data
        except Exception:
            pass
    return {"characters": {"doc": {"voice": GEMINI_VOICES["doc"]}, "friend": {"voice": GEMINI_VOICES["friend"]}}}


def _synth_gemini_tts(
    text: str,
    speaker: str,
    emotion: str,
    out_raw_wav: Path,
    base_dir: Path,
    voice_override: str | None = None,
) -> Path:
    profile = load_channel_profile(base_dir)
    tts_model = profile.get("tts_model", "gemini-2.5-flash-preview-tts")
    voice_name = (voice_override or GEMINI_VOICES.get(speaker, "Charon")).strip()
    style = EMOTION_ACTING_PROMPTS.get(emotion, EMOTION_ACTING_PROMPTS["neutral"])
    styled_prompt = f"Say the following {style}: {text}"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{tts_model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": styled_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice_name}
                }
            },
        },
    }

    def _call(api_key: str) -> bytes:
        resp = requests.post(url, headers={"x-goog-api-key": api_key}, json=payload, timeout=60)
        if not resp.ok:
            raise RuntimeError(f"Gemini TTS error ({resp.status_code}): {resp.text[:250]}")
        parts = resp.json()["candidates"][0]["content"]["parts"]
        inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
        if not inline:
            raise RuntimeError("Gemini TTS returned no audio data.")
        return base64.b64decode(inline["data"])

    pool = get_key_pool(base_dir)
    pcm_bytes = pool.execute_with_failover(_call)
    tmp_wav = _tmp_sibling(out_raw_wav)
    try:
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(pcm_bytes)
        tmp_wav.replace(out_raw_wav)
    finally:
        tmp_wav.unlink(missing_ok=True)
    return out_raw_wav


def _synth_kokoro(
    text: str,
    speaker: str,
    out_raw_wav: Path,
    base_dir: Path,
    voice_override: str | None = None,
    emotion: str = "neutral",
) -> Path:
    import soundfile as sf

    kokoro = _ensure_kokoro(base_dir)
    voice_name = parse_kokoro_voice_id(voice_override or "", fallback=KOKORO_VOICES.get(speaker, "am_echo"))
    lang = "en-gb" if voice_name.startswith(("bm_", "bf_")) else "en-us"
    base_speed = 1.03 if speaker == "friend" else 1.00
    speed = EMOTION_KOKORO_SPEED.get(emotion, base_speed)
    samples, sample_rate = kokoro.create(text, voice=voice_name, speed=speed, lang=lang)
    tmp_wav = _tmp_sibling(out_raw_wav)
    try:
        sf.write(str(tmp_wav), samples, sample_rate)
        tmp_wav.replace(out_raw_wav)
    finally:
        tmp_wav.unlink(missing_ok=True)
    return out_raw_wav


async def _synth_edge_async(text: str, speaker: str, out_mp3: Path, edge_cfg: dict | None = None) -> Path:
    cfg = edge_cfg or EDGE_VOICES.get(speaker, EDGE_VOICES["doc"])
    comm = edge_tts.Communicate(text=text, voice=cfg["voice"], rate=cfg["rate"], pitch=cfg["pitch"])
    tmp_mp3 = _tmp_sibling(out_mp3)
    try:
        await comm.save(str(tmp_mp3))
        tmp_mp3.replace(out_mp3)
    finally:
        tmp_mp3.unlink(missing_ok=True)
    return out_mp3


def list_voicestudio_voices(base_url: str = VOICESTUDIO_BASE_URL) -> list[str]:
    """Query local VoiceStudio (/v1/audio/voices) and return dropdown labels with custom profiles first."""
    resp = requests.get(f"{base_url.rstrip('/')}/v1/audio/voices", timeout=4)
    resp.raise_for_status()
    data = resp.json()
    voices = data.get("voices") if isinstance(data, dict) else []
    profiles: list[str] = []
    aliases: list[str] = []
    for v in voices or []:
        vid = str(v.get("id") or v.get("voice_id") or "").strip()
        name = str(v.get("name") or vid).strip()
        vtype = str(v.get("type") or "")
        if not vid:
            continue
        if vtype == "profile":
            profiles.append(f"{vid} ({name} — VoiceStudio Profile)")
        else:
            aliases.append(f"{vid} ({name} — VoiceStudio)")
    return profiles + aliases


def _synth_voicestudio(
    text: str,
    speaker: str,
    out_raw_wav: Path,
    voice_override: str | None = None,
    emotion: str = "neutral",
    base_url: str = VOICESTUDIO_BASE_URL,
) -> Path:
    """Synthesize WAV speech via local VoiceStudio OpenAI-compatible API (/v1/audio/speech)."""
    voice_id = parse_kokoro_voice_id(voice_override or "", fallback="demo0001")
    base_speed = 1.02 if speaker == "friend" else 1.00
    speed = EMOTION_KOKORO_SPEED.get(emotion, base_speed)
    payload = {
        "model": "tts-1",
        "input": text,
        "voice": voice_id,
        "response_format": "wav",
        "speed": float(speed),
    }
    try:
        resp = requests.post(
            f"{base_url.rstrip('/')}/v1/audio/speech",
            json=payload,
            timeout=240,
        )
    except requests.ConnectionError as exc:
        raise RuntimeError(
            f"VoiceStudio غير متصل على {base_url}. افتح برنامج VoiceStudio أولاً ثم أعد المحاولة."
        ) from exc
    if not resp.ok:
        raise RuntimeError(f"VoiceStudio TTS error ({resp.status_code}): {resp.text[:250]}")
    if len(resp.content) < 512:
        raise RuntimeError("VoiceStudio returned empty audio.")
    tmp_wav = _tmp_sibling(out_raw_wav)
    try:
        tmp_wav.write_bytes(resp.content)
        tmp_wav.replace(out_raw_wav)
    finally:
        tmp_wav.unlink(missing_ok=True)
    return out_raw_wav


def preview_voice(voice_label: str, speaker: str, base_dir: Path, engine: str = "kokoro") -> Path:
    """Generate a short cached mastered sample WAV so the user can audition Kokoro or VoiceStudio voices in-app."""
    fallback_v = "demo0001" if engine == "voicestudio" else KOKORO_VOICES.get(speaker, "am_echo")
    voice_id = parse_kokoro_voice_id(voice_label, fallback=fallback_v)
    sample = (
        "Welcome back to AstroLab! Today we're diving straight into the physics of a supermassive black hole."
        if speaker == "doc"
        else "What fascinates me most is how gravity near the event horizon bends light and slows time itself."
    )
    return synthesize_voice(
        text=sample,
        speaker=speaker,
        emotion="neutral",
        engine=engine,
        base_dir=base_dir,
        voice_override=voice_id,
    )


def preview_kokoro_voice(voice_label: str, speaker: str, base_dir: Path) -> Path:
    return preview_voice(voice_label, speaker, base_dir, engine="kokoro")


def synthesize_voice(
    text: str,
    speaker: str,
    emotion: str,
    engine: str,
    base_dir: Path,
    custom_audio: str | None = None,
    voice_override: str | None = None,
    guest_id: str | None = None,
) -> Path:
    """
    Generate (or fetch from cache) a studio-mastered WAV for a clip.
    - If custom_audio is provided and exists, skips TTS and returns a mastered copy.
    - If speaker == 'friend' and guest_id is set (without explicit voice_override), uses that guest's signature voice.
    - Otherwise caches by SHA-256(engine, speaker, voice_name, emotion, clean_text) in cache/voice/.
    """
    cache_dir = base_dir / "cache" / "voice"
    cache_dir.mkdir(parents=True, exist_ok=True)

    # 1. Custom Audio Override per Clip
    if custom_audio and Path(custom_audio).exists():
        src = Path(custom_audio)
        h = hashlib.sha256(f"custom|{src.resolve()}|{src.stat().st_mtime}".encode()).hexdigest()[:16]
        mastered = cache_dir / f"custom_{h}.wav"
        if not mastered.exists():
            master_audio_ffmpeg(src, mastered)
            print(f"[Voice] Using custom audio: {src.name}")
        return mastered

    load_channel_profile(base_dir)
    clean_text = strip_stage_directions(text) or "..."
    guest_info = get_guest_info(guest_id) if (speaker == "friend" and guest_id) else None
    edge_cfg = None

    if engine == "gemini_tts":
        default_v = guest_info["gemini_voice"] if guest_info else GEMINI_VOICES.get(speaker, "Charon")
        voice_name = (voice_override or default_v).strip()
    elif engine == "kokoro":
        default_v = guest_info["kokoro_voice"] if guest_info else KOKORO_VOICES.get(speaker, "am_echo")
        voice_name = parse_kokoro_voice_id(voice_override or "", fallback=default_v)
    elif engine == "voicestudio":
        voice_name = parse_kokoro_voice_id(voice_override or "", fallback="demo0001")
    else:
        edge_cfg = guest_info["edge_voice"] if guest_info else EDGE_VOICES.get(speaker, EDGE_VOICES["doc"])
        voice_name = edge_cfg["voice"]

    safe_v = re.sub(r"[^A-Za-z0-9_-]", "_", voice_name)
    mode_tag = "final" if engine == "gemini_tts" else f"draft_{engine}"
    cache_key = hashlib.sha256(f"{speaker}|{voice_name}|{emotion}|{clean_text}|{mode_tag}".encode("utf-8")).hexdigest()[:16]
    cached_wav = cache_dir / f"{mode_tag}_{speaker}_{safe_v}_{cache_key}.wav"
    if cached_wav.exists() and cached_wav.stat().st_size > 1000:
        print(f"[Voice] Cache hit ({engine}/{speaker}/{voice_name}): {cached_wav.name}")
        return cached_wav

    raw_tmp = cache_dir / f"raw_{cache_key}_{uuid.uuid4().hex}.wav"
    try:
        if engine == "gemini_tts":
            _synth_gemini_tts(clean_text, speaker, emotion, raw_tmp, base_dir, voice_override=voice_name)
            print(f"[Voice] Generated via gemini_tts ({voice_name}, emotion={emotion})")
        elif engine == "kokoro":
            _synth_kokoro(clean_text, speaker, raw_tmp, base_dir, voice_override=voice_name, emotion=emotion)
            print(f"[Voice] Generated via kokoro ({voice_name}, emotion={emotion})")
        elif engine == "voicestudio":
            _synth_voicestudio(clean_text, speaker, raw_tmp, voice_override=voice_name, emotion=emotion)
            print(f"[Voice] Generated via voicestudio ({voice_name}, emotion={emotion})")
        else:
            raw_mp3 = cache_dir / f"raw_{cache_key}_{uuid.uuid4().hex}.mp3"
            asyncio.run(_synth_edge_async(clean_text, speaker, raw_mp3, edge_cfg=edge_cfg))
            raw_tmp = raw_mp3
            print(f"[Voice] Generated via edge_tts ({voice_name})")

        master_audio_ffmpeg(raw_tmp, cached_wav)
        return cached_wav
    finally:
        raw_tmp.unlink(missing_ok=True)