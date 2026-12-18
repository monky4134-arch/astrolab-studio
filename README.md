# AstroLab Studio

A free, local astrophysics video studio. Two hand-drawn 2D characters —
**Astro** (the calm astrophysicist host) and his curious guest cast —
discuss cosmology and astronomy topics backed by NASA/ESA/arXiv
references, rendered as animated clips with voices, lip-sync, sound
effects and whiteboard sketches. No paid subscriptions: everything runs
on free local tools, with optional free-tier Gemini for script direction.

## Quick start (Windows)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

Then launch one of the two studios:

| Entry point | What it is |
| --- | --- |
| `Launch_AstroLab_Studio.bat` / `python studio_app.py` | Native desktop GUI (customtkinter), 4-step workflow |
| `launch_astrolab.bat` / `python web_studio.py` | Web UI served locally at `http://127.0.0.1:8765`, opened as an app window |
| `python render.py` | Headless CLI: renders `storyboard.json` to `output/cli_render/` |

## Configuration

Copy `.env.example` to `.env` and add a free Gemini API key if you want
AI script direction. Without a key, the director falls back to a local
Ollama model if available, or to an offline parser.

Optional local binaries/models (not in the repo, see `.gitignore`):

- Kokoro ONNX voice model under `tools/kokoro/`
- Rhubarb Lip Sync under `tools/rhubarb/` (an RMS-based fallback is built in)

## How it works

1. **Director** (`director.py`) turns a topic into a storyboard of clips
   (speaker, emotion, background, camera, SFX, citations).
2. **Voices** (`engine/voice.py`) synthesize dialogue with Kokoro or
   edge-tts; `engine/lipsync.py` derives mouth cues.
3. **Puppets** (`engine/svg_puppet.py`) render the SVG-rigged characters
   across 5 cosmic sets and 5 clip modes.
4. **Renderer** (`engine/renderer.py`) exports clips to
   `output/<project_name>/clips/` and can merge a `full_video.mp4`.

Channel identity (names, voices, personas) lives in
`channel_profile.json`; the sample storyboard is `storyboard.json`.
Design rules and architecture notes are in `PROJECT_SPEC.md`.

## Notes

- Windows is the primary target (launchers, `winsound`); the web studio
  and CLI are the most portable paths.
- `moviepy` is pinned to 1.0.3, which requires `numpy<2`.

## Episode pipeline & render queue

`pipeline_cli.py` runs an episode end to end (director script, citation
source cards, vetted sim library, render, SEO pack, thumbnails, 9:16
short) or queues several episodes for unattended rendering:

```bat
python pipeline_cli.py episode "Why time stops at a black hole" --project black_hole_time
python pipeline_cli.py queue-add "Dark matter" --project dark_matter
python pipeline_cli.py queue-run
python pipeline_cli.py short output\black_hole_time\full_video.mp4 --hook "TIME STOPS?"
```
