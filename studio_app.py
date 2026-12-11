"""
AstroLab Studio v7 — Native Dark-Themed Windows Desktop GUI (customtkinter).
- 5 Rich Astrophysics & Doodle Backgrounds (observatory_lounge, astro_whiteboard, star_map_board, physics_chalkboard, deep_space_stage)
- Flexible Export Mode (Separate Clips Only, Full Merged Video Only, Both) + 1-Click Merge Button
- Board Media (Image / Video) + Board Reveal Delay + zoom_to_board Camera
- Dynamic Gemini Model Selector + Per-Character Kokoro Voice Picker & Audition + Live Log
"""
import json
import os
import queue
import threading
import winsound
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from engine.proc_utils import install_silent_subprocess_patch

install_silent_subprocess_patch()

from director import generate_clips, get_available_gemini_models
from engine.gemini_keys import get_key_pool
from engine.renderer import merge_project_clips, render_project_clips
from engine.sketch_animator import generate_astro_sketch_image
from engine.svg_puppet import (
    GUEST_CAST,
    GUEST_LABEL_TO_ID,
    GUEST_LABELS,
    HOST_PROFILE,
    PROP_ICONS,
    get_guest_info,
    normalize_guest_id,
)
from engine.voice import (
    KOKORO_VOICE_OPTIONS,
    get_kokoro_option_for_voice,
    load_channel_profile,
    parse_kokoro_voice_id,
    preview_kokoro_voice,
)

BASE_DIR = Path(__file__).resolve().parent

CLIP_GUEST_OPTIONS = ["(Episode Default)"] + GUEST_LABELS

MODES = ["two_shot", "whiteboard_ref", "whiteboard_sketch", "solo_focus", "chapter_card", "floating_overlay"]
ACADEMIC_LEVELS = ["University Documentary", "General Edutainment"]
SKETCH_STYLES = ["diagram", "photo"]
BACKGROUNDS = ["observatory_lounge", "astro_whiteboard", "star_map_board", "physics_chalkboard", "deep_space_stage"]
EMOTIONS = ["neutral", "playful", "sarcastic", "angry", "shocked", "laughing", "facepalm", "skeptical", "confused"]
SFX_OPTIONS = ["", "pop", "whoosh", "ding", "cosmic_boom", "sparkle", "sci_fi_blip", "chalk", "boing"]
CAMERAS = ["auto_speaker_focus", "none", "slow_zoom_in", "focus_speaker", "zoom_to_board"]
MOVE_ACTIONS = ["none", "walk_to_board", "step_forward", "step_back"]
OVERLAY_FORMATS = ["green_screen", "transparent"]
EXPORT_MODES = ["Separate Clips Only", "Full Merged Video Only", "Both (Clips + Full Video)"]
EXPORT_MAP = {
    "Separate Clips Only": "separate",
    "Full Merged Video Only": "full_only",
    "Both (Clips + Full Video)": "both",
}


class AstroLabStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("AstroLab Studio v9 — University Astrophysics Documentary Pipeline")
        self.geometry("1420x880")
        self.minsize(1180, 720)

        self.clips: list[dict] = []
        self.selected_idx: int | None = None
        self._clip_buttons: list[ctk.CTkButton] = []
        self._director_running = False
        self._ui_queue: queue.Queue = queue.Queue()

        self._build_ui()
        self._load_default_storyboard()
        self.after(100, self._poll_ui_queue)
        threading.Thread(target=self._populate_gemini_models, daemon=True).start()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=3)
        self.grid_columnconfigure(2, weight=4)
        self.grid_rowconfigure(0, weight=1)

        # --- PANEL 1: Script & AI Director ---
        p1 = ctk.CTkFrame(self, corner_radius=10)
        p1.grid(row=0, column=0, padx=(12, 6), pady=12, sticky="nsew")
        p1.grid_rowconfigure(3, weight=1)
        p1.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(p1, text="1. Script & AI Director", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, padx=12, pady=(12, 6), sticky="w"
        )

        proj_row = ctk.CTkFrame(p1, fg_color="transparent")
        proj_row.grid(row=1, column=0, padx=12, pady=4, sticky="ew")
        proj_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(proj_row, text="Project:").grid(row=0, column=0, padx=(0, 8))
        self.project_entry = ctk.CTkEntry(proj_row)
        self.project_entry.insert(0, "astro_demo")
        self.project_entry.grid(row=0, column=1, sticky="ew")

        ctk.CTkLabel(p1, text="Raw Dialogue / Astrophysics Script:").grid(row=2, column=0, padx=12, pady=(8, 2), sticky="w")
        self.script_box = ctk.CTkTextbox(p1, wrap="word")
        self.script_box.grid(row=3, column=0, padx=12, pady=4, sticky="nsew")
        self.script_box.insert(
            "1.0",
            "Astro: Welcome back to AstroLab! Today we explore how general relativity defines the exact boundary of a black hole.\n"
            "Dr. Nova: When a massive star collapses past its Schwarzschild radius, the escape velocity exceeds the speed of light and an event horizon forms.\n"
            "Astro: How does that compare to the escape velocity of Earth, the Sun, or even a neutron star?\n"
            "Dr. Nova: Earth needs just eleven kilometers per second, a neutron star requires half the speed of light, and at the horizon nothing escapes—confirmed directly by the Event Horizon Telescope.\n",
        )

        ctk.CTkLabel(p1, text="Director Instructions:").grid(row=4, column=0, padx=12, pady=(8, 2), sticky="w")
        self.inst_entry = ctk.CTkEntry(p1, placeholder_text="e.g., Start on physics_chalkboard with zoom_to_board...")
        self.inst_entry.grid(row=5, column=0, padx=12, pady=4, sticky="ew")

        backend_row = ctk.CTkFrame(p1, fg_color="transparent")
        backend_row.grid(row=6, column=0, padx=12, pady=(8, 4), sticky="ew")
        backend_row.grid_columnconfigure(1, weight=1)
        self.backend_var = ctk.StringVar(value="gemini")
        ctk.CTkOptionMenu(backend_row, values=["gemini", "ollama", "offline"], variable=self.backend_var, width=95).grid(
            row=0, column=0, padx=(0, 6), sticky="w"
        )
        self.gemini_model_var = ctk.StringVar(value="Auto (Latest Flash)")
        self.gemini_model_menu = ctk.CTkOptionMenu(
            backend_row, values=["Auto (Latest Flash)"], variable=self.gemini_model_var
        )
        self.gemini_model_menu.grid(row=0, column=1, sticky="ew")

        director_row = ctk.CTkFrame(p1, fg_color="transparent")
        director_row.grid(row=7, column=0, padx=12, pady=(4, 6), sticky="ew")
        director_row.grid_columnconfigure(0, weight=1)
        self.btn_run_director = ctk.CTkButton(
            director_row, text="Run AI Director", command=self._run_director, fg_color="#3A7CA5"
        )
        self.btn_run_director.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.offline_fast_var = ctk.BooleanVar(value=False)
        self.offline_fast_chk = ctk.CTkCheckBox(
            director_row, text="Offline Fast Split (Skip AI)", variable=self.offline_fast_var
        )
        self.offline_fast_chk.grid(row=0, column=1, sticky="e")

        voice_row = ctk.CTkFrame(p1, fg_color="transparent")
        voice_row.grid(row=8, column=0, padx=12, pady=(2, 4), sticky="ew")
        voice_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(voice_row, text="Render Mode:").grid(row=0, column=0, padx=(0, 8))
        self.voice_engine_menu = ctk.CTkOptionMenu(
            voice_row,
            values=[
                "Kokoro Local (Offline High-Realism)",
                "Draft Mode (Edge TTS - Fast/Free)",
                "Final Mode (Locked Gemini Voices)",
            ],
        )
        self.voice_engine_menu.set("Kokoro Local (Offline High-Realism)")
        self.voice_engine_menu.grid(row=0, column=1, sticky="ew")

        # Documentary Episode Cast & Academic Level Controls
        guest_row = ctk.CTkFrame(p1, fg_color="transparent")
        guest_row.grid(row=9, column=0, padx=12, pady=(4, 2), sticky="ew")
        guest_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(guest_row, text="Episode Guest:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.episode_guest_menu = ctk.CTkOptionMenu(
            guest_row, values=GUEST_LABELS, command=self._on_episode_guest_changed
        )
        self.episode_guest_menu.set(GUEST_CAST["dr_nova"]["label"])
        self.episode_guest_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.lock_guest_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            guest_row, text="Lock 1 Guest", variable=self.lock_guest_var, width=96, command=self._refresh_clip_list
        ).grid(row=0, column=2)

        acad_row = ctk.CTkFrame(p1, fg_color="transparent")
        acad_row.grid(row=10, column=0, padx=12, pady=2, sticky="ew")
        acad_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(acad_row, text="Academic Style:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.academic_level_menu = ctk.CTkOptionMenu(acad_row, values=ACADEMIC_LEVELS)
        self.academic_level_menu.set("University Documentary")
        self.academic_level_menu.grid(row=0, column=1, sticky="ew")

        # Kokoro Per-Character Voice Pickers + Instant Audition Buttons
        doc_v_row = ctk.CTkFrame(p1, fg_color="transparent")
        doc_v_row.grid(row=11, column=0, padx=12, pady=2, sticky="ew")
        doc_v_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(doc_v_row, text="Host Voice:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.doc_voice_menu = ctk.CTkOptionMenu(doc_v_row, values=KOKORO_VOICE_OPTIONS)
        self.doc_voice_menu.set(get_kokoro_option_for_voice(HOST_PROFILE["kokoro_voice"]))
        self.doc_voice_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.btn_test_doc = ctk.CTkButton(
            doc_v_row, text="▶", width=36, fg_color="#2A9D8F", command=lambda: self._preview_voice("doc")
        )
        self.btn_test_doc.grid(row=0, column=2)

        fr_v_row = ctk.CTkFrame(p1, fg_color="transparent")
        fr_v_row.grid(row=12, column=0, padx=12, pady=2, sticky="ew")
        fr_v_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(fr_v_row, text="Guest Voice:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.friend_voice_menu = ctk.CTkOptionMenu(fr_v_row, values=KOKORO_VOICE_OPTIONS)
        self.friend_voice_menu.set(get_kokoro_option_for_voice(GUEST_CAST["dr_nova"]["kokoro_voice"]))
        self.friend_voice_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.btn_test_friend = ctk.CTkButton(
            fr_v_row, text="▶", width=36, fg_color="#2A9D8F", command=lambda: self._preview_voice("friend")
        )
        self.btn_test_friend.grid(row=0, column=2)

        self.show_nameplates_var = ctk.BooleanVar(value=False)
        self.show_captions_var = ctk.BooleanVar(value=True)
        self.bg_music_var = ctk.BooleanVar(value=True)
        self.smooth_trans_var = ctk.BooleanVar(value=True)
        self.title_card_var = ctk.BooleanVar(value=True)
        self.chapter_bar_var = ctk.BooleanVar(value=True)
        self.summary_card_var = ctk.BooleanVar(value=True)

        polish_row1 = ctk.CTkFrame(p1, fg_color="transparent")
        polish_row1.grid(row=13, column=0, padx=12, pady=(4, 2), sticky="ew")
        ctk.CTkCheckBox(polish_row1, text="Captions", variable=self.show_captions_var).pack(side="left", padx=(0, 8))
        ctk.CTkCheckBox(polish_row1, text="Chapter Bar", variable=self.chapter_bar_var).pack(side="left", padx=(0, 8))
        ctk.CTkCheckBox(polish_row1, text="Title Card", variable=self.title_card_var).pack(side="left", padx=(0, 8))
        ctk.CTkCheckBox(polish_row1, text="Recap Card", variable=self.summary_card_var).pack(side="left")

        polish_row2 = ctk.CTkFrame(p1, fg_color="transparent")
        polish_row2.grid(row=14, column=0, padx=12, pady=2, sticky="ew")
        ctk.CTkCheckBox(polish_row2, text="Space Music", variable=self.bg_music_var).pack(side="left", padx=(0, 8))
        ctk.CTkCheckBox(polish_row2, text="Crossfades", variable=self.smooth_trans_var).pack(side="left", padx=(0, 8))
        ctk.CTkCheckBox(polish_row2, text="Nameplates", variable=self.show_nameplates_var).pack(side="left")

        title_row = ctk.CTkFrame(p1, fg_color="transparent")
        title_row.grid(row=15, column=0, padx=12, pady=2, sticky="ew")
        title_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(title_row, text="Episode Title:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.ep_title_entry = ctk.CTkEntry(title_row, placeholder_text="e.g., Event Horizons & Relativity")
        self.ep_title_entry.insert(0, "Event Horizons & Relativity")
        self.ep_title_entry.grid(row=0, column=1, sticky="ew")

        music_row = ctk.CTkFrame(p1, fg_color="transparent")
        music_row.grid(row=16, column=0, padx=12, pady=(2, 12), sticky="ew")
        music_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(music_row, text="Music Bed:", width=92, anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.bg_music_entry = ctk.CTkEntry(music_row, placeholder_text="Built-in Space Ambient (or Browse .mp3/.wav)")
        self.bg_music_entry.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        ctk.CTkButton(music_row, text="Browse", width=64, command=self._browse_music).grid(row=0, column=2)

        # --- PANEL 2: Interactive Clip List ---
        p2 = ctk.CTkFrame(self, corner_radius=10)
        p2.grid(row=0, column=1, padx=6, pady=12, sticky="nsew")
        p2.grid_rowconfigure(1, weight=1)
        p2.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(p2, text="2. Storyboard Clips", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, padx=12, pady=(12, 6), sticky="w"
        )
        self.clip_scroll = ctk.CTkScrollableFrame(p2)
        self.clip_scroll.grid(row=1, column=0, padx=10, pady=6, sticky="nsew")
        self.clip_scroll.grid_columnconfigure(0, weight=1)

        btn_bar = ctk.CTkFrame(p2, fg_color="transparent")
        btn_bar.grid(row=2, column=0, padx=10, pady=(4, 12), sticky="ew")
        ctk.CTkButton(btn_bar, text="+ Add Clip", width=100, command=self._add_clip).pack(side="left", padx=4)
        ctk.CTkButton(btn_bar, text="Save JSON", width=100, command=self._save_json).pack(side="left", padx=4)

        # --- PANEL 3: Clip Inspector, Export Mode, Merge & Live Log ---
        p3 = ctk.CTkScrollableFrame(self, corner_radius=10)
        p3.grid(row=0, column=2, padx=(6, 12), pady=12, sticky="nsew")
        p3.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(p3, text="3. Clip Inspector & Render", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, columnspan=2, padx=12, pady=(10, 6), sticky="w"
        )

        self.mode_menu = ctk.CTkOptionMenu(p3, values=MODES, command=self._on_mode_changed)
        self.bg_menu = ctk.CTkOptionMenu(p3, values=BACKGROUNDS)
        self.speaker_menu = ctk.CTkOptionMenu(p3, values=["host (Astro)", "guest"])
        self.clip_guest_menu = ctk.CTkOptionMenu(p3, values=CLIP_GUEST_OPTIONS)
        self.doc_em_menu = ctk.CTkOptionMenu(p3, values=EMOTIONS)
        self.fr_em_menu = ctk.CTkOptionMenu(p3, values=EMOTIONS)
        self.sfx_menu = ctk.CTkOptionMenu(p3, values=SFX_OPTIONS)
        self.prop_icon_menu = ctk.CTkOptionMenu(p3, values=PROP_ICONS)
        self.cam_menu = ctk.CTkOptionMenu(p3, values=CAMERAS)
        self.move_menu = ctk.CTkOptionMenu(p3, values=MOVE_ACTIONS)
        self.sketch_style_menu = ctk.CTkOptionMenu(p3, values=SKETCH_STYLES)
        self.overlay_menu = ctk.CTkOptionMenu(p3, values=OVERLAY_FORMATS)
        self.show_hand_var = ctk.BooleanVar(value=True)
        self.reveal_color_var = ctk.BooleanVar(value=True)
        self.clip_nameplate_var = ctk.BooleanVar(value=True)

        fields = [
            ("Clip Mode:", self.mode_menu),
            ("Background:", self.bg_menu),
            ("Speaker:", self.speaker_menu),
            ("Clip Guest:", self.clip_guest_menu),
            ("Host Emotion:", self.doc_em_menu),
            ("Guest Emotion:", self.fr_em_menu),
            ("SFX:", self.sfx_menu),
            ("Pop-up Icon:", self.prop_icon_menu),
            ("Camera:", self.cam_menu),
            ("Move Action:", self.move_menu),
            ("Sketch Style:", self.sketch_style_menu),
            ("Overlay Format:", self.overlay_menu),
        ]
        for r_idx, (label, widget) in enumerate(fields, start=1):
            ctk.CTkLabel(p3, text=label).grid(row=r_idx, column=0, padx=10, pady=3, sticky="w")
            widget.grid(row=r_idx, column=1, padx=10, pady=3, sticky="ew")

        sketch_chk_row = ctk.CTkFrame(p3, fg_color="transparent")
        sketch_chk_row.grid(row=13, column=0, columnspan=2, padx=10, pady=2, sticky="ew")
        ctk.CTkCheckBox(sketch_chk_row, text="Show Drawing Hand", variable=self.show_hand_var).pack(side="left", padx=(0, 12))
        ctk.CTkCheckBox(sketch_chk_row, text="Reveal Color", variable=self.reveal_color_var).pack(side="left", padx=(0, 12))
        ctk.CTkCheckBox(sketch_chk_row, text="Clip Nameplate", variable=self.clip_nameplate_var).pack(side="left")

        ctk.CTkLabel(p3, text="Whiteboard / Equations:").grid(row=14, column=0, padx=10, pady=3, sticky="w")
        self.wb_entry = ctk.CTkEntry(p3, placeholder_text="Title\\n$$r_s = \\frac{2GM}{c^2}$$")
        self.wb_entry.grid(row=14, column=1, padx=10, pady=3, sticky="ew")

        ctk.CTkLabel(p3, text="Chapter / Citation:").grid(row=15, column=0, padx=10, pady=3, sticky="w")
        acad_meta_row = ctk.CTkFrame(p3, fg_color="transparent")
        acad_meta_row.grid(row=15, column=1, padx=10, pady=3, sticky="ew")
        acad_meta_row.grid_columnconfigure(0, weight=2)
        acad_meta_row.grid_columnconfigure(1, weight=3)
        self.chapter_entry = ctk.CTkEntry(acad_meta_row, placeholder_text="01. Phenomenon")
        self.chapter_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.citation_entry = ctk.CTkEntry(acad_meta_row, placeholder_text="Ref: Einstein (1915)")
        self.citation_entry.grid(row=0, column=1, sticky="ew")

        ctk.CTkLabel(p3, text="Data Chart (Label:Val | ...):").grid(row=16, column=0, padx=10, pady=3, sticky="w")
        self.chart_entry = ctk.CTkEntry(p3, placeholder_text="Earth: 11.2 km/s | Sun: 618 km/s | Neutron Star: 150000 km/s")
        self.chart_entry.grid(row=16, column=1, padx=10, pady=3, sticky="ew")

        ctk.CTkLabel(p3, text="Board Media (Image / Video):").grid(row=17, column=0, padx=10, pady=3, sticky="w")
        img_row = ctk.CTkFrame(p3, fg_color="transparent")
        img_row.grid(row=17, column=1, padx=10, pady=3, sticky="ew")
        img_row.grid_columnconfigure(0, weight=1)
        self.img_entry = ctk.CTkEntry(img_row)
        self.img_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(img_row, text="Browse", width=66, command=self._browse_media).grid(row=0, column=1, padx=(0, 6))
        self.btn_gen_sketch = ctk.CTkButton(
            img_row, text="Generate Sketch", width=116, fg_color="#6C5CE7", command=self._generate_sketch_now
        )
        self.btn_gen_sketch.grid(row=0, column=2)

        ctk.CTkLabel(p3, text="Board Reveal Delay (sec):").grid(row=18, column=0, padx=10, pady=3, sticky="w")
        self.delay_entry = ctk.CTkEntry(p3, placeholder_text="0.0 (e.g. 1.5 for zoom_to_board)")
        self.delay_entry.grid(row=18, column=1, padx=10, pady=3, sticky="ew")

        ctk.CTkLabel(p3, text="Custom Audio (.wav/.mp3):").grid(row=19, column=0, padx=10, pady=3, sticky="w")
        aud_row = ctk.CTkFrame(p3, fg_color="transparent")
        aud_row.grid(row=19, column=1, padx=10, pady=3, sticky="ew")
        aud_row.grid_columnconfigure(0, weight=1)
        self.custom_audio_entry = ctk.CTkEntry(aud_row, placeholder_text="Optional: overrides TTS")
        self.custom_audio_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(aud_row, text="Browse", width=70, command=self._browse_audio).grid(row=0, column=1)

        ctk.CTkLabel(p3, text="Dialogue Text:").grid(row=20, column=0, padx=10, pady=(6, 2), sticky="nw")
        self.clip_text_box = ctk.CTkTextbox(p3, height=74, wrap="word")
        self.clip_text_box.grid(row=20, column=1, padx=10, pady=3, sticky="ew")

        ctk.CTkButton(p3, text="Apply Changes to Clip", command=self._apply_clip_edits).grid(
            row=21, column=0, columnspan=2, padx=10, pady=(6, 10), sticky="ew"
        )

        # Export Mode Selector
        ctk.CTkLabel(p3, text="Export Mode:").grid(row=22, column=0, padx=10, pady=3, sticky="w")
        self.export_menu = ctk.CTkOptionMenu(p3, values=EXPORT_MODES)
        self.export_menu.set("Both (Clips + Full Video)")
        self.export_menu.grid(row=22, column=1, padx=10, pady=3, sticky="ew")

        # Render Buttons
        render_row = ctk.CTkFrame(p3, fg_color="transparent")
        render_row.grid(row=23, column=0, columnspan=2, padx=10, pady=(6, 4), sticky="ew")
        render_row.grid_columnconfigure(0, weight=1)
        render_row.grid_columnconfigure(1, weight=1)
        self.btn_render_one = ctk.CTkButton(
            render_row, text="Render Selected Clip", command=lambda: self._start_render(selected_only=True)
        )
        self.btn_render_one.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self.btn_render_all = ctk.CTkButton(
            render_row, text="Render All Clips", fg_color="#2A9D8F", command=lambda: self._start_render(selected_only=False)
        )
        self.btn_render_all.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # Dedicated 1-Click Merge Button + Open Clips Folder
        merge_row = ctk.CTkFrame(p3, fg_color="transparent")
        merge_row.grid(row=24, column=0, columnspan=2, padx=10, pady=4, sticky="ew")
        merge_row.grid_columnconfigure(0, weight=2)
        merge_row.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(
            merge_row, text="Merge All Clips into Full Video", fg_color="#E76F51", command=self._merge_now
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ctk.CTkButton(
            merge_row, text="Open Clips", fg_color="#444444", command=self._open_clips_folder
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(p3)
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=25, column=0, columnspan=2, padx=10, pady=(6, 4), sticky="ew")

        ctk.CTkLabel(p3, text="Live Log:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=26, column=0, columnspan=2, padx=10, pady=(4, 0), sticky="w"
        )
        self.log_box = ctk.CTkTextbox(p3, height=110, wrap="word")
        self.log_box.grid(row=27, column=0, columnspan=2, padx=10, pady=(2, 10), sticky="ew")
        prof = load_channel_profile(BASE_DIR)
        key_cnt = get_key_pool(BASE_DIR).count
        self._log(
            f"AstroLab Studio v9 ready | University Documentary Mode | 1-Guest Lock ON | "
            f"Host=Astro ({HOST_PROFILE['kokoro_voice']}) | {key_cnt} Gemini key(s) loaded."
        )

    def _poll_ui_queue(self) -> None:
        """Drain thread-safe UI queue on the main Tkinter thread every 50ms."""
        try:
            while True:
                kind, payload = self._ui_queue.get_nowait()
                if kind == "log":
                    self.log_box.insert("end", f"{payload}\n")
                    self.log_box.see("end")
                elif kind == "call":
                    payload()
        except queue.Empty:
            pass
        finally:
            self.after(50, self._poll_ui_queue)

    def _log(self, msg: str) -> None:
        if threading.current_thread() is threading.main_thread():
            self.log_box.insert("end", f"{msg}\n")
            self.log_box.see("end")
        else:
            self._ui_queue.put(("log", str(msg)))

    def _preview_voice(self, speaker: str) -> None:
        menu = self.doc_voice_menu if speaker == "doc" else self.friend_voice_menu
        btn = self.btn_test_doc if speaker == "doc" else self.btn_test_friend
        voice_label = menu.get()
        voice_id = parse_kokoro_voice_id(voice_label)
        btn.configure(state="disabled", text="...")
        self._log(f"[Kokoro Preview] Synthesizing {speaker} sample ({voice_id})...")

        def worker() -> None:
            try:
                wav_path = preview_kokoro_voice(voice_label, speaker, BASE_DIR)
                try:
                    winsound.PlaySound(None, winsound.SND_PURGE)
                    winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    os.startfile(str(wav_path))
                self._log(f"[Kokoro Preview] Playing {speaker} = {voice_id}")
            except Exception as exc:
                self._log(f"[Kokoro Preview Error] {exc}")
            finally:
                self._ui_queue.put(("call", lambda b=btn: b.configure(state="normal", text="▶")))

        threading.Thread(target=worker, daemon=True).start()

    def _populate_gemini_models(self) -> None:
        try:
            models = get_available_gemini_models(BASE_DIR)
            if models:
                options = ["Auto (Latest Flash)"] + models[:15]
                self._ui_queue.put(("call", lambda opts=options: self.gemini_model_menu.configure(values=opts)))
        except Exception:
            pass

    def _load_default_storyboard(self) -> None:
        sb = BASE_DIR / "storyboard.json"
        if sb.exists():
            try:
                raw = json.loads(sb.read_text(encoding="utf-8"))
                self.clips = []
                for item in raw:
                    c = dict(item)
                    if "mode" not in c:
                        c["mode"] = "whiteboard_ref" if c.get("layout") == "whiteboard" else "two_shot"
                    if "background" not in c:
                        c["background"] = (
                            "astro_whiteboard"
                            if c["mode"] in ("whiteboard_ref", "whiteboard_sketch")
                            else "observatory_lounge"
                        )
                    self.clips.append(c)
                self._refresh_clip_list()
                if self.clips:
                    self._select_clip(0)
            except Exception:
                pass

    def _get_episode_guest_id(self) -> str:
        return normalize_guest_id(self.episode_guest_menu.get(), fallback="dr_nova")

    def _on_episode_guest_changed(self, selected_label: str) -> None:
        gid = normalize_guest_id(selected_label, fallback="dr_nova")
        info = get_guest_info(gid)
        self.friend_voice_menu.set(get_kokoro_option_for_voice(info["kokoro_voice"]))
        self._refresh_clip_list()
        self._log(f"[Cast] Episode Guest set to {info['label']} (Voice: {info['kokoro_voice']})")

    def _refresh_clip_list(self) -> None:
        for b in self._clip_buttons:
            b.destroy()
        self._clip_buttons.clear()

        ep_guest = self._get_episode_guest_id()
        lock_guest = bool(self.lock_guest_var.get())
        for idx, c in enumerate(self.clips):
            preview = (c.get("text") or "")[:38]
            mode_lbl = c.get("mode") or "two_shot"
            if (c.get("speaker") or "doc") == "doc":
                spk_lbl = "Astro"
            else:
                gid = ep_guest if lock_guest else normalize_guest_id(c.get("guest"), fallback=ep_guest)
                spk_lbl = get_guest_info(gid)["name"].title()
            label = f"#{idx+1:02d} [{mode_lbl}] {spk_lbl}: {preview}..."
            btn = ctk.CTkButton(
                self.clip_scroll,
                text=label,
                anchor="w",
                fg_color="#3A7CA5" if idx == self.selected_idx else "#2B2B2B",
                command=lambda i=idx: self._select_clip(i),
            )
            btn.grid(row=idx, column=0, padx=4, pady=3, sticky="ew")
            self._clip_buttons.append(btn)

    def _select_clip(self, idx: int) -> None:
        if self.selected_idx is not None and self.selected_idx != idx and 0 <= self.selected_idx < len(self.clips):
            self._apply_clip_edits(silent=True)
        self.selected_idx = idx
        c = self.clips[idx]
        mode_val = (c.get("mode") or "two_shot")
        self.mode_menu.set(mode_val if mode_val in MODES else "two_shot")
        default_bg = "astro_whiteboard" if mode_val in ("whiteboard_ref", "whiteboard_sketch") else "observatory_lounge"
        bg_val = c.get("background") or default_bg
        self.bg_menu.set(bg_val if bg_val in BACKGROUNDS else default_bg)
        spk_val = c.get("speaker") or "doc"
        self.speaker_menu.set("guest" if spk_val == "friend" else "host (Astro)")
        clip_guest_raw = (c.get("guest") or "").strip()
        if clip_guest_raw and clip_guest_raw in GUEST_CAST:
            self.clip_guest_menu.set(GUEST_CAST[clip_guest_raw]["label"])
        else:
            self.clip_guest_menu.set("(Episode Default)")
        doc_em = c.get("doc_emotion") or "neutral"
        self.doc_em_menu.set(doc_em if doc_em in EMOTIONS else "neutral")
        fr_em = c.get("friend_emotion") or "neutral"
        self.fr_em_menu.set(fr_em if fr_em in EMOTIONS else "neutral")
        sfx_val = c.get("sfx") or ""
        self.sfx_menu.set(sfx_val if sfx_val in SFX_OPTIONS else "")
        prop_val = c.get("prop_icon") or ""
        self.prop_icon_menu.set(prop_val if prop_val in PROP_ICONS else "")
        cam_val = c.get("camera") or "auto_speaker_focus"
        self.cam_menu.set(cam_val if cam_val in CAMERAS else "auto_speaker_focus")
        mv_val = c.get("move_action") or "none"
        self.move_menu.set(mv_val if mv_val in MOVE_ACTIONS else "none")
        sk_val = c.get("sketch_style") or "diagram"
        self.sketch_style_menu.set(sk_val if sk_val in SKETCH_STYLES else "diagram")
        self.show_hand_var.set(bool(True if c.get("show_hand") is None else c.get("show_hand")))
        self.reveal_color_var.set(bool(True if c.get("reveal_color") is None else c.get("reveal_color")))
        self.clip_nameplate_var.set(bool(True if c.get("show_nameplate") is None else c.get("show_nameplate")))
        ov_val = c.get("overlay_format") or "green_screen"
        self.overlay_menu.set(ov_val if ov_val in OVERLAY_FORMATS else "green_screen")
        self.wb_entry.delete(0, "end")
        self.wb_entry.insert(0, str(c.get("whiteboard_text") or "").replace("\n", "\\n"))
        self.chapter_entry.delete(0, "end")
        self.chapter_entry.insert(0, str(c.get("chapter") or ""))
        self.citation_entry.delete(0, "end")
        self.citation_entry.insert(0, str(c.get("citation") or ""))
        self.chart_entry.delete(0, "end")
        self.chart_entry.insert(0, str(c.get("chart_data") or ""))
        self.img_entry.delete(0, "end")
        self.img_entry.insert(0, c.get("whiteboard_image") or "")
        self.delay_entry.delete(0, "end")
        self.delay_entry.insert(0, str(c.get("board_reveal_delay") or 0.0))
        self.custom_audio_entry.delete(0, "end")
        self.custom_audio_entry.insert(0, c.get("custom_audio") or "")
        self.clip_text_box.delete("1.0", "end")
        self.clip_text_box.insert("1.0", c.get("text") or "")
        self._refresh_clip_list()

    def _on_mode_changed(self, value: str) -> None:
        if value == "whiteboard_sketch":
            self.bg_menu.set("astro_whiteboard")

    def _apply_clip_edits(self, silent: bool = False) -> None:
        if self.selected_idx is None or self.selected_idx >= len(self.clips):
            return
        c = self.clips[self.selected_idx]
        c["mode"] = self.mode_menu.get()
        c["background"] = self.bg_menu.get()
        c["speaker"] = "friend" if self.speaker_menu.get() == "guest" else "doc"
        cg_val = self.clip_guest_menu.get()
        c["guest"] = "" if cg_val == "(Episode Default)" else GUEST_LABEL_TO_ID.get(cg_val, "")
        c["doc_emotion"] = self.doc_em_menu.get()
        c["friend_emotion"] = self.fr_em_menu.get()
        c["sfx"] = self.sfx_menu.get()
        c["prop_icon"] = self.prop_icon_menu.get()
        c["camera"] = self.cam_menu.get()
        c["move_action"] = self.move_menu.get()
        c["sketch_style"] = self.sketch_style_menu.get()
        c["show_hand"] = bool(self.show_hand_var.get())
        c["reveal_color"] = bool(self.reveal_color_var.get())
        c["show_nameplate"] = bool(self.clip_nameplate_var.get())
        c["overlay_format"] = self.overlay_menu.get()
        c["whiteboard_text"] = self.wb_entry.get().replace("\\n", "\n")
        c["chapter"] = self.chapter_entry.get().strip()
        c["citation"] = self.citation_entry.get().strip()
        c["chart_data"] = self.chart_entry.get().strip()
        c["whiteboard_image"] = self.img_entry.get().strip()
        try:
            c["board_reveal_delay"] = float(self.delay_entry.get().strip() or "0.0")
        except ValueError:
            c["board_reveal_delay"] = 0.0
        c["custom_audio"] = self.custom_audio_entry.get().strip()
        c["text"] = self.clip_text_box.get("1.0", "end").strip()
        if not silent:
            self._refresh_clip_list()
            self._log(f"Updated Clip #{self.selected_idx + 1} [{c['mode']} | {c['background']}].")

    def _add_clip(self) -> None:
        self.clips.append(
            {
                "mode": "two_shot",
                "background": "observatory_lounge",
                "speaker": "doc",
                "guest": "",
                "show_nameplate": True,
                "text": "New dialogue line.",
                "doc_emotion": "neutral",
                "friend_emotion": "neutral",
                "sfx": "",
                "camera": "auto_speaker_focus",
                "board_reveal_delay": 0.0,
                "overlay_format": "green_screen",
            }
        )
        self._select_clip(len(self.clips) - 1)

    def _save_json(self) -> None:
        self._apply_clip_edits(silent=True)
        out = BASE_DIR / "storyboard.json"
        out.write_text(json.dumps(self.clips, indent=2), encoding="utf-8")
        self._log(f"Saved {len(self.clips)} clips to storyboard.json")

    def _browse_media(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Board Media (Image / Video)", "*.png;*.jpg;*.jpeg;*.webp;*.mp4;*.mov;*.webm")]
        )
        if path:
            self.img_entry.delete(0, "end")
            self.img_entry.insert(0, path)

    def _generate_sketch_now(self) -> None:
        if self.selected_idx is None or self.selected_idx >= len(self.clips):
            messagebox.showwarning("No Clip Selected", "Select a clip first to generate an astrophysics sketch.")
            return
        self._apply_clip_edits(silent=True)
        clip_idx = self.selected_idx
        clip_cfg = self.clips[clip_idx]
        text = (clip_cfg.get("text") or "").strip()
        wb_text = (clip_cfg.get("whiteboard_text") or "").strip()
        instructions = (self.inst_entry.get() or "").strip()
        project = self.project_entry.get().strip() or "astro_demo"
        cache_dir = BASE_DIR / "output" / project / "assets" / "sketches"
        current_media = (self.img_entry.get() or "").strip()
        force_regen = bool(current_media and "ai_sketch_" in current_media)

        self.btn_gen_sketch.configure(state="disabled", text="Generating...")
        self._log(f"Clip #{clip_idx + 1}: Generating clean astrophysics sketch via Gemini...")

        def worker() -> None:
            try:
                gen_path = generate_astro_sketch_image(
                    text=text,
                    whiteboard_text=wb_text,
                    director_instructions=instructions,
                    cache_dir=cache_dir,
                    base_dir=BASE_DIR,
                    force_regenerate=force_regen,
                    log_cb=self._log,
                )
                self._ui_queue.put(("call", lambda p=gen_path, i=clip_idx: self._on_sketch_generated(i, p)))
            except Exception as exc:
                err = str(exc)
                self._ui_queue.put(("call", lambda m=err: self._on_sketch_error(m)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_sketch_generated(self, clip_idx: int, gen_path: Path | None) -> None:
        try:
            if gen_path is not None and gen_path.exists():
                if 0 <= clip_idx < len(self.clips):
                    self.clips[clip_idx]["whiteboard_image"] = str(gen_path)
                if self.selected_idx == clip_idx:
                    self.img_entry.delete(0, "end")
                    self.img_entry.insert(0, str(gen_path))
                self._log(f"Clip #{clip_idx + 1}: Linked AI sketch -> {gen_path.name}")
            else:
                self._log(f"Clip #{clip_idx + 1}: Could not generate AI sketch (check API key/model access).")
        finally:
            self.btn_gen_sketch.configure(state="normal", text="Generate Sketch")

    def _on_sketch_error(self, err_msg: str) -> None:
        try:
            self._log(f"Generate Sketch Error: {err_msg}")
        finally:
            self.btn_gen_sketch.configure(state="normal", text="Generate Sketch")

    def _browse_audio(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Audio Files", "*.wav;*.mp3;*.ogg;*.m4a")])
        if path:
            self.custom_audio_entry.delete(0, "end")
            self.custom_audio_entry.insert(0, path)

    def _browse_music(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Music Files", "*.mp3;*.wav;*.ogg;*.m4a")])
        if path:
            self.bg_music_entry.delete(0, "end")
            self.bg_music_entry.insert(0, path)

    def _open_clips_folder(self) -> None:
        project = self.project_entry.get().strip() or "astro_demo"
        clips_dir = BASE_DIR / "output" / project / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(clips_dir))

    def _merge_now(self) -> None:
        project = self.project_entry.get().strip() or "astro_demo"
        bg_music_enabled = bool(self.bg_music_var.get())
        bg_music_path = (self.bg_music_entry.get() or "").strip()
        smooth_transitions = bool(self.smooth_trans_var.get())
        try:
            full_path = merge_project_clips(
                BASE_DIR,
                project,
                include_overlays=False,
                bg_music_enabled=bg_music_enabled,
                bg_music_path=bg_music_path,
                smooth_transitions=smooth_transitions,
            )
            self._log(
                f"Merged full video: {full_path} "
                f"(music={'ON' if bg_music_enabled else 'OFF'}, crossfade={'ON' if smooth_transitions else 'OFF'})"
            )
            os.startfile(str(full_path.parent))
        except Exception as exc:
            self._log(f"Merge Error: {exc}")
            messagebox.showerror("Merge Error", str(exc))

    def _run_director(self) -> None:
        if self._director_running:
            return
        raw = (self.script_box.get("1.0", "end") or "").strip()
        if not raw:
            messagebox.showwarning("Empty Script", "Please paste a script first.")
            return

        instructions = (self.inst_entry.get() or "").strip()
        backend = "offline" if self.offline_fast_var.get() else self.backend_var.get()
        model_choice = self.gemini_model_menu.get()
        acad_level = "university" if "University" in self.academic_level_menu.get() else "general"
        lock_guest = bool(self.lock_guest_var.get())

        self._director_running = True
        self.btn_run_director.configure(state="disabled", text="Running...")
        self._log("Running Offline Fast Split..." if backend == "offline" else f"Running AI Director ({acad_level})...")

        def worker() -> None:
            try:
                clips, msg = generate_clips(
                    raw,
                    instructions,
                    backend=backend,
                    base_dir=BASE_DIR,
                    model_choice=model_choice,
                    academic_level=acad_level,
                    lock_episode_guest=lock_guest,
                    log_cb=self._log,
                )
                self._ui_queue.put(("call", lambda c=clips, m=msg: self._on_director_success(c, m)))
            except Exception as exc:
                err_msg = str(exc)
                self._ui_queue.put(("call", lambda m=err_msg: self._on_director_error(m)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_director_success(self, clips: list[dict], msg: str) -> None:
        try:
            self.selected_idx = None
            self.clips = clips
            self._refresh_clip_list()
            if self.clips:
                self._select_clip(0)
            self._log(msg)
        finally:
            self._director_running = False
            self.btn_run_director.configure(state="normal", text="Run AI Director")

    def _on_director_error(self, err_msg: str) -> None:
        try:
            self._log(f"AI Director Error: {err_msg}")
            messagebox.showerror("AI Director Error", err_msg)
        finally:
            self._director_running = False
            self.btn_run_director.configure(state="normal", text="Run AI Director")

    def _start_render(self, selected_only: bool) -> None:
        if not self.clips:
            messagebox.showwarning("No Clips", "Add or generate clips before rendering.")
            return
        self._apply_clip_edits(silent=True)
        indices = [self.selected_idx] if (selected_only and self.selected_idx is not None) else list(range(len(self.clips)))
        project = self.project_entry.get().strip() or "demo_v7"
        export_mode = "separate" if selected_only else EXPORT_MAP.get(self.export_menu.get(), "separate")
        mode_choice = self.voice_engine_menu.get()
        if "Kokoro" in mode_choice:
            voice_engine = "kokoro"
        elif "Final" in mode_choice:
            voice_engine = "gemini_tts"
        else:
            voice_engine = "edge_tts"

        voice_overrides = None
        if voice_engine == "kokoro":
            voice_overrides = {
                "doc": parse_kokoro_voice_id(self.doc_voice_menu.get(), HOST_PROFILE["kokoro_voice"]),
                "friend": parse_kokoro_voice_id(self.friend_voice_menu.get(), "af_bella"),
            }
        default_guest = self._get_episode_guest_id()
        lock_guest = bool(self.lock_guest_var.get())
        show_nameplates = bool(self.show_nameplates_var.get())
        show_captions = bool(self.show_captions_var.get())
        show_chapter_bar = bool(self.chapter_bar_var.get())
        include_title_card = bool(self.title_card_var.get()) and not selected_only
        include_summary_card = bool(self.summary_card_var.get()) and not selected_only
        ep_title = (self.ep_title_entry.get() or "").strip() or project.replace("_", " ")
        bg_music_enabled = bool(self.bg_music_var.get())
        bg_music_path = (self.bg_music_entry.get() or "").strip()
        smooth_transitions = bool(self.smooth_trans_var.get())
        instructions = (self.inst_entry.get() or "").strip()

        self.btn_render_one.configure(state="disabled")
        self.btn_render_all.configure(state="disabled")
        self.progress_bar.set(0.0)
        voice_note = (
            f"kokoro(Host={voice_overrides['doc']}, Guest={voice_overrides['friend']})"
            if voice_overrides
            else voice_engine
        )
        self._log(
            f"Starting render ({len(indices)} clip(s), guest={default_guest} "
            f"[{'LOCKED' if lock_guest else 'multi'}], chapters={'ON' if show_chapter_bar else 'OFF'}, "
            f"recap={'ON' if include_summary_card else 'OFF'}, voice={voice_note}, export={export_mode})..."
        )

        def worker():
            try:
                render_project_clips(
                    base_dir=BASE_DIR,
                    project_name=project,
                    clips=self.clips,
                    clip_indices=indices,
                    export_mode=export_mode,
                    voice_engine=voice_engine,
                    voice_overrides=voice_overrides,
                    director_instructions=instructions,
                    default_guest=default_guest,
                    lock_episode_guest=lock_guest,
                    show_nameplates=show_nameplates,
                    show_captions=show_captions,
                    show_chapter_bar=show_chapter_bar,
                    include_title_card=include_title_card,
                    include_summary_card=include_summary_card,
                    episode_title=ep_title,
                    bg_music_enabled=bg_music_enabled,
                    bg_music_path=bg_music_path,
                    smooth_transitions=smooth_transitions,
                    progress_cb=lambda pct, msg: self._ui_queue.put(
                        ("call", lambda p=pct, m=msg: self._update_progress(p, m))
                    ),
                )
                self._ui_queue.put(("call", self._sync_selected_media_field))
                self._ui_queue.put(("call", self._open_clips_folder))
            except Exception as exc:
                err_msg = str(exc)
                self._ui_queue.put(("call", lambda m=err_msg: self._log(f"Render Error: {m}")))
            finally:
                self._ui_queue.put(("call", self._enable_buttons))

        threading.Thread(target=worker, daemon=True).start()

    def _sync_selected_media_field(self) -> None:
        if self.selected_idx is not None and 0 <= self.selected_idx < len(self.clips):
            wb_img = (self.clips[self.selected_idx].get("whiteboard_image") or "").strip()
            if wb_img and self.img_entry.get().strip() != wb_img:
                self.img_entry.delete(0, "end")
                self.img_entry.insert(0, wb_img)

    def _update_progress(self, pct: float, msg: str) -> None:
        self.progress_bar.set(max(0.0, min(1.0, pct)))
        self._log(msg)

    def _enable_buttons(self) -> None:
        self.btn_render_one.configure(state="normal")
        self.btn_render_all.configure(state="normal")


if __name__ == "__main__":
    app = AstroLabStudioApp()
    app.mainloop()