"""One-click episode pipeline: topic -> script -> citations -> sims ->
render -> SEO pack -> thumbnails -> short.

Every side step is isolated: a failure in SEO/thumbnail/shorts is
recorded in result["errors"] and never kills the episode.
"""
from __future__ import annotations

import copy
import json
import os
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

    The generated code comes from engine.sim_library (trusted, in-repo),
    never from the LLM, so we explicitly enable ASTROLAB_ALLOW_CUSTOM_SIM
    for the render stage. If the library module is absent, clips pass
    through unchanged.
    """
    try:
        from engine.sim_library import get_sim_code
    except Exception:
        return clips
    resolved_any = False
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
                clip["custom_sim_code"] = code
                resolved_any = True
        out.append(clip)
    if resolved_any:
        # Trusted internal code only (see docstring) — opt the stage in.
        os.environ["ASTROLAB_ALLOW_CUSTOM_SIM"] = "1"
    return out


def _atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def run_episode(base_dir, topic: str, project_name: str, *, script: str = "",
                render: bool = True, make_shorts: bool = True,
                voice_engine: str = "kokoro", bg_theme: str = "cosmic",
                progress_cb=None) -> dict:
    """Run the full episode pipeline. Returns a result dict; side-step
    failures land in result["errors"] instead of raising."""
    base = Path(base_dir)
    result: dict = {"clips_count": 0, "video": "", "seo": None,
                    "thumbnails": [], "short": "", "errors": []}
    log = progress_cb or (lambda msg: print(f"[Pipeline] {msg}"))

    def step(name, fn):
        try:
            return fn()
        except Exception as exc:
            result["errors"].append(f"{name}: {exc}")
            log(f"{name} failed: {exc}")
            return None

    # 1. Director
    from director import generate_clips
    clips, _note = generate_clips(script or topic, instructions=topic,
                                  base_dir=base, log_cb=lambda m: log(str(m)))
    clips = insert_citation_cards(clips)
    clips = apply_sim_library(clips)
    result["clips_count"] = len(clips)
    log(f"{len(clips)} clips after citation cards / sim library")

    out_root = base / "output" / project_name
    step("storyboard_save",
         lambda: _atomic_write_json(out_root / "storyboard.json", clips))

    # 2. Render
    video = out_root / "full_video.mp4"
    if render:
        def _render():
            from engine.renderer import render_project_clips
            render_project_clips(
                base_dir=base, project_name=project_name, clips=copy.deepcopy(clips),
                export_mode="both", voice_engine=voice_engine,
                include_title_card=True, include_summary_card=True,
                include_end_screen=True, episode_title=topic,
                bg_theme=bg_theme,
                progress_cb=(lambda frac, msg: log(msg)) if progress_cb else None,
            )
        step("render", _render)
    if video.is_file():
        result["video"] = str(video)

    # 3. SEO pack
    def _seo():
        from engine.lab_tools import generate_youtube_seo_pack
        pack = generate_youtube_seo_pack(topic, clips=clips, raw_script=script)
        _atomic_write_json(out_root / "seo_pack.json", pack)
        return pack
    result["seo"] = step("seo", _seo)

    # 4. Thumbnails (variants if available, else single CTR thumbnail)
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

    # 5. Short from the finished video, hooked on the strongest clip
    if make_shorts and result["video"]:
        def _short():
            from engine.shorts import make_short, pick_hook
            idx, _score = pick_hook(clips)
            hook_text = str(clips[idx].get("text") or topic)[:80]
            # Start at the hook clip if we can estimate its offset from
            # preceding clip durations; else from the top.
            start = 0.0
            return str(make_short(base, video, out_root / "short_9x16.mp4",
                                  start=start, duration=40.0,
                                  hook_text=hook_text))
        result["short"] = step("shorts", _short) or ""

    log(f"Done: video={result['video'] or '-'} short={result['short'] or '-'} "
        f"errors={len(result['errors'])}")
    return result


def render_storyboard(base_dir, storyboard_path, project_name: str, *,
                      title: str = "", render: bool = True,
                      make_shorts: bool = True,
                      voice_engine: str = "kokoro",
                      bg_theme: str = "cosmic",
                      progress_cb=None) -> dict:
    """Render a ready-made storyboard JSON file (list of clip dicts).

    Applies citation cards and the trusted sim library, then renders
    exactly like run_episode. This is the entry point for director
    storyboards authored outside the studio.
    """
    base = Path(base_dir)
    raw = json.loads(Path(storyboard_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Storyboard must be a non-empty JSON list of clips")
    from director import _normalize_clips
    clips = _normalize_clips(raw)
    if not clips:
        raise ValueError("Storyboard contained no usable clips")
    # Preserve director fields normalization may drop but renderer uses
    for src, dst in zip(raw, clips):
        for key in ("director_instructions",):
            if isinstance(src, dict) and src.get(key):
                dst[key] = src[key]
    clips = insert_citation_cards(clips)
    clips = apply_sim_library(clips)
    topic = title or project_name.replace("_", " ").title()

    result: dict = {"clips_count": len(clips), "video": "", "seo": None,
                    "thumbnails": [], "short": "", "errors": []}
    log = progress_cb or (lambda msg: print(f"[Pipeline] {msg}"))

    def step(name, fn):
        try:
            return fn()
        except Exception as exc:
            result["errors"].append(f"{name}: {exc}")
            log(f"{name} failed: {exc}")
            return None

    out_root = base / "output" / project_name
    step("storyboard_save",
         lambda: _atomic_write_json(out_root / "storyboard.json", clips))
    video = out_root / "full_video.mp4"
    if render:
        def _render():
            from engine.renderer import render_project_clips
            render_project_clips(
                base_dir=base, project_name=project_name,
                clips=copy.deepcopy(clips), export_mode="both",
                voice_engine=voice_engine, include_title_card=True,
                include_summary_card=True, include_end_screen=True,
                episode_title=topic, bg_theme=bg_theme,
                progress_cb=(lambda frac, msg: log(msg)) if progress_cb else None,
            )
        step("render", _render)
    if video.is_file():
        result["video"] = str(video)

    def _seo():
        from engine.lab_tools import generate_youtube_seo_pack
        pack = generate_youtube_seo_pack(topic, clips=clips, raw_script="")
        _atomic_write_json(out_root / "seo_pack.json", pack)
        return pack
    result["seo"] = step("seo", _seo)

    def _thumbs():
        import engine.lab_tools as lab
        paths = lab.render_thumbnail_variants(out_root, topic, bg_theme=bg_theme)
        return [str(p) for p in paths]
    result["thumbnails"] = step("thumbnails", _thumbs) or []

    if make_shorts and result["video"]:
        def _short():
            from engine.shorts import make_short, pick_hook
            idx, _score = pick_hook(clips)
            hook_text = str(clips[idx].get("text") or topic)[:80]
            return str(make_short(base, video, out_root / "short_9x16.mp4",
                                  start=0.0, duration=40.0,
                                  hook_text=hook_text))
        result["short"] = step("shorts", _short) or ""
    log(f"Done: {result['clips_count']} clips, video={result['video'] or '-'}")
    return result
