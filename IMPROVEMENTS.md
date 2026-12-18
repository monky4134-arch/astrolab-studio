# AstroLab Studio — Review notes & suggested additions

Deep review performed 2026-12-18. The critical fixes below were applied
in the same pass; the rest is a prioritized roadmap.

## Fixed in the 2026-12-18 pass

- **Web studio security**: `/static/` path traversal could read `.env`;
  project names could traverse outside `output/`; POST endpoints had no
  Host/Origin check (CSRF / DNS-rebinding from any open tab); custom
  music preview read arbitrary files; request bodies were unbounded.
- **API keys** were sent in URL query strings (director, voice, sketch,
  web studio, lab tools) — now `x-goog-api-key` headers everywhere.
- **Storyboard injection**: LLM/imported text reached `innerHTML`
  unescaped in the render stage and web UI; `custom_sim_code` executed
  via `new Function` — now escaped, and sim code only runs with
  `ASTROLAB_ALLOW_CUSTOM_SIM=1`.
- **Director hardening**: dangerous fields stripped from model output,
  enum whitelists, explicit bool parsing, NaN-proof delays, empty clips
  dropped, markdown fences stripped, JSON errors retried instead of
  silently falling back to the offline parser.
- **Key pool**: no sleeping inside the lock, daily-quota detection via
  `PerDay` only, failover on invalid keys (400/403).
- **Renderer**: project-name traversal rejected before any delete/write,
  ffmpeg processes cleaned up on failure, numeric clip ordering,
  concat path escaping, honest probe-failure warnings, resume checks
  clip duration, chart preview `pct`/`value` contract fixed.
- **Session safety**: atomic writes in both UIs; desktop save no longer
  erases web-only settings; save errors are shown; merge runs on a
  worker thread; `winsound`/`os.startfile` guarded cross-platform.
- **Voice/lipsync**: atomic cache writes, RMS fallback actually
  reachable, bisect mouth lookup, percentile normalization.
- README added, `numpy<2` pinned for moviepy 1.0.3, MedCase leftovers
  removed from code, smoke tests in `tests/`.

## Remaining weaknesses (next fixes, in order)

1. **Render speed ceiling**: one Playwright screenshot per frame plus
   full DOM rebuilds. Cache DOM refs, skip unchanged `innerHTML`,
   JPEG quality 85, render static cards once and repeat the frame.
   Preload whiteboard images / `await img.decode()` to kill flicker.
2. **Per-clip isolation**: all TTS prep happens before any rendering;
   one network failure at clip 30 loses everything. Prep+render per
   clip, collect errors, report partial success honestly.
3. **Two diverging UIs**: session schema, i18n and feature sets drift
   (web has NASA/SEO/thumbnail/sim; desktop has sketch hand/overlay).
   Extract a shared service layer, or declare web primary and freeze
   desktop.
4. **Fresh-clone install**: unpinned deps, missing `kivy` for
   sketch_core, Kokoro/rhubarb binaries and `playwright install`
   not automated. One `setup` script + version bounds + Python 3.10+
   declared. Verify downloaded binaries with pinned versions + SHA-256.
5. **Dead code**: `engine/animator.py`, `engine/rig.py`,
   `render_mvp.py` (broken asset paths), `_gen_tts`, duplicate
   `_strip_stage_directions` / `_parse_chart_data` / `VOICE_CONFIG`.
   Archive or delete deliberately.
6. **Asset weight**: ~53MB PNGs, ~5MB per character pose. Resize to
   render resolution and quantize/WebP; lazy-load poses.
7. **Arabic support**: TTS voices, lip-sync phonemes and caption
   timing are English-only; Arabic scripts degrade silently. Either
   warn clearly or add an Arabic voice path.
8. **YouTube pack timing**: chapters/subtitles ignore xfade trims,
   summary/end cards and resumed clips, so timestamps drift.

## Suggested additions — implemented 2026-12-18

All eight below were built the same day: `engine/pipeline.py` (+ web UI
card and `pipeline_cli.py`), `engine/shorts.py`, citation cards in the
pipeline, `engine/sim_library.py` (use `board_sim="lib:orbit"` etc.),
`engine/voice_qc.py`, `engine/render_queue.py`,
`lab_tools.render_thumbnail_variants`, and `engine/analytics.py`.
Render speed and character liveliness were also improved: DOM caching
and conditional innerHTML in the stage, JPEG 85, whiteboard image
decode-on-change, live head tilt/listener nods/anticipation squash/
mouth emphasis pulses, Ken Burns drift, background parallax, caption
word pop and sliding nameplates.

## Suggested additions (highest value first)

1. **One-click episode pipeline**: topic → director script → fact-check
   pass against NASA/arXiv citations → render → SEO pack → thumbnail,
   with a single progress view and resume. The pieces exist; the
   orchestration is the product.
2. **Shorts factory**: auto-extract the strongest 30–45s hook from a
   finished episode (peak-emphasis detection already exists in
   animator) and render 9:16 with burned captions.
3. **Citation overlay cards**: every claim gets a source card
   (paper/NASA image) generated from the citation field — trust is
   the channel's differentiator.
4. **Sim library**: replace free-form AI sim code with a vetted set of
   parameterized simulations (orbit, lensing, redshift, expansion)
   the director can only configure, never author.
5. **Voice consistency check**: loudness/pace normalization report per
   episode and automatic re-take of outlier clips.
6. **Render queue + overnight batch**: queue several episodes, render
   unattended, notify on completion; pairs with per-clip isolation.
7. **Thumbnail A/B generator**: 3 CTR variants from the episode's
   strongest frame + title, scored by simple heuristics.
8. **Channel analytics loop**: import YouTube retention data, map
   drop-off points back to clip modes/topics, feed the director.
