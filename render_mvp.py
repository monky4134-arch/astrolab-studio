import asyncio
import json
import math
from pathlib import Path

import edge_tts
import numpy as np
from moviepy.editor import AudioFileClip, CompositeAudioClip, VideoClip
from PIL import Image

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
AUDIO_DIR = BASE_DIR / "temp_audio"
STORYBOARD_PATH = BASE_DIR / "storyboard.json"
OUTPUT_PATH = BASE_DIR / "test_output.mp4"

WIDTH, HEIGHT = 1920, 1080
FPS = 24
LINE_GAP_SECONDS = 0.35
CHAR_TARGET_HEIGHT = 760
CHAR_BOTTOM_Y = 1040
DOC_CENTER_X = 560
FRIEND_CENTER_X = 1360

VOICE_CONFIG = {
    "doc": {"voice": "en-US-AndrewNeural", "rate": "+0%", "pitch": "+0Hz"},
    "friend": {"voice": "en-US-GuyNeural", "rate": "+8%", "pitch": "+4Hz"},
}


async def generate_tts_lines(storyboard: list[dict]) -> list[Path]:
    """Generate separate MP3 files for each line in the storyboard using edge-tts."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    audio_paths: list[Path] = []

    for idx, item in enumerate(storyboard):
        speaker = item["speaker"]
        text = item["text"]
        cfg = VOICE_CONFIG[speaker]
        out_file = AUDIO_DIR / f"line_{idx:02d}_{speaker}.mp3"

        communicate = edge_tts.Communicate(
            text=text,
            voice=cfg["voice"],
            rate=cfg["rate"],
            pitch=cfg["pitch"],
        )
        await communicate.save(str(out_file))
        audio_paths.append(out_file)
        print(f"[TTS] Generated {out_file.name}")

    return audio_paths


def load_character_sprite(path: Path, target_height: int, flip_x: bool = False) -> Image.Image:
    """Load an RGBA PNG sprite, trim transparent padding, resize, and optionally flip."""
    img = Image.open(path).convert("RGBA")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    aspect = img.width / img.height
    target_width = int(round(target_height * aspect))
    img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
    if flip_x:
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return img


def compute_frame_rms(audio_clip: AudioFileClip, fps: int) -> np.ndarray:
    """Compute per-frame RMS amplitude for an AudioFileClip at the given FPS."""
    sample_rate = 22050
    chunks = list(audio_clip.iter_chunks(fps=sample_rate, quantize=False, nbytes=2, chunksize=50000))
    samples = np.vstack(chunks) if chunks else np.zeros((1, 1), dtype=np.float32)
    if samples.ndim == 2:
        samples = samples.mean(axis=1)

    num_frames = max(1, int(math.ceil(audio_clip.duration * fps)))
    samples_per_frame = sample_rate / fps
    rms_values = np.zeros(num_frames, dtype=np.float32)

    for frame_idx in range(num_frames):
        start = int(frame_idx * samples_per_frame)
        end = int((frame_idx + 1) * samples_per_frame)
        chunk = samples[start:end]
        if len(chunk) > 0:
            rms_values[frame_idx] = float(np.sqrt(np.mean(chunk ** 2)))

    return rms_values


def main() -> None:
    if not STORYBOARD_PATH.exists():
        raise FileNotFoundError(f"Storyboard not found: {STORYBOARD_PATH}")

    storyboard = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    print(f"[Pipeline] Loaded {len(storyboard)} dialogue lines from {STORYBOARD_PATH.name}")

    # 1. Generate TTS MP3s
    audio_paths = asyncio.run(generate_tts_lines(storyboard))

    # 2. Load character sprites
    sprites = {
        "doc": {
            "closed": load_character_sprite(ASSETS_DIR / "doc_closed.png", CHAR_TARGET_HEIGHT, flip_x=False),
            "open": load_character_sprite(ASSETS_DIR / "doc_open.png", CHAR_TARGET_HEIGHT, flip_x=False),
            "blink": load_character_sprite(ASSETS_DIR / "doc_blink.png", CHAR_TARGET_HEIGHT, flip_x=False)
            if (ASSETS_DIR / "doc_blink.png").exists()
            else None,
        },
        "friend": {
            "closed": load_character_sprite(ASSETS_DIR / "friend_closed.png", CHAR_TARGET_HEIGHT, flip_x=True),
            "open": load_character_sprite(ASSETS_DIR / "friend_open.png", CHAR_TARGET_HEIGHT, flip_x=True),
            "blink": None,
        },
    }

    # 3. Build audio timeline & per-frame amplitude data
    audio_clips: list[AudioFileClip] = []
    timeline: list[dict] = []
    cursor = 0.25  # brief lead-in

    for item, audio_path in zip(storyboard, audio_paths):
        clip = AudioFileClip(str(audio_path))
        rms = compute_frame_rms(clip, FPS)
        peak = float(np.max(rms)) if len(rms) > 0 else 1.0
        threshold = max(0.02, peak * 0.14)

        timeline.append(
            {
                "speaker": item["speaker"],
                "start": cursor,
                "end": cursor + clip.duration,
                "rms": rms,
                "peak": peak if peak > 0 else 1.0,
                "threshold": threshold,
            }
        )
        audio_clips.append(clip.set_start(cursor))
        cursor += clip.duration + LINE_GAP_SECONDS

    total_duration = cursor + 0.25
    final_audio = CompositeAudioClip(audio_clips).set_duration(total_duration)

    # Pre-create white background template
    white_bg = Image.new("RGB", (WIDTH, HEIGHT), (255, 255, 255))

    def make_frame(t: float) -> np.ndarray:
        frame_img = white_bg.copy()

        # Determine active speaker and amplitude at time t
        active_speaker = None
        mouth_open = False
        bounce_px = 0

        for seg in timeline:
            if seg["start"] <= t < seg["end"]:
                active_speaker = seg["speaker"]
                rel_frame = int((t - seg["start"]) * FPS)
                rms_arr = seg["rms"]
                if 0 <= rel_frame < len(rms_arr):
                    amp = float(rms_arr[rel_frame])
                    if amp >= seg["threshold"]:
                        mouth_open = True
                        norm_amp = min(1.0, amp / seg["peak"])
                        bounce_px = int(round(4 + norm_amp * 14))
                break

        # Subtle periodic blink for doc when mouth is closed
        global_frame = int(t * FPS)
        doc_blinking = (global_frame % (FPS * 4)) in (0, 1, 2)

        # Select doc sprite & vertical offset
        if active_speaker == "doc" and mouth_open:
            doc_sprite = sprites["doc"]["open"]
            doc_y_offset = -bounce_px
        else:
            if doc_blinking and sprites["doc"]["blink"] is not None:
                doc_sprite = sprites["doc"]["blink"]
            else:
                doc_sprite = sprites["doc"]["closed"]
            doc_y_offset = 0

        # Select friend sprite & vertical offset
        if active_speaker == "friend" and mouth_open:
            friend_sprite = sprites["friend"]["open"]
            friend_y_offset = -bounce_px
        else:
            friend_sprite = sprites["friend"]["closed"]
            friend_y_offset = 0

        # Paste doc on the left
        doc_x = DOC_CENTER_X - doc_sprite.width // 2
        doc_y = CHAR_BOTTOM_Y - doc_sprite.height + doc_y_offset
        frame_img.paste(doc_sprite, (doc_x, doc_y), doc_sprite)

        # Paste friend on the right
        friend_x = FRIEND_CENTER_X - friend_sprite.width // 2
        friend_y = CHAR_BOTTOM_Y - friend_sprite.height + friend_y_offset
        frame_img.paste(friend_sprite, (friend_x, friend_y), friend_sprite)

        return np.array(frame_img)

    print(f"[Render] Rendering {total_duration:.2f}s video at {WIDTH}x{HEIGHT} @ {FPS} FPS...")
    video = VideoClip(make_frame, duration=total_duration).set_audio(final_audio)
    video.write_videofile(
        str(OUTPUT_PATH),
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        ffmpeg_params=["-pix_fmt", "yuv420p"],
        threads=4,
    )

    video.close()
    for clip in audio_clips:
        clip.close()

    print(f"[Done] Saved video to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
