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
    BOARD_SIMS,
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
    list_voicestudio_voices,
    load_channel_profile,
    parse_kokoro_voice_id,
    preview_voice,
)
from tools.gen_sfx import get_builtin_music_path

BASE_DIR = Path(__file__).resolve().parent

UI_STRINGS = {
    "ar": {
        "title": "AstroLab Studio v9 — استوديو وثائقيات الفيزياء الفلكية",
        "lang_btn": "🌐 English",
        "p1_hdr": "1. السكريبت والمخرج الذكي",
        "project": "اسم المشروع:",
        "script_lbl": "السكريبت / الحوار (باللغة الإنجليزية للفيديو):",
        "inst_lbl": "توجيهات المخرج (اختياري):",
        "run_dir": "تشغيل المخرج الذكي",
        "offline_fast": "تقسيم سريع أوفلاين",
        "voice_eng": "محرك الصوت:",
        "ep_guest": "ضيف الحلقة:",
        "lock_guest": "ضيف واحد فقط",
        "acad_style": "الأسلوب الأكاديمي:",
        "host_voice": "صوت المحاور:",
        "guest_voice": "صوت الضيف:",
        "captions": "ترجمة",
        "chapter_bar": "شريط الفصول",
        "title_card": "مقدمة",
        "recap_card": "ملخص",
        "space_music": "موسيقى فضائية",
        "crossfades": "انتقالات ناعمة",
        "lively_mode": "طاقة عالية",
        "nameplates": "شريط الاسم",
        "ep_title": "عنوان الحلقة:",
        "music_style": "نوع الموسيقى:",
        "music_vol": "مستوى الموسيقى:",
        "music_bed": "ملف مخصص:",
        "browse": "استعراض",
        "p2_hdr": "2. مشاهد الحلقة (Storyboard)",
        "add_clip": "+ إضافة مشهد",
        "save_json": "حفظ المشروع (JSON)",
        "p3_hdr": "3. إعدادات المشهد والرندر",
        "f_mode": "نمط المشهد:",
        "f_bg": "الخلفية:",
        "f_speaker": "المتحدث:",
        "f_cguest": "ضيف المشهد:",
        "f_hem": "تعبير المحاور:",
        "f_gem": "تعبير الضيف:",
        "f_sfx": "المؤثر الصوتي:",
        "f_prop": "أيقونة منبثقة:",
        "f_sim": "محاكاة السبورة:",
        "f_cam": "حركة الكاميرا:",
        "f_move": "حركة الشخصية:",
        "f_sketch": "نمط الرسم:",
        "f_overlay": "صيغة الشفافية:",
        "show_hand": "إظهار يد الرسم",
        "reveal_col": "تلوين بالنهاية",
        "clip_np": "شريط الاسم للمشهد",
        "wb_eq": "نص السبورة / المعادلات:",
        "chap_cit": "الفصل / المرجع العلمي:",
        "chart_lbl": "رسم بياني مقارن:",
        "board_media": "وسائط السبورة (صورة/فيديو):",
        "gen_sketch": "توليد رسم ذكي",
        "delay_lbl": "تأخير ظهور السبورة (ث):",
        "cust_aud": "صوت مخصص (.wav/.mp3):",
        "dlg_lbl": "نص الحوار (إنجليزي):",
        "apply_clip": "تطبيق التعديلات على المشهد",
        "export_lbl": "وضع التصدير:",
        "resume_render": "استكمال الرندر (تخطي المشاهد المكتملة)",
        "render_one": "رندر المشهد المحدد",
        "render_all": "رندر كل المشاهد",
        "merge_all": "دمج كل المشاهد في فيديو كامل",
        "open_clips": "فتح المجلد",
        "live_log": "السجل المباشر:",
        "voice_engines": [
            "Kokoro محلي (أوفلاين واقعي)",
            "VoiceStudio محلي (أصواتك المستنسخة)",
            "مسودة سريعة (Edge TTS - مجاني)",
            "نهائي احترافي (أصوات Gemini)",
        ],
        "acad_levels": ["وثائقي جامعي (University)", "تعليمي ممتع (General)"],
        "export_modes": ["كليبات منفصلة فقط", "فيديو كامل مدمج فقط", "الاثنين معًا (كليبات + فيديو كامل)"],
        "speakers": ["المحاور (Astro)", "الضيف"],
        "ep_default_guest": "(الضيف الافتراضي للحلقة)",
        "music_presets": [
            "أورجن فضائي (نمط Interstellar)",
            "موسيقى فضاء هادئة (Ambient)",
            "ملف مخصص (من الجهاز)",
        ],
    },
    "en": {
        "title": "AstroLab Studio v9 — University Astrophysics Documentary Pipeline",
        "lang_btn": "🌐 العربية",
        "p1_hdr": "1. Script & AI Director",
        "project": "Project:",
        "script_lbl": "Raw Dialogue / Astrophysics Script:",
        "inst_lbl": "Director Instructions:",
        "run_dir": "Run AI Director",
        "offline_fast": "Offline Fast Split",
        "voice_eng": "Voice Engine:",
        "ep_guest": "Episode Guest:",
        "lock_guest": "Lock 1 Guest",
        "acad_style": "Academic Style:",
        "host_voice": "Host Voice:",
        "guest_voice": "Guest Voice:",
        "captions": "Captions",
        "chapter_bar": "Chapter Bar",
        "title_card": "Title Card",
        "recap_card": "Recap Card",
        "space_music": "Space Music",
        "crossfades": "Crossfades",
        "lively_mode": "Lively Mode",
        "nameplates": "Nameplates",
        "ep_title": "Episode Title:",
        "music_style": "Music Style:",
        "music_vol": "Music Volume:",
        "music_bed": "Custom Music:",
        "browse": "Browse",
        "p2_hdr": "2. Storyboard Clips",
        "add_clip": "+ Add Clip",
        "save_json": "Save JSON",
        "p3_hdr": "3. Clip Inspector & Render",
        "f_mode": "Clip Mode:",
        "f_bg": "Background:",
        "f_speaker": "Speaker:",
        "f_cguest": "Clip Guest:",
        "f_hem": "Host Emotion:",
        "f_gem": "Guest Emotion:",
        "f_sfx": "SFX:",
        "f_prop": "Pop-up Icon:",
        "f_sim": "Board Simulation:",
        "f_cam": "Camera:",
        "f_move": "Move Action:",
        "f_sketch": "Sketch Style:",
        "f_overlay": "Overlay Format:",
        "show_hand": "Show Drawing Hand",
        "reveal_col": "Reveal Color",
        "clip_np": "Clip Nameplate",
        "wb_eq": "Whiteboard / Equations:",
        "chap_cit": "Chapter / Citation:",
        "chart_lbl": "Data Chart (Label:Val | ...):",
        "board_media": "Board Media (Image / Video):",
        "gen_sketch": "Generate Sketch",
        "delay_lbl": "Board Reveal Delay (sec):",
        "cust_aud": "Custom Audio (.wav/.mp3):",
        "dlg_lbl": "Dialogue Text:",
        "apply_clip": "Apply Changes to Clip",
        "export_lbl": "Export Mode:",
        "resume_render": "Resume Render (Skip Done Clips)",
        "render_one": "Render Selected Clip",
        "render_all": "Render All Clips",
        "merge_all": "Merge All Clips into Full Video",
        "open_clips": "Open Clips",
        "live_log": "Live Log:",
        "voice_engines": [
            "Kokoro Local (Offline High-Realism)",
            "VoiceStudio Local (Port 3900)",
            "Draft Mode (Edge TTS - Fast/Free)",
            "Final Mode (Locked Gemini Voices)",
        ],
        "acad_levels": ["University Documentary", "General Edutainment"],
        "export_modes": ["Separate Clips Only", "Full Merged Video Only", "Both (Clips + Full Video)"],
        "speakers": ["host (Astro)", "guest"],
        "ep_default_guest": "(Episode Default)",
        "music_presets": [
            "Interstellar-Style Organ",
            "Ambient Space Pad",
            "Custom File (Browse)",
        ],
    },
}

