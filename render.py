"""
CLI entry point for MedCase Studio v7.
Reads storyboard.json (handling both legacy V5 and V7 schemas safely),
renders all clips into output/cli_render/clips/, and merges full_video.mp4.
"""
import json
from pathlib import Path

from engine.proc_utils import install_silent_subprocess_patch
from engine.renderer import render_project_clips

install_silent_subprocess_patch()

BASE_DIR = Path(__file__).resolve().parent
STORYBOARD_PATH = BASE_DIR / "storyboard.json"


def normalize_legacy_clips(raw_clips: list[dict]) -> list[dict]:
    """Ensure safe defaults for any missing/optional keys in old or new storyboard.json files."""
    normalized = []
    for item in raw_clips:
        c = dict(item)
        if "mode" not in c:
            c["mode"] = "whiteboard_ref" if c.get("layout") == "whiteboard" else "two_shot"
        if "background" not in c:
            c["background"] = (
                "vanilla_whiteboard" if c["mode"] in ("whiteboard_ref", "whiteboard_sketch") else "vanilla_tea_room"
            )
        c.setdefault("speaker", "doc")
        c.setdefault("text", "")
        c.setdefault("doc_emotion", "neutral")
        c.setdefault("friend_emotion", "neutral")
        c.setdefault("whiteboard_text", "")
        c.setdefault("whiteboard_image", "")
        c.setdefault("director_instructions", "")
        c.setdefault("sketch_style", "diagram")
        c.setdefault("show_hand", True)
        c.setdefault("reveal_color", True)
        c.setdefault("board_reveal_delay", 0.0)
        c.setdefault("sfx", "")
        c.setdefault("camera", "none")
        c.setdefault("overlay_format", "green_screen")
        normalized.append(c)
    return normalized


def main() -> None:
    if not STORYBOARD_PATH.exists():
        raise FileNotFoundError(f"Storyboard not found: {STORYBOARD_PATH}")

    raw = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    clips = normalize_legacy_clips(raw)
    print(f"[CLI v7] Loaded {len(clips)} clips from {STORYBOARD_PATH.name}")

    render_project_clips(
        base_dir=BASE_DIR,
        project_name="cli_render",
        clips=clips,
        export_mode="both",
    )


if __name__ == "__main__":
    main()
