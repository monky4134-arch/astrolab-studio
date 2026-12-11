# Astrophysics Video Agent — Project Specification (v7: AstroLab Studio)

## Project Concept & Style
- **Format**: Two ultra-minimalist 2D hand-drawn black-ink characters discussing mind-bending astrophysics, cosmology, and astronomy topics backed by NASA/ESA/arXiv references:
  - `Astro` (internal key `doc`): Calm, knowledgeable astrophysicist with round glasses, neat side-parted hair, observatory lanyard, and ringed-planet/atom chest badge (`#3B5B92` / `#E9C46A`).
  - `Friend`: Curious, skeptical, humorous sidekick with messy 3-tuft hair and no glasses.
- **Visual Style**: Hybrid Warm Cream Paper Doodle Studio (`#F6F1E5`) + Cosmic Astrophysics sets (`observatory_lounge`, `astro_whiteboard`, `star_map_board`, `physics_chalkboard`, `deep_space_stage`), restrained cosmic accent colors (`#3B5B92`, `#E9C46A`, `#18243E`), and subtle 2D line boil.
- **Permanent TTS Dialogue Rule**: Never write literal laughter like `"Ha ha ha"` in TTS dialogue; express humor through natural wording + `laughing` eye/head rig animation.
- **Zero Paid Subscriptions**: 100% free local tools (`kokoro-onnx`, `edge-tts`, `rhubarb-lip-sync`, `playwright` + Chromium, `customtkinter`, `moviepy==1.0.3`, `pillow`, `numpy`).

---

## Architecture (Version 7 — AstroLab Studio)
- `engine/svg_puppet.py`:
  - Faithful SVG bone rigs for `Astro` and `Friend` with expressive cartoon hands and 9 smooth-interpolated reactions.
  - 5 Astrophysics backgrounds: `observatory_lounge`, `astro_whiteboard`, `star_map_board`, `physics_chalkboard`, `deep_space_stage`.
  - 5 clip modes: `two_shot`, `whiteboard_ref`, `whiteboard_sketch`, `solo_focus`, `floating_overlay`.
- `engine/renderer.py`:
  - Batch clip export to `output/<project_name>/clips/` + optional `full_video.mp4` concatenation.
- `director.py`:
  - Standalone AI Director tailored for Astrophysics & Astronomy supporting **Gemini Free API**, local **Ollama**, or offline parser fallback.
- `studio_app.py`:
  - Native dark-themed Windows desktop GUI (`customtkinter`) — **AstroLab Studio**.