CLIP_GUEST_OPTIONS = [UI_STRINGS["ar"]["ep_default_guest"]] + GUEST_LABELS

MODES = ["two_shot", "whiteboard_ref", "whiteboard_sketch", "solo_focus", "chapter_card", "floating_overlay"]
ACADEMIC_LEVELS = UI_STRINGS["ar"]["acad_levels"]
SKETCH_STYLES = ["diagram", "photo"]
BACKGROUNDS = ["observatory_lounge", "astro_whiteboard", "star_map_board", "physics_chalkboard", "deep_space_stage"]
EMOTIONS = ["neutral", "playful", "excited", "amazed", "laughing", "shocked", "confused", "skeptical", "sarcastic", "angry", "facepalm"]
SFX_OPTIONS = ["", "pop", "whoosh", "ding", "cosmic_boom", "sparkle", "sci_fi_blip", "chalk", "boing", "wow_shimmer", "gasp_whoosh", "comic_pop"]
CAMERAS = ["auto_speaker_focus", "dramatic_punch_in", "none", "slow_zoom_in", "focus_speaker", "zoom_to_board"]
MOVE_ACTIONS = ["none", "walk_to_board", "step_forward", "step_back"]
OVERLAY_FORMATS = ["green_screen", "transparent"]
EXPORT_MODES = UI_STRINGS["ar"]["export_modes"]
EXPORT_MAP = {
    "كليبات منفصلة فقط": "separate",
    "فيديو كامل مدمج فقط": "full_only",
    "الاثنين معًا (كليبات + فيديو كامل)": "both",
    "Separate Clips Only": "separate",
    "Full Merged Video Only": "full_only",
    "Both (Clips + Full Video)": "both",
}
VOICE_ENGINES_AR = UI_STRINGS["ar"]["voice_engines"]
MUSIC_PRESET_MAP = {
    "أورجن فضائي (نمط Interstellar)": "interstellar_organ",
    "Interstellar-Style Organ": "interstellar_organ",
    "موسيقى فضاء هادئة (Ambient)": "space_ambient",
    "Ambient Space Pad": "space_ambient",
    "ملف مخصص (من الجهاز)": "custom",
    "Custom File (Browse)": "custom",
}


class AstroLabStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("AstroLab Studio v9 — استوديو وثائقيات الفيزياء الفلكية")
        self.geometry("1420x880")
        self.minsize(1180, 720)

        self.clips: list[dict] = []
        self.selected_idx: int | None = None
        self._clip_buttons: list[ctk.CTkButton] = []
        self._director_running = False
        self._music_playing = False
        self._ui_queue: queue.Queue = queue.Queue()
        self.ui_lang = "ar"
        self._i18n_widgets: list[tuple[object, str]] = []

        self._build_ui()
        self._load_session()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll_ui_queue)
        threading.Thread(target=self._populate_gemini_models, daemon=True).start()

    def _reg(self, widget, key: str):
        self._i18n_widgets.append((widget, key))
        return widget

    def _toggle_language(self) -> None:
        old_lang = self.ui_lang
        new_lang = "en" if old_lang == "ar" else "ar"
        self.ui_lang = new_lang
        old_s = UI_STRINGS[old_lang]
        s = UI_STRINGS[new_lang]

        self.title(s["title"])
        for widget, key in self._i18n_widgets:
            widget.configure(text=s[key])

        def _swap_menu(menu, old_vals: list[str], new_vals: list[str]) -> None:
            cur = menu.get()
            idx = old_vals.index(cur) if cur in old_vals else 0
            menu.configure(values=new_vals)
            menu.set(new_vals[idx])

        _swap_menu(self.voice_engine_menu, old_s["voice_engines"], s["voice_engines"])
        _swap_menu(self.academic_level_menu, old_s["acad_levels"], s["acad_levels"])
        _swap_menu(self.export_menu, old_s["export_modes"], s["export_modes"])
        _swap_menu(self.speaker_menu, old_s["speakers"], s["speakers"])
        _swap_menu(self.music_preset_menu, old_s["music_presets"], s["music_presets"])

        old_cg = [old_s["ep_default_guest"]] + GUEST_LABELS
        new_cg = [s["ep_default_guest"]] + GUEST_LABELS
        _swap_menu(self.clip_guest_menu, old_cg, new_cg)
        self._log("تم التبديل إلى الواجهة العربية" if new_lang == "ar" else "Switched UI to English")

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=3)
        self.grid_columnconfigure(2, weight=4)
        self.grid_rowconfigure(0, weight=1)

        s = UI_STRINGS[self.ui_lang]
        # --- PANEL 1: Script & AI Director ---
        p1 = ctk.CTkFrame(self, corner_radius=10)
        p1.grid(row=0, column=0, padx=(12, 6), pady=12, sticky="nsew")
        p1.grid_rowconfigure(3, weight=1)
        p1.grid_columnconfigure(0, weight=1)

        p1_hdr_row = ctk.CTkFrame(p1, fg_color="transparent")
        p1_hdr_row.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        p1_hdr_row.grid_columnconfigure(0, weight=1)
        self._reg(
            ctk.CTkLabel(p1_hdr_row, text=s["p1_hdr"], font=ctk.CTkFont(size=16, weight="bold")),
            "p1_hdr",
        ).grid(row=0, column=0, sticky="w")
        self._reg(
            ctk.CTkButton(
                p1_hdr_row, text=s["lang_btn"], width=94, height=28,
                fg_color="#3B5B92", hover_color="#2A4470", command=self._toggle_language
            ),
            "lang_btn",
        ).grid(row=0, column=1, sticky="e")

        proj_row = ctk.CTkFrame(p1, fg_color="transparent")
        proj_row.grid(row=1, column=0, padx=12, pady=4, sticky="ew")
        proj_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(proj_row, text=s["project"]), "project").grid(row=0, column=0, padx=(0, 8))
        self.project_entry = ctk.CTkEntry(proj_row)
        self.project_entry.insert(0, "astro_demo")
        self.project_entry.grid(row=0, column=1, sticky="ew")

        self._reg(ctk.CTkLabel(p1, text=s["script_lbl"]), "script_lbl").grid(row=2, column=0, padx=12, pady=(8, 2), sticky="w")
        self.script_box = ctk.CTkTextbox(p1, wrap="word")
        self.script_box.grid(row=3, column=0, padx=12, pady=4, sticky="nsew")
        self.script_box.insert(
            "1.0",
            "Astro: Welcome back to AstroLab! Today we explore how general relativity defines the exact boundary of a black hole.\n"
            "Dr. Nova: When a massive star collapses past its Schwarzschild radius, the escape velocity exceeds the speed of light and an event horizon forms.\n"
            "Astro: How does that compare to the escape velocity of Earth, the Sun, or even a neutron star?\n"
            "Dr. Nova: Earth needs just eleven kilometers per second, a neutron star requires half the speed of light, and at the horizon nothing escapes—confirmed directly by the Event Horizon Telescope.\n",
        )

        self._reg(ctk.CTkLabel(p1, text=s["inst_lbl"]), "inst_lbl").grid(row=4, column=0, padx=12, pady=(8, 2), sticky="w")
        self.inst_entry = ctk.CTkEntry(p1, placeholder_text="e.g., physics_chalkboard + zoom_to_board...")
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
        self.btn_run_director = self._reg(
            ctk.CTkButton(director_row, text=s["run_dir"], command=self._run_director, fg_color="#3A7CA5"),
            "run_dir",
        )
        self.btn_run_director.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.offline_fast_var = ctk.BooleanVar(value=False)
        self.offline_fast_chk = self._reg(
            ctk.CTkCheckBox(director_row, text=s["offline_fast"], variable=self.offline_fast_var),
            "offline_fast",
        )
        self.offline_fast_chk.grid(row=0, column=1, sticky="e")

        voice_row = ctk.CTkFrame(p1, fg_color="transparent")
        voice_row.grid(row=8, column=0, padx=12, pady=(2, 4), sticky="ew")
        voice_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(voice_row, text=s["voice_eng"]), "voice_eng").grid(row=0, column=0, padx=(0, 8))
        self.voice_engine_menu = ctk.CTkOptionMenu(
            voice_row, values=s["voice_engines"], command=self._on_voice_engine_changed
        )
        self.voice_engine_menu.set(s["voice_engines"][0])
        self.voice_engine_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.btn_refresh_vs = ctk.CTkButton(
            voice_row, text="↻", width=34, fg_color="#3B5B92", hover_color="#2A4470", command=self._refresh_voicestudio_voices
        )
        self.btn_refresh_vs.grid(row=0, column=2)

        # Documentary Episode Cast & Academic Level Controls
        guest_row = ctk.CTkFrame(p1, fg_color="transparent")
        guest_row.grid(row=9, column=0, padx=12, pady=(4, 2), sticky="ew")
        guest_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(guest_row, text=s["ep_guest"], width=92, anchor="w"), "ep_guest").grid(row=0, column=0, padx=(0, 6))
        self.episode_guest_menu = ctk.CTkOptionMenu(
            guest_row, values=GUEST_LABELS, command=self._on_episode_guest_changed
        )
        self.episode_guest_menu.set(GUEST_CAST["dr_nova"]["label"])
        self.episode_guest_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.lock_guest_var = ctk.BooleanVar(value=True)
        self._reg(
            ctk.CTkCheckBox(
                guest_row, text=s["lock_guest"], variable=self.lock_guest_var, width=102, command=self._refresh_clip_list
            ),
            "lock_guest",
        ).grid(row=0, column=2)

        acad_row = ctk.CTkFrame(p1, fg_color="transparent")
        acad_row.grid(row=10, column=0, padx=12, pady=2, sticky="ew")
        acad_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(acad_row, text=s["acad_style"], width=92, anchor="w"), "acad_style").grid(row=0, column=0, padx=(0, 6))
        self.academic_level_menu = ctk.CTkOptionMenu(acad_row, values=s["acad_levels"])
        self.academic_level_menu.set(s["acad_levels"][0])
        self.academic_level_menu.grid(row=0, column=1, sticky="ew")

        # Kokoro Per-Character Voice Pickers + Instant Audition Buttons
        doc_v_row = ctk.CTkFrame(p1, fg_color="transparent")
        doc_v_row.grid(row=11, column=0, padx=12, pady=2, sticky="ew")
        doc_v_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(doc_v_row, text=s["host_voice"], width=92, anchor="w"), "host_voice").grid(row=0, column=0, padx=(0, 6))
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
        self._reg(ctk.CTkLabel(fr_v_row, text=s["guest_voice"], width=92, anchor="w"), "guest_voice").grid(row=0, column=0, padx=(0, 6))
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
        self.lively_mode_var = ctk.BooleanVar(value=True)

        polish_row1 = ctk.CTkFrame(p1, fg_color="transparent")
        polish_row1.grid(row=13, column=0, padx=12, pady=(4, 2), sticky="ew")
        self._reg(ctk.CTkCheckBox(polish_row1, text=s["captions"], variable=self.show_captions_var), "captions").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row1, text=s["chapter_bar"], variable=self.chapter_bar_var), "chapter_bar").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row1, text=s["title_card"], variable=self.title_card_var), "title_card").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row1, text=s["recap_card"], variable=self.summary_card_var), "recap_card").pack(side="left")

        polish_row2 = ctk.CTkFrame(p1, fg_color="transparent")
        polish_row2.grid(row=14, column=0, padx=12, pady=2, sticky="ew")
        self._reg(ctk.CTkCheckBox(polish_row2, text=s["space_music"], variable=self.bg_music_var), "space_music").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row2, text=s["crossfades"], variable=self.smooth_trans_var), "crossfades").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row2, text=s["lively_mode"], variable=self.lively_mode_var), "lively_mode").pack(side="left", padx=(0, 8))
        self._reg(ctk.CTkCheckBox(polish_row2, text=s["nameplates"], variable=self.show_nameplates_var), "nameplates").pack(side="left")

        title_row = ctk.CTkFrame(p1, fg_color="transparent")
        title_row.grid(row=15, column=0, padx=12, pady=2, sticky="ew")
        title_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(title_row, text=s["ep_title"], width=92, anchor="w"), "ep_title").grid(row=0, column=0, padx=(0, 6))
        self.ep_title_entry = ctk.CTkEntry(title_row, placeholder_text="Event Horizons & Relativity")
        self.ep_title_entry.insert(0, "Event Horizons & Relativity")
        self.ep_title_entry.grid(row=0, column=1, sticky="ew")

        music_preset_row = ctk.CTkFrame(p1, fg_color="transparent")
        music_preset_row.grid(row=16, column=0, padx=12, pady=2, sticky="ew")
        music_preset_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(music_preset_row, text=s["music_style"], width=92, anchor="w"), "music_style").grid(row=0, column=0, padx=(0, 6))
        self.music_preset_menu = ctk.CTkOptionMenu(music_preset_row, values=s["music_presets"])
        self.music_preset_menu.set(s["music_presets"][0])
        self.music_preset_menu.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.btn_test_music = ctk.CTkButton(
            music_preset_row, text="▶", width=36, fg_color="#6C5CE7", hover_color="#5346B8", command=self._toggle_music_preview
        )
        self.btn_test_music.grid(row=0, column=2)

        music_vol_row = ctk.CTkFrame(p1, fg_color="transparent")
        music_vol_row.grid(row=17, column=0, padx=12, pady=2, sticky="ew")
        music_vol_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(music_vol_row, text=s["music_vol"], width=92, anchor="w"), "music_vol").grid(row=0, column=0, padx=(0, 6))
        self.bg_music_vol_var = ctk.DoubleVar(value=0.18)
        self.music_vol_slider = ctk.CTkSlider(
            music_vol_row, from_=0.05, to=0.60, number_of_steps=55, variable=self.bg_music_vol_var, command=self._on_music_vol_changed
        )
        self.music_vol_slider.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.music_vol_lbl = ctk.CTkLabel(music_vol_row, text="18%", width=38, anchor="e")
        self.music_vol_lbl.grid(row=0, column=2)

        music_row = ctk.CTkFrame(p1, fg_color="transparent")
        music_row.grid(row=18, column=0, padx=12, pady=(2, 12), sticky="ew")
        music_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(music_row, text=s["music_bed"], width=92, anchor="w"), "music_bed").grid(row=0, column=0, padx=(0, 6))
        self.bg_music_entry = ctk.CTkEntry(music_row, placeholder_text="Optional custom .mp3/.wav (e.g. Interstellar)")
        self.bg_music_entry.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self._reg(ctk.CTkButton(music_row, text=s["browse"], width=68, command=self._browse_music), "browse").grid(row=0, column=2)

        # --- PANEL 2: Interactive Clip List ---
        p2 = ctk.CTkFrame(self, corner_radius=10)
        p2.grid(row=0, column=1, padx=6, pady=12, sticky="nsew")
        p2.grid_rowconfigure(1, weight=1)
        p2.grid_columnconfigure(0, weight=1)

        self._reg(
            ctk.CTkLabel(p2, text=s["p2_hdr"], font=ctk.CTkFont(size=16, weight="bold")),
            "p2_hdr",
        ).grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")
        self.clip_scroll = ctk.CTkScrollableFrame(p2)
        self.clip_scroll.grid(row=1, column=0, padx=10, pady=6, sticky="nsew")
        self.clip_scroll.grid_columnconfigure(0, weight=1)

        btn_bar = ctk.CTkFrame(p2, fg_color="transparent")
        btn_bar.grid(row=2, column=0, padx=10, pady=(4, 12), sticky="ew")
        self._reg(ctk.CTkButton(btn_bar, text=s["add_clip"], width=110, command=self._add_clip), "add_clip").pack(side="left", padx=4)
        self._reg(ctk.CTkButton(btn_bar, text=s["save_json"], width=130, command=self._save_json), "save_json").pack(side="left", padx=4)

        # --- PANEL 3: Clip Inspector, Export Mode, Merge & Live Log ---
        p3 = ctk.CTkScrollableFrame(self, corner_radius=10)
        p3.grid(row=0, column=2, padx=(6, 12), pady=12, sticky="nsew")
        p3.grid_columnconfigure(1, weight=1)

        self._reg(
            ctk.CTkLabel(p3, text=s["p3_hdr"], font=ctk.CTkFont(size=16, weight="bold")),
            "p3_hdr",
        ).grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 6), sticky="w")

        self.mode_menu = ctk.CTkOptionMenu(p3, values=MODES, command=self._on_mode_changed)
        self.bg_menu = ctk.CTkOptionMenu(p3, values=BACKGROUNDS)
        self.speaker_menu = ctk.CTkOptionMenu(p3, values=s["speakers"])
        self.clip_guest_menu = ctk.CTkOptionMenu(p3, values=CLIP_GUEST_OPTIONS)
        self.doc_em_menu = ctk.CTkOptionMenu(p3, values=EMOTIONS)
        self.fr_em_menu = ctk.CTkOptionMenu(p3, values=EMOTIONS)
        self.sfx_menu = ctk.CTkOptionMenu(p3, values=SFX_OPTIONS)
        self.prop_icon_menu = ctk.CTkOptionMenu(p3, values=PROP_ICONS)
        self.board_sim_menu = ctk.CTkOptionMenu(p3, values=BOARD_SIMS)
        self.cam_menu = ctk.CTkOptionMenu(p3, values=CAMERAS)
        self.move_menu = ctk.CTkOptionMenu(p3, values=MOVE_ACTIONS)
        self.sketch_style_menu = ctk.CTkOptionMenu(p3, values=SKETCH_STYLES)
        self.overlay_menu = ctk.CTkOptionMenu(p3, values=OVERLAY_FORMATS)
        self.show_hand_var = ctk.BooleanVar(value=True)
        self.reveal_color_var = ctk.BooleanVar(value=True)
        self.clip_nameplate_var = ctk.BooleanVar(value=False)

        fields = [
            ("f_mode", self.mode_menu),
            ("f_bg", self.bg_menu),
            ("f_speaker", self.speaker_menu),
            ("f_cguest", self.clip_guest_menu),
            ("f_hem", self.doc_em_menu),
            ("f_gem", self.fr_em_menu),
            ("f_sfx", self.sfx_menu),
            ("f_prop", self.prop_icon_menu),
            ("f_sim", self.board_sim_menu),
            ("f_cam", self.cam_menu),
            ("f_move", self.move_menu),
            ("f_sketch", self.sketch_style_menu),
            ("f_overlay", self.overlay_menu),
        ]
        for r_idx, (key, widget) in enumerate(fields, start=1):
            self._reg(ctk.CTkLabel(p3, text=s[key]), key).grid(row=r_idx, column=0, padx=10, pady=3, sticky="w")
            widget.grid(row=r_idx, column=1, padx=10, pady=3, sticky="ew")

        sketch_chk_row = ctk.CTkFrame(p3, fg_color="transparent")
        sketch_chk_row.grid(row=14, column=0, columnspan=2, padx=10, pady=2, sticky="ew")
        self._reg(ctk.CTkCheckBox(sketch_chk_row, text=s["show_hand"], variable=self.show_hand_var), "show_hand").pack(side="left", padx=(0, 12))
        self._reg(ctk.CTkCheckBox(sketch_chk_row, text=s["reveal_col"], variable=self.reveal_color_var), "reveal_col").pack(side="left", padx=(0, 12))
        self._reg(ctk.CTkCheckBox(sketch_chk_row, text=s["clip_np"], variable=self.clip_nameplate_var), "clip_np").pack(side="left")

        self._reg(ctk.CTkLabel(p3, text=s["wb_eq"]), "wb_eq").grid(row=15, column=0, padx=10, pady=3, sticky="w")
        self.wb_entry = ctk.CTkEntry(p3, placeholder_text="Title\\n$$r_s = \\frac{2GM}{c^2}$$")
        self.wb_entry.grid(row=15, column=1, padx=10, pady=3, sticky="ew")

        self._reg(ctk.CTkLabel(p3, text=s["chap_cit"]), "chap_cit").grid(row=16, column=0, padx=10, pady=3, sticky="w")
        acad_meta_row = ctk.CTkFrame(p3, fg_color="transparent")
        acad_meta_row.grid(row=16, column=1, padx=10, pady=3, sticky="ew")
        acad_meta_row.grid_columnconfigure(0, weight=2)
        acad_meta_row.grid_columnconfigure(1, weight=3)
        self.chapter_entry = ctk.CTkEntry(acad_meta_row, placeholder_text="01. Phenomenon")
        self.chapter_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.citation_entry = ctk.CTkEntry(acad_meta_row, placeholder_text="Ref: Einstein (1915)")
        self.citation_entry.grid(row=0, column=1, sticky="ew")

        self._reg(ctk.CTkLabel(p3, text=s["chart_lbl"]), "chart_lbl").grid(row=17, column=0, padx=10, pady=3, sticky="w")
        self.chart_entry = ctk.CTkEntry(p3, placeholder_text="Earth: 11.2 km/s | Sun: 618 km/s | Neutron Star: 150000 km/s")
        self.chart_entry.grid(row=17, column=1, padx=10, pady=3, sticky="ew")

        self._reg(ctk.CTkLabel(p3, text=s["board_media"]), "board_media").grid(row=18, column=0, padx=10, pady=3, sticky="w")
        img_row = ctk.CTkFrame(p3, fg_color="transparent")
        img_row.grid(row=18, column=1, padx=10, pady=3, sticky="ew")
        img_row.grid_columnconfigure(0, weight=1)
        self.img_entry = ctk.CTkEntry(img_row)
        self.img_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._reg(ctk.CTkButton(img_row, text=s["browse"], width=68, command=self._browse_media), "browse").grid(row=0, column=1, padx=(0, 6))
        self.btn_gen_sketch = self._reg(
            ctk.CTkButton(img_row, text=s["gen_sketch"], width=116, fg_color="#6C5CE7", command=self._generate_sketch_now),
            "gen_sketch",
        )
        self.btn_gen_sketch.grid(row=0, column=2)

        self._reg(ctk.CTkLabel(p3, text=s["delay_lbl"]), "delay_lbl").grid(row=19, column=0, padx=10, pady=3, sticky="w")
        self.delay_entry = ctk.CTkEntry(p3, placeholder_text="0.0")
        self.delay_entry.grid(row=19, column=1, padx=10, pady=3, sticky="ew")

        self._reg(ctk.CTkLabel(p3, text=s["cust_aud"]), "cust_aud").grid(row=20, column=0, padx=10, pady=3, sticky="w")
        aud_row = ctk.CTkFrame(p3, fg_color="transparent")
        aud_row.grid(row=20, column=1, padx=10, pady=3, sticky="ew")
        aud_row.grid_columnconfigure(0, weight=1)
        self.custom_audio_entry = ctk.CTkEntry(aud_row, placeholder_text="Optional: overrides TTS")
        self.custom_audio_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._reg(ctk.CTkButton(aud_row, text=s["browse"], width=70, command=self._browse_audio), "browse").grid(row=0, column=1)

        self._reg(ctk.CTkLabel(p3, text=s["dlg_lbl"]), "dlg_lbl").grid(row=21, column=0, padx=10, pady=(6, 2), sticky="nw")
        self.clip_text_box = ctk.CTkTextbox(p3, height=74, wrap="word")
        self.clip_text_box.grid(row=21, column=1, padx=10, pady=3, sticky="ew")

        self._reg(
            ctk.CTkButton(p3, text=s["apply_clip"], command=self._apply_clip_edits),
            "apply_clip",
        ).grid(row=22, column=0, columnspan=2, padx=10, pady=(6, 10), sticky="ew")

        # Export Mode Selector + Resume Render Checkbox
        self._reg(ctk.CTkLabel(p3, text=s["export_lbl"]), "export_lbl").grid(row=23, column=0, padx=10, pady=3, sticky="w")
        exp_row = ctk.CTkFrame(p3, fg_color="transparent")
        exp_row.grid(row=23, column=1, padx=10, pady=3, sticky="ew")
        exp_row.grid_columnconfigure(0, weight=1)
        self.export_menu = ctk.CTkOptionMenu(exp_row, values=s["export_modes"])
        self.export_menu.set(s["export_modes"][2])
        self.export_menu.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.resume_render_var = ctk.BooleanVar(value=False)
        self._reg(
            ctk.CTkCheckBox(exp_row, text=s["resume_render"], variable=self.resume_render_var),
            "resume_render",
        ).grid(row=0, column=1, sticky="e")

        # Render Buttons
        render_row = ctk.CTkFrame(p3, fg_color="transparent")
        render_row.grid(row=24, column=0, columnspan=2, padx=10, pady=(6, 4), sticky="ew")
        render_row.grid_columnconfigure(0, weight=1)
        render_row.grid_columnconfigure(1, weight=1)
        self.btn_render_one = self._reg(
            ctk.CTkButton(render_row, text=s["render_one"], command=lambda: self._start_render(selected_only=True)),
            "render_one",
        )
        self.btn_render_one.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self.btn_render_all = self._reg(
            ctk.CTkButton(render_row, text=s["render_all"], fg_color="#2A9D8F", command=lambda: self._start_render(selected_only=False)),
            "render_all",
        )
        self.btn_render_all.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # Dedicated 1-Click Merge Button + Open Clips Folder
        merge_row = ctk.CTkFrame(p3, fg_color="transparent")
        merge_row.grid(row=25, column=0, columnspan=2, padx=10, pady=4, sticky="ew")
        merge_row.grid_columnconfigure(0, weight=2)
        merge_row.grid_columnconfigure(1, weight=1)
        self._reg(
            ctk.CTkButton(merge_row, text=s["merge_all"], fg_color="#E76F51", command=self._merge_now),
            "merge_all",
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self._reg(
            ctk.CTkButton(merge_row, text=s["open_clips"], fg_color="#444444", command=self._open_clips_folder),
            "open_clips",
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(p3)
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=26, column=0, columnspan=2, padx=10, pady=(6, 4), sticky="ew")

        self._reg(
            ctk.CTkLabel(p3, text=s["live_log"], font=ctk.CTkFont(size=12, weight="bold")),
            "live_log",
        ).grid(row=27, column=0, columnspan=2, padx=10, pady=(4, 0), sticky="w")
        self.log_box = ctk.CTkTextbox(p3, height=110, wrap="word")
        self.log_box.grid(row=28, column=0, columnspan=2, padx=10, pady=(2, 10), sticky="ew")
        prof = load_channel_profile(BASE_DIR)
        key_cnt = get_key_pool(BASE_DIR).count
        self._log(
            f"AstroLab Studio v9 جاهز | وضع الوثائقي الجامعي | تثبيت ضيف واحد مُفعّل | "
            f"المحاور=Astro ({HOST_PROFILE['kokoro_voice']}) | {key_cnt} مفتاح Gemini"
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

    def _active_voice_engine_id(self) -> str:
        choice = self.voice_engine_menu.get()
        if "VoiceStudio" in choice:
            return "voicestudio"
        if "Kokoro" in choice:
            return "kokoro"
        if "Gemini" in choice:
            return "gemini_tts"
        return "edge_tts"

    def _on_voice_engine_changed(self, _value: str) -> None:
        eng = self._active_voice_engine_id()
        if eng == "voicestudio":
            self._refresh_voicestudio_voices()
        else:
            self.doc_voice_menu.configure(values=KOKORO_VOICE_OPTIONS)
            self.friend_voice_menu.configure(values=KOKORO_VOICE_OPTIONS)
            if self.doc_voice_menu.get() not in KOKORO_VOICE_OPTIONS:
                self.doc_voice_menu.set(get_kokoro_option_for_voice(HOST_PROFILE["kokoro_voice"]))
            if self.friend_voice_menu.get() not in KOKORO_VOICE_OPTIONS:
                gid = self._get_episode_guest_id()
                self.friend_voice_menu.set(get_kokoro_option_for_voice(get_guest_info(gid)["kokoro_voice"]))

    def _refresh_voicestudio_voices(self) -> None:
        self.btn_refresh_vs.configure(state="disabled", text="...")
        self._log("[VoiceStudio] جاري جلب الأصوات من VoiceStudio (http://127.0.0.1:3900)...")

        def worker() -> None:
            try:
                voices = list_voicestudio_voices()
                if not voices:
                    raise RuntimeError("لم يتم العثور على أصوات في VoiceStudio.")

                def _apply(vlist=voices) -> None:
                    cur_doc = self.doc_voice_menu.get()
                    cur_fr = self.friend_voice_menu.get()
                    self.doc_voice_menu.configure(values=vlist)
                    self.friend_voice_menu.configure(values=vlist)
                    self.doc_voice_menu.set(cur_doc if cur_doc in vlist else vlist[0])
                    fallback_fr = vlist[1] if len(vlist) > 1 else vlist[0]
                    self.friend_voice_menu.set(cur_fr if cur_fr in vlist else fallback_fr)
                    if "VoiceStudio" not in self.voice_engine_menu.get():
                        self.voice_engine_menu.set(UI_STRINGS[self.ui_lang]["voice_engines"][1])
                    self._log(f"[VoiceStudio] تم الاتصال بنجاح! تم تحميل {len(vlist)} صوت (بما فيها أصواتك المخصصة).")

                self._ui_queue.put(("call", _apply))
            except Exception as exc:
                err = str(exc)
                self._ui_queue.put(("call", lambda m=err: self._log(f"[VoiceStudio] تعذر الاتصال (تأكد إن برنامج VoiceStudio مفتوح): {m}")))
            finally:
                self._ui_queue.put(("call", lambda: self.btn_refresh_vs.configure(state="normal", text="↻")))

        threading.Thread(target=worker, daemon=True).start()

    def _preview_voice(self, speaker: str) -> None:
        menu = self.doc_voice_menu if speaker == "doc" else self.friend_voice_menu
        btn = self.btn_test_doc if speaker == "doc" else self.btn_test_friend
        voice_label = menu.get()
        eng = "voicestudio" if self._active_voice_engine_id() == "voicestudio" else "kokoro"
        voice_id = parse_kokoro_voice_id(voice_label, fallback="demo0001" if eng == "voicestudio" else "am_echo")
        btn.configure(state="disabled", text="...")
        self._log(f"[{eng.upper()} Preview] Synthesizing {speaker} sample ({voice_id})...")

        def worker() -> None:
            try:
                wav_path = preview_voice(voice_label, speaker, BASE_DIR, engine=eng)
                try:
                    winsound.PlaySound(None, winsound.SND_PURGE)
                    winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    os.startfile(str(wav_path))
                self._log(f"[{eng.upper()} Preview] Playing {speaker} = {voice_id}")
            except Exception as exc:
                self._log(f"[{eng.upper()} Preview Error] {exc}")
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

    def _save_session(self, silent: bool = True) -> None:
        """Auto-save entire studio workspace (script, settings, clips) so nothing is ever lost."""
        try:
            self._apply_clip_edits(silent=True)
            state = {
                "project_name": self.project_entry.get().strip() or "astro_demo",
                "script_text": self.script_box.get("1.0", "end").strip(),
                "instructions": self.inst_entry.get().strip(),
                "episode_title": self.ep_title_entry.get().strip(),
                "episode_guest": self._get_episode_guest_id(),
                "lock_guest": bool(self.lock_guest_var.get()),
                "academic_level": "university" if "University" in self.academic_level_menu.get() else "general",
                "voice_engine": self.voice_engine_menu.get(),
                "host_voice": self.doc_voice_menu.get(),
                "guest_voice": self.friend_voice_menu.get(),
                "music_style": MUSIC_PRESET_MAP.get(self.music_preset_menu.get(), "interstellar_organ"),
                "music_volume": round(float(self.bg_music_vol_var.get()), 3),
                "custom_music_path": self.bg_music_entry.get().strip(),
                "export_mode": EXPORT_MAP.get(self.export_menu.get(), "both"),
                "show_captions": bool(self.show_captions_var.get()),
                "show_chapter_bar": bool(self.chapter_bar_var.get()),
                "include_title_card": bool(self.title_card_var.get()),
                "include_summary_card": bool(self.summary_card_var.get()),
                "bg_music_enabled": bool(self.bg_music_var.get()),
                "smooth_transitions": bool(self.smooth_trans_var.get()),
                "lively_mode": bool(self.lively_mode_var.get()),
                "show_nameplates": bool(self.show_nameplates_var.get()),
                "clips": self.clips,
            }
            (BASE_DIR / "session_state.json").write_text(
                json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            if self.clips:
                (BASE_DIR / "storyboard.json").write_text(
                    json.dumps(self.clips, indent=2, ensure_ascii=False), encoding="utf-8"
                )
            if not silent:
                self._log("تم حفظ الجلسة والمشروع بالكامل (session_state.json)")
        except Exception:
            pass

    def _load_session(self) -> None:
        """Restore the last saved workspace (script, title, settings, storyboard) on startup."""
        sf = BASE_DIR / "session_state.json"
        if not sf.exists():
            self._load_default_storyboard()
            return
        try:
            st = json.loads(sf.read_text(encoding="utf-8"))
            s = UI_STRINGS[self.ui_lang]
            if st.get("project_name"):
                self.project_entry.delete(0, "end")
                self.project_entry.insert(0, st["project_name"])
            if st.get("script_text"):
                self.script_box.delete("1.0", "end")
                self.script_box.insert("1.0", st["script_text"])
            if st.get("instructions") is not None:
                self.inst_entry.delete(0, "end")
                self.inst_entry.insert(0, st["instructions"])
            if st.get("episode_title"):
                self.ep_title_entry.delete(0, "end")
                self.ep_title_entry.insert(0, st["episode_title"])
            if st.get("episode_guest") in GUEST_CAST:
                self.episode_guest_menu.set(GUEST_CAST[st["episode_guest"]]["label"])
            if "lock_guest" in st:
                self.lock_guest_var.set(bool(st["lock_guest"]))
            if st.get("academic_level") == "general":
                self.academic_level_menu.set(s["acad_levels"][1])
            if st.get("host_voice") in KOKORO_VOICE_OPTIONS:
                self.doc_voice_menu.set(st["host_voice"])
            if st.get("guest_voice") in KOKORO_VOICE_OPTIONS:
                self.friend_voice_menu.set(st["guest_voice"])
            ms = st.get("music_style", "interstellar_organ")
            ms_idx = 0 if ms == "interstellar_organ" else (1 if ms == "space_ambient" else 2)
            self.music_preset_menu.set(s["music_presets"][ms_idx])
            if "music_volume" in st:
                v = max(0.05, min(0.60, float(st["music_volume"])))
                self.bg_music_vol_var.set(v)
                self._on_music_vol_changed(v)
            if st.get("custom_music_path"):
                self.bg_music_entry.delete(0, "end")
                self.bg_music_entry.insert(0, st["custom_music_path"])
            em = st.get("export_mode", "both")
            em_idx = 0 if em == "separate" else (1 if em == "full_only" else 2)
            self.export_menu.set(s["export_modes"][em_idx])
            for key, var in [
                ("show_captions", self.show_captions_var),
                ("show_chapter_bar", self.chapter_bar_var),
                ("include_title_card", self.title_card_var),
                ("include_summary_card", self.summary_card_var),
                ("bg_music_enabled", self.bg_music_var),
                ("smooth_transitions", self.smooth_trans_var),
                ("lively_mode", self.lively_mode_var),
                ("show_nameplates", self.show_nameplates_var),
            ]:
                if key in st:
                    var.set(bool(st[key]))
            if isinstance(st.get("clips"), list) and st["clips"]:
                self.clips = st["clips"]
                self._refresh_clip_list()
                self._select_clip(0)
            else:
                self._load_default_storyboard()
            self._log(f"تم استرجاع آخر جلسة عمل تلقائياً ({st.get('project_name', 'astro_demo')} — {len(self.clips)} مشهد)")
        except Exception:
            self._load_default_storyboard()

    def _on_close(self) -> None:
        self._save_session(silent=True)
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        self.destroy()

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
        if self._active_voice_engine_id() != "voicestudio":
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
        s = UI_STRINGS[self.ui_lang]
        spk_val = c.get("speaker") or "doc"
        self.speaker_menu.set(s["speakers"][1] if spk_val == "friend" else s["speakers"][0])
        clip_guest_raw = (c.get("guest") or "").strip()
        if clip_guest_raw and clip_guest_raw in GUEST_CAST:
            self.clip_guest_menu.set(GUEST_CAST[clip_guest_raw]["label"])
        else:
            self.clip_guest_menu.set(s["ep_default_guest"])
        doc_em = c.get("doc_emotion") or "neutral"
        self.doc_em_menu.set(doc_em if doc_em in EMOTIONS else "neutral")
        fr_em = c.get("friend_emotion") or "neutral"
        self.fr_em_menu.set(fr_em if fr_em in EMOTIONS else "neutral")
        sfx_val = c.get("sfx") or ""
        self.sfx_menu.set(sfx_val if sfx_val in SFX_OPTIONS else "")
        prop_val = c.get("prop_icon") or ""
        self.prop_icon_menu.set(prop_val if prop_val in PROP_ICONS else "")
        sim_val = c.get("board_sim") or ""
        self.board_sim_menu.set(sim_val if sim_val in BOARD_SIMS else "")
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
        c["speaker"] = "friend" if self.speaker_menu.get() in ("الضيف", "guest") else "doc"
        cg_val = self.clip_guest_menu.get()
        c["guest"] = "" if cg_val in ("(الضيف الافتراضي للحلقة)", "(Episode Default)") else GUEST_LABEL_TO_ID.get(cg_val, "")
        c["doc_emotion"] = self.doc_em_menu.get()
        c["friend_emotion"] = self.fr_em_menu.get()
        c["sfx"] = self.sfx_menu.get()
        c["prop_icon"] = self.prop_icon_menu.get()
        c["board_sim"] = self.board_sim_menu.get()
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
            self._save_session(silent=True)
            self._log(f"تم تحديث المشهد #{self.selected_idx + 1} [{c['mode']} | {c['background']}].")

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
        self._save_session(silent=False)
        self._log(f"تم حفظ {len(self.clips)} مشهد + السكريبت والإعدادات تلقائياً")

    def _browse_media(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Board Media (Image / Video)", "*.png;*.jpg;*.jpeg;*.webp;*.mp4;*.mov;*.webm")]
        )
        if path:
            self.img_entry.delete(0, "end")
            self.img_entry.insert(0, path)

    def _generate_sketch_now(self) -> None:
        if self.selected_idx is None or self.selected_idx >= len(self.clips):
            messagebox.showwarning("لا يوجد مشهد محدد", "اختر مشهدًا أولاً لتوليد رسم علمي له.")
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

        self.btn_gen_sketch.configure(state="disabled", text="جاري التوليد...")
        self._log(f"مشهد #{clip_idx + 1}: جاري توليد رسم علمي عبر Gemini...")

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
            self.btn_gen_sketch.configure(state="normal", text=UI_STRINGS[self.ui_lang]["gen_sketch"])

    def _on_sketch_error(self, err_msg: str) -> None:
        try:
            self._log(f"خطأ في توليد الرسم: {err_msg}")
        finally:
            self.btn_gen_sketch.configure(state="normal", text=UI_STRINGS[self.ui_lang]["gen_sketch"])

    def _browse_audio(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Audio Files", "*.wav;*.mp3;*.ogg;*.m4a")])
        if path:
            self.custom_audio_entry.delete(0, "end")
            self.custom_audio_entry.insert(0, path)

    def _on_music_vol_changed(self, val: float) -> None:
        self.music_vol_lbl.configure(text=f"{int(round(float(val) * 100))}%")

    def _get_music_settings(self) -> tuple[bool, str, str, float]:
        enabled = bool(self.bg_music_var.get())
        preset = MUSIC_PRESET_MAP.get(self.music_preset_menu.get(), "interstellar_organ")
        raw_path = (self.bg_music_entry.get() or "").strip()
        custom_path = raw_path if (preset == "custom" and raw_path) else ""
        vol = round(float(self.bg_music_vol_var.get()), 3)
        return enabled, custom_path, (preset if preset != "custom" else "interstellar_organ"), vol

    def _toggle_music_preview(self) -> None:
        if self._music_playing:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
            self._music_playing = False
            self.btn_test_music.configure(text="▶")
            self._log("[Music Preview] Stopped.")
            return

        _, custom_path, preset, _ = self._get_music_settings()
        self.btn_test_music.configure(state="disabled", text="...")

        def worker() -> None:
            try:
                if custom_path and Path(custom_path).exists():
                    target = Path(custom_path)
                else:
                    target = get_builtin_music_path(BASE_DIR / "assets" / "music", preset=preset)
                if target.suffix.lower() == ".wav":
                    winsound.PlaySound(None, winsound.SND_PURGE)
                    winsound.PlaySound(str(target), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
                    self._music_playing = True
                    self._ui_queue.put(("call", lambda: self.btn_test_music.configure(state="normal", text="⏹")))
                    self._log(f"[Music Preview] Playing {target.name} (click ⏹ to stop)")
                else:
                    os.startfile(str(target))
                    self._ui_queue.put(("call", lambda: self.btn_test_music.configure(state="normal", text="▶")))
                    self._log(f"[Music Preview] Opened external player for {target.name}")
            except Exception as exc:
                self._music_playing = False
                self._ui_queue.put(("call", lambda: self.btn_test_music.configure(state="normal", text="▶")))
                self._log(f"[Music Preview Error] {exc}")

        threading.Thread(target=worker, daemon=True).start()

    def _browse_music(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Music Files", "*.mp3;*.wav;*.ogg;*.m4a")])
        if path:
            self.bg_music_entry.delete(0, "end")
            self.bg_music_entry.insert(0, path)
            self.music_preset_menu.set(UI_STRINGS[self.ui_lang]["music_presets"][2])
            self._log(f"[Music] Selected custom file: {Path(path).name}")

    def _open_clips_folder(self) -> None:
        project = self.project_entry.get().strip() or "astro_demo"
        clips_dir = BASE_DIR / "output" / project / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(clips_dir))

    def _merge_now(self) -> None:
        project = self.project_entry.get().strip() or "astro_demo"
        bg_music_enabled, bg_music_path, bg_music_preset, bg_music_volume = self._get_music_settings()
        smooth_transitions = bool(self.smooth_trans_var.get())
        try:
            full_path = merge_project_clips(
                BASE_DIR,
                project,
                include_overlays=False,
                bg_music_enabled=bg_music_enabled,
                bg_music_path=bg_music_path,
                bg_music_preset=bg_music_preset,
                bg_music_volume=bg_music_volume,
                smooth_transitions=smooth_transitions,
            )
            self._log(
                f"Merged full video: {full_path} "
                f"(music={'ON' if bg_music_enabled else 'OFF'} [{bg_music_preset} @ {int(bg_music_volume*100)}%], "
                f"crossfade={'ON' if smooth_transitions else 'OFF'})"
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
            messagebox.showwarning("السكريبت فارغ", "من فضلك الصق السكريبت الإنجليزي أولاً.")
            return

        instructions = (self.inst_entry.get() or "").strip()
        backend = "offline" if self.offline_fast_var.get() else self.backend_var.get()
        model_choice = self.gemini_model_menu.get()
        acad_level = "university" if "University" in self.academic_level_menu.get() else "general"
        lock_guest = bool(self.lock_guest_var.get())

        self._director_running = True
        self.btn_run_director.configure(state="disabled", text="جاري الإخراج...")
        self._log("جاري التقسيم السريع أوفلاين..." if backend == "offline" else f"جاري تشغيل المخرج الذكي ({acad_level})...")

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
            self._save_session(silent=True)
            self._log(msg)
        finally:
            self._director_running = False
            self.btn_run_director.configure(state="normal", text=UI_STRINGS[self.ui_lang]["run_dir"])

    def _on_director_error(self, err_msg: str) -> None:
        try:
            self._log(f"خطأ المخرج الذكي: {err_msg}")
            messagebox.showerror("AI Director Error", err_msg)
        finally:
            self._director_running = False
            self.btn_run_director.configure(state="normal", text=UI_STRINGS[self.ui_lang]["run_dir"])

    def _start_render(self, selected_only: bool) -> None:
        if not self.clips:
            messagebox.showwarning("لا توجد مشاهد", "أضف مشاهد أو شغّل المخرج الذكي قبل الرندر.")
            return
        self._save_session(silent=True)
        indices = [self.selected_idx] if (selected_only and self.selected_idx is not None) else list(range(len(self.clips)))
        project = self.project_entry.get().strip() or "astro_demo"
        export_mode = "separate" if selected_only else EXPORT_MAP.get(self.export_menu.get(), "separate")
        voice_engine = self._active_voice_engine_id()

        voice_overrides = None
        if voice_engine == "kokoro":
            voice_overrides = {
                "doc": parse_kokoro_voice_id(self.doc_voice_menu.get(), HOST_PROFILE["kokoro_voice"]),
                "friend": parse_kokoro_voice_id(self.friend_voice_menu.get(), "af_bella"),
            }
        elif voice_engine == "voicestudio":
            voice_overrides = {
                "doc": parse_kokoro_voice_id(self.doc_voice_menu.get(), "demo0001"),
                "friend": parse_kokoro_voice_id(self.friend_voice_menu.get(), "demo0001"),
            }
        default_guest = self._get_episode_guest_id()
        lock_guest = bool(self.lock_guest_var.get())
        show_nameplates = bool(self.show_nameplates_var.get())
        show_captions = bool(self.show_captions_var.get())
        show_chapter_bar = bool(self.chapter_bar_var.get())
        include_title_card = bool(self.title_card_var.get()) and not selected_only
        include_summary_card = bool(self.summary_card_var.get()) and not selected_only
        ep_title = (self.ep_title_entry.get() or "").strip() or project.replace("_", " ")
        bg_music_enabled, bg_music_path, bg_music_preset, bg_music_volume = self._get_music_settings()
        smooth_transitions = bool(self.smooth_trans_var.get())
        lively_mode = bool(self.lively_mode_var.get())
        resume_existing = bool(self.resume_render_var.get()) and not selected_only
        instructions = (self.inst_entry.get() or "").strip()

        self.btn_render_one.configure(state="disabled")
        self.btn_render_all.configure(state="disabled")
        self.progress_bar.set(0.0)
        voice_note = (
            f"{voice_engine}(Host={voice_overrides['doc']}, Guest={voice_overrides['friend']})"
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
                    bg_music_preset=bg_music_preset,
                    bg_music_volume=bg_music_volume,
                    smooth_transitions=smooth_transitions,
                    lively_mode=lively_mode,
                    resume_existing=resume_existing,
                    progress_cb=lambda pct, msg: self._ui_queue.put(
                        ("call", lambda p=pct, m=msg: self._update_progress(p, m))
                    ),
                )
                self._ui_queue.put(("call", self._sync_selected_media_field))
                self._ui_queue.put(("call", self._open_clips_folder))
            except Exception as exc:
                err_msg = str(exc)
                self._ui_queue.put(
                    ("call", lambda m=err_msg: self._log(f"Render Error: {m}\n💡 نصيحة: فعّل خيار 'استكمال الرندر' واضغط 'رندر كل المشاهد' ليكمل من آخر مشهد بدون إعادة البداية."))
                )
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