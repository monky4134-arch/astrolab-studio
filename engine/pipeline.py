"""One-click episode pipeline: topic -> script -> citations -> sims ->
render -> SEO pack -> thumbnails -> short.

Every side step is isolated: a failure in SEO/thumbnail/shorts is
recorded in result["errors"] and never kills the episode.
"""
from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path


def insert_citation_cards(clips: list[dict]) -> list[dict]:
    """Insert a SOURCE chapter card after each clip carrying a citation.

    Uses the renderer's chapter_card mode (chapter=title,
    whiteboard_text=subtitle, no TTS). Consecutive duplicates of the
    same citation are collapsed.
    """
    out: list[dict] = []
    last_card_citation = None
    for clip in clips:
        out.append(clip)
        citation = str(clip.get("citation") or "").strip()
        if not citation or citation == last_card_citation:
            continue
        if str(clip.get("mode") or "") == "chapter_card":
            continue
        card = {
            "mode": "chapter_card",
            "chapter": "SOURCE",
            "whiteboard_text": citation,
            "text": "",
            "speaker": "doc",
            "citation": "",
            "background": clip.get("background") or "observatory_lounge",
            "doc_emotion": "neutral",
            "friend_emotion": "neutral",
            "sfx": "",
        }
        out.append(card)
        last_card_citation = citation
    return out


def apply_sim_library(clips: list[dict]) -> list[dict]:
    """Resolve board_sim="lib:<name>" via the vetted internal sim library.

    Stores vetted code in ``trusted_sim_code`` instead of mutating
    ASTROLAB_ALLOW_CUSTOM_SIM, keeping arbitrary LLM custom_sim_code
    safely disabled unless explicitly opted in by the operator.
    """
    try:
        from engine.sim_library import get_sim_code
    except Exception:
        return clips
    out = []
    for clip in clips:
        sim = str(clip.get("board_sim") or "")
        if sim.startswith("lib:"):
            name = sim[4:].strip()
            params = clip.get("sim_params") if isinstance(clip.get("sim_params"), dict) else {}
            try:
                code = get_sim_code(name, params)
            except Exception:
                code = ""
            if code:
                clip = dict(clip)
                clip["trusted_sim_code"] = code
        out.append(clip)
    return out


def _atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _preserve_director_fields(raw: list, clips: list[dict]) -> None:
    """Safely preserve director_instructions / sim_params even if normalization drops empty items."""
    extra_keys = ("director_instructions", "sim_params")
    if len(raw) == len(clips):
        for src, dst in zip(raw, clips):
            if isinstance(src, dict):
                for key in extra_keys:
                    if src.get(key) and not dst.get(key):
                        dst[key] = src[key]
        return

    # Fallback when normalization dropped entries: match in order by (text, whiteboard_text, mode).
    raw_cursor = 0
    for dst in clips:
        d_text = str(dst.get("text") or "").strip()
        d_wb = str(dst.get("whiteboard_text") or "").strip()
        for j in range(raw_cursor, len(raw)):
            src = raw[j]
            if not isinstance(src, dict):
                continue
            s_text = str(src.get("text") or "").strip()
            s_wb = str(src.get("whiteboard_text") or "").strip()
            if (d_text and s_text == d_text) or (not d_text and d_wb and s_wb == d_wb):
                for key in extra_keys:
                    if src.get(key) and not dst.get(key):
                        dst[key] = src[key]
                raw_cursor = j + 1
                break


def _estimate_hook_start_sec(
    base: Path,
    project_name: str,
    clips: list[dict],
    target_idx: int,
    video_path: Path,
    include_title_card: bool = True,
    short_duration: float = 40.0,
) -> float:
    """Compute the real start offset (seconds) of clip[target_idx] inside full_video.mp4."""
    from engine.lab_tools import estimate_video_duration_sec
    from engine.renderer import XFADE_DURATION, _probe_duration
    import imageio_ffmpeg

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    clips_dir = base / "output" / project_name / "clips"
    start = 0.0

    # Prefer exact durations probed from rendered individual clip files.
    mp4s = [
        p for p in clips_dir.glob("clip_*.mp4")
        if "floating_overlay" not in p.name
    ]
    if mp4s:
        total_stitched = len(mp4s)
        used_xfade = 1 < total_stitched <= 10
        overlap = XFADE_DURATION if used_xfade else 0.0

        tc_file = clips_dir / "clip_00_title_card.mp4"
        if include_title_card and tc_file.is_file():
            tc_d = _probe_duration(ffmpeg_exe, tc_file)
            if tc_d > 0.0:
                start += max(0.0, tc_d - overlap)

        # Map 0-based clip index -> file path via clip_XX_ prefix
        by_idx: dict[int, Path] = {}
        for p in mp4s:
            if "title_card" in p.name or "summary_card" in p.name or "end_screen" in p.name:
                continue
            m = re.match(r"clip_(\d+)_", p.name)
            if m:
                by_idx[int(m.group(1)) - 1] = p

        probed_all = True
        for i in range(max(0, target_idx)):
            p = by_idx.get(i)
            if p is None:
                probed_all = False
                break
            d = _probe_duration(ffmpeg_exe, p)
            if d <= 0.0:
                probed_all = False
                break
            start += max(0.0, d - overlap)

        if not probed_all:
            start = estimate_video_duration_sec(
                clips[:target_idx], include_title=include_title_card, include_summary=False
            )
    else:
        start = estimate_video_duration_sec(
            clips[:target_idx], include_title=include_title_card, include_summary=False
        )

    # Clamp against full video length so the short always captures meaningful content.
    total_dur = _probe_duration(ffmpeg_exe, video_path)
    if total_dur > 0.0:
        max_start = max(0.0, total_dur - min(short_duration, max(10.0, total_dur * 0.5)))
        start = max(0.0, min(start, max_start))
    return round(max(0.0, start), 2)


def _run_pipeline_tail(
    base: Path,
    topic: str,
    project_name: str,
    clips: list[dict],
    *,
    script: str = "",
    render: bool = True,
    make_shorts: bool = True,
    voice_engine: str = "kokoro",
    bg_theme: str = "cosmic",
    progress_cb=None,
) -> dict:
    result: dict = {
        "clips_count": len(clips),
        "video": "",
        "seo": None,
        "thumbnails": [],
        "short": "",
        "errors": [],
    }
    log = progress_cb or (lambda msg: print(f"[Pipeline] {msg}"))

    def step(name, fn):
        try:
            return fn()
        except Exception as exc:
            result["errors"].append(f"{name}: {exc}")
            log(f"{name} failed: {exc}")
            return None

    out_root = base / "output" / project_name
    step(
        "storyboard_save",
        lambda: _atomic_write_json(out_root / "storyboard.json", clips),
    )

    video = out_root / "full_video.mp4"
    if render:
        def _render():
            from engine.renderer import render_project_clips
            render_project_clips(
                base_dir=base,
                project_name=project_name,
                clips=copy.deepcopy(clips),
                export_mode="both",
                voice_engine=voice_engine,
                include_title_card=True,
                include_summary_card=True,
                include_end_screen=True,
                episode_title=topic,
                bg_theme=bg_theme,
                progress_cb=(lambda frac, msg: log(msg)) if progress_cb else None,
            )

        step("render", _render)
    if video.is_file():
        result["video"] = str(video)

    def _seo():
        from engine.lab_tools import generate_youtube_seo_pack
        pack = generate_youtube_seo_pack(topic, clips=clips, raw_script=script)
        _atomic_write_json(out_root / "seo_pack.json", pack)
        return pack

    result["seo"] = step("seo", _seo)

    def _thumbs():
        import engine.lab_tools as lab
        if hasattr(lab, "render_thumbnail_variants"):
            paths = lab.render_thumbnail_variants(out_root, topic, bg_theme=bg_theme)
            return [str(p) for p in paths]
        hook = topic.upper()[:42] or "ASTROLAB"
        p = lab.render_ctr_thumbnail(out_root / "thumbnail.png", hook_text=hook,
                                     bg_theme=bg_theme)
        return [str(p)]

    result["thumbnails"] = step("thumbnails", _thumbs) or []

    if make_shorts and result["video"]:
        def _short():
            from engine.shorts import make_short, pick_hook
            idx, _score = pick_hook(clips)
            hook_text = str(clips[idx].get("text") or topic)[:80]
            start = _estimate_hook_start_sec(
                base, project_name, clips, idx, video,
                include_title_card=True, short_duration=40.0,
            )
            log(f"Cutting Short from hook clip #{idx + 1} at {start:.1f}s")
            return str(
                make_short(
                    base,
                    video,
                    out_root / "short_9x16.mp4",
                    start=start,
                    duration=40.0,
                    hook_text=hook_text,
                    layout="auto",
                    clip=clips[idx],
                )
            )

        result["short"] = step("shorts", _short) or ""

    log(
        f"Done: clips={result['clips_count']} video={result['video'] or '-'} "
        f"short={result['short'] or '-'} errors={len(result['errors'])}"
    )
    return result


def run_episode(
    base_dir,
    topic: str,
    project_name: str,
    *,
    script: str = "",
    render: bool = True,
    make_shorts: bool = True,
    voice_engine: str = "kokoro",
    bg_theme: str = "cosmic",
    progress_cb=None,
) -> dict:
    """Run the full episode pipeline. Returns a result dict; side-step
    failures land in result["errors"] instead of raising."""
    base = Path(base_dir)
    log = progress_cb or (lambda msg: print(f"[Pipeline] {msg}"))

    from director import generate_clips
    clips, _note = generate_clips(
        script or topic,
        instructions=topic,
        base_dir=base,
        log_cb=lambda m: log(str(m)),
    )
    clips = insert_citation_cards(clips)
    clips = apply_sim_library(clips)
    log(f"{len(clips)} clips after citation cards / sim library")

    return _run_pipeline_tail(
        base,
        topic,
        project_name,
        clips,
        script=script,
        render=render,
        make_shorts=make_shorts,
        voice_engine=voice_engine,
        bg_theme=bg_theme,
        progress_cb=progress_cb,
    )


def render_storyboard(
    base_dir,
    storyboard_path,
    project_name: str,
    *,
    title: str = "",
    render: bool = True,
    make_shorts: bool = True,
    voice_engine: str = "kokoro",
    bg_theme: str = "cosmic",
    progress_cb=None,
) -> dict:
    """Render a ready-made storyboard JSON file (list of clip dicts).

    Applies citation cards and the trusted sim library, then renders
    exactly like run_episode.
    """
    base = Path(base_dir)
    raw = json.loads(Path(storyboard_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Storyboard must be a non-empty JSON list of clips")
    from director import _normalize_clips
    clips = _normalize_clips(raw)
    if not clips:
        raise ValueError("Storyboard contained no usable clips")
    _preserve_director_fields(raw, clips)
    clips = insert_citation_cards(clips)
    clips = apply_sim_library(clips)
    topic = title or project_name.replace("_", " ").title()

    return _run_pipeline_tail(
        base,
        topic,
        project_name,
        clips,
        script="",
        render=render,
        make_shorts=make_shorts,
        voice_engine=voice_engine,
        bg_theme=bg_theme,
        progress_cb=progress_cb,
    )