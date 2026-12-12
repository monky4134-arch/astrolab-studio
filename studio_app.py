"""
AstroLab Studio v12 — Modern Tabbed Dark-Cosmic Desktop Studio (customtkinter).
Clean 4-step studio workflow with zero clutter:
  1. Script & AI Director
  2. Storyboard & Tabbed Clip Inspector (Basic / Board & Science / Advanced)
  3. Cast, Voices (Kokoro / VoiceStudio / Edge / Gemini) & Music (Interstellar Organ + Volume)
  4. Render & Export Dashboard (Resume Render, Auto-Save Session, Live Terminal Log)
"""
import json
import math
import os
import queue
import threading
import tkinter as tk
import winsound
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from engine.proc_utils import install_silent_subprocess_patch

install_silent_subprocess_patch()

from director import generate_clips, get_available_gemini_models
from engine.gemini_keys import get_key_pool
from engine.lab_tools import (
    ASTRO_FORMULA_LABELS,
    ASTRO_FORMULA_MAP,
    estimate_video_duration_sec,
    format_mmss,
    get_system_telemetry,
    render_single_preview_frame,
)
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

# --- Modern Cosmic Studio Color Palette ---
BG_APP = "#0B0F19"
BG_SIDEBAR = "#101625"
BG_CARD = "#151D2E"
BG_CARD_ALT = "#1A2438"
BG_INPUT = "#0E1422"
BORDER_SUBTLE = "#24324A"
ACCENT_BLUE = "#3B82F6"
ACCENT_BLUE_HOVER = "#2563EB"
ACCENT_INDIGO = "#6366F1"
ACCENT_INDIGO_HOVER = "#4F46E5"
ACCENT_GREEN = "#10B981"
ACCENT_GREEN_HOVER = "#059669"
ACCENT_AMBER = "#D97706"
ACCENT_AMBER_HOVER = "#B45309"
TEXT_MUTED = "#94A3B8"

LAB_THEMES = {
    "Observatory Blue": {"accent": "#3B82F6", "hover": "#2563EB", "ring": "#38BDF8", "sphere": "#60A5FA", "moon": "#FBBF24"},
    "Mission Control Cyan": {"accent": "#06B6D4", "hover": "#0891B2", "ring": "#22D3EE", "sphere": "#34D399", "moon": "#A7F3D0"},
    "Event Horizon Gold": {"accent": "#D97706", "hover": "#B45309", "ring": "#FBBF24", "sphere": "#F59E0B", "moon": "#FEF3C7"},
}

UI_STRINGS = {
    "ar": {
        "title": "AstroLab Studio — استوديو وثائقيات الفيزياء الفلكية",
        "brand_sub": "وثائقيات الفيزياء الفلكية",
        "lang_btn": "🌐 English",
        "save_btn": "💾 حفظ",
        "project": "المشروع:",
        "projects_lbl": "الحلقات:",
        "ep_title": "عنوان الحلقة:",
        # Navigation tabs
        "nav_script": "📝  السكريبت والإخراج",
        "nav_board": "🎬  المشاهد والتعديل",
        "nav_audio": "🎙️  الأصوات والموسيقى",
        "nav_render": "🚀  التصدير والرندر",
        # Page 1: Script
        "p1_hdr": "السكريبت والمخرج الذكي",
        "p1_sub": "اكتب أو الصق حوار الحلقة (بالإنجليزي) وسيب المخرج الذكي يقسمه لمشاهد احترافية.",
        "script_lbl": "نص السكريبت / الحوار:",
        "inst_lbl": "توجيهات إضافية للمخرج (اختياري):",
        "acad_style": "الأسلوب الأكاديمي:",
        "run_dir": "✨ تشغيل المخرج الذكي",
        "offline_fast": "تقسيم سريع أوفلاين",
        # Page 2: Storyboard
        "p2_hdr": "مشاهد الحلقة",
        "add_clip": "+ مشهد جديد",
        "tab_basic": "الأساسي",
        "tab_science": "السبورة والعلم",
        "tab_adv": "متقدم",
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
        "wb_eq": "نص السبورة / معادلات LaTeX:",
        "formula_bank": "📐 معادلة جاهزة:",
        "live_preview": "🔭 معاينة حية للمشهد",
        "chap_cit": "الفصل / المرجع العلمي:",
        "chart_lbl": "رسم بياني مقارن:",
        "board_media": "وسائط السبورة (صورة/فيديو):",
        "gen_sketch": "✨ توليد رسم ذكي",
        "delay_lbl": "تأخير ظهور السبورة (ث):",
        "cust_aud": "صوت مخصص (.wav/.mp3):",
        "dlg_lbl": "نص الحوار (إنجليزي):",
        "apply_clip": "✅ تطبيق التعديلات على المشهد",
        "browse": "استعراض",
        # Page 3: Audio & Cast
        "p3_cast_hdr": "الشخصيات والأصوات",
        "p3_music_hdr": "الموسيقى والإخراج البصري",
        "ep_guest": "ضيف الحلقة:",
        "lock_guest": "تثبيت ضيف واحد فقط للحلقة",
        "voice_eng": "محرك الصوت:",
        "host_voice": "صوت المحاور (Astro):",
        "guest_voice": "صوت الضيف:",
        "music_style": "نوع الموسيقى:",
        "music_vol": "مستوى الموسيقى:",
        "music_bed": "ملف موسيقى مخصص:",
        "captions": "ترجمة متحركة (Captions)",
        "chapter_bar": "شريط الفصول الجامعي",
        "title_card": "مقدمة الحلقة (Title Card)",
        "recap_card": "بطاقة ملخص النهاية (Recap)",
        "space_music": "موسيقى الخلفية التلقائية",
        "crossfades": "انتقالات ناعمة (Crossfades)",
        "lively_mode": "تفاعل وحيوية عالية",
        "nameplates": "إظهار شريط الاسم",
        # Page 4: Render
        "p4_hdr": "التصدير والرندر",
        "p4_sub": "كل التعديلات بتتحفظ تلقائياً — ولو الرندر وقف في النص تقدر تكمله من نفس النقطة.",
        "export_lbl": "وضع التصدير:",
        "resume_render": "استكمال الرندر (تخطي المشاهد المكتملة)",
        "shorts_9x16": "تصدير نسخة شورتس 9:16 (Shorts)",
        "render_all": "🎬  رندر كل المشاهد",
        "render_one": "🎞️  رندر المشهد المحدد",
        "merge_all": "🧩  دمج الكليبات في فيديو كامل",
        "open_clips": "📂  فتح مجلد الإخراج",
        "live_log": "السجل المباشر (Live Log):",
        # Dropdowns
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
        "title": "AstroLab Studio — University Astrophysics Documentary Pipeline",
        "brand_sub": "Astrophysics Documentary Studio",
        "lang_btn": "🌐 العربية",
        "save_btn": "💾 Save",
        "project": "Project:",
        "projects_lbl": "Episodes:",
        "ep_title": "Episode Title:",
        # Navigation tabs
        "nav_script": "📝  Script & AI",
        "nav_board": "🎬  Storyboard",
        "nav_audio": "🎙️  Audio & Cast",
        "nav_render": "🚀  Render & Export",
        # Page 1: Script
        "p1_hdr": "Script & AI Director",
        "p1_sub": "Paste your English dialogue script and let the AI Director build a full documentary storyboard.",
        "script_lbl": "Dialogue / Documentary Script:",
        "inst_lbl": "Director Instructions (Optional):",
        "acad_style": "Academic Style:",
        "run_dir": "✨ Run AI Director",
        "offline_fast": "Offline Fast Split",
        # Page 2: Storyboard
        "p2_hdr": "Storyboard Clips",
        "add_clip": "+ Add Clip",
        "tab_basic": "Basic",
        "tab_science": "Board & Science",
        "tab_adv": "Advanced",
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
        "wb_eq": "Whiteboard / LaTeX Equations:",
        "formula_bank": "📐 Formula Bank:",
        "live_preview": "🔭 Live Frame Preview",
        "chap_cit": "Chapter / Citation:",
        "chart_lbl": "Data Chart (Label:Val | ...):",
        "board_media": "Board Media (Image / Video):",
        "gen_sketch": "✨ Generate Sketch",
        "delay_lbl": "Board Reveal Delay (sec):",
        "cust_aud": "Custom Audio (.wav/.mp3):",
        "dlg_lbl": "Dialogue Text:",
        "apply_clip": "✅ Apply Changes to Clip",
        "browse": "Browse",
        # Page 3: Audio & Cast
        "p3_cast_hdr": "Cast & Voices",
        "p3_music_hdr": "Music & Visual Polish",
        "ep_guest": "Episode Guest:",
        "lock_guest": "Lock 1 Guest per Episode",
        "voice_eng": "Voice Engine:",
        "host_voice": "Host Voice (Astro):",
        "guest_voice": "Guest Voice:",
        "music_style": "Music Style:",
        "music_vol": "Music Volume:",
        "music_bed": "Custom Music File:",
        "captions": "Animated Captions",
        "chapter_bar": "University Chapter Bar",
        "title_card": "Episode Title Card",
        "recap_card": "Closing Recap Card",
        "space_music": "Background Music Bed",
        "crossfades": "Smooth Crossfades",
        "lively_mode": "Lively Energy Mode",
        "nameplates": "Show Nameplates",
        # Page 4: Render
        "p4_hdr": "Render & Export",
        "p4_sub": "Your workspace auto-saves continuously. Enable Resume Render to continue interrupted renders.",
        "export_lbl": "Export Mode:",
        "resume_render": "Resume Render (Skip Done Clips)",
        "shorts_9x16": "Also Export 9:16 Vertical Shorts",
        "render_all": "🎬  Render All Clips",
        "render_one": "🎞️  Render Selected Clip",
        "merge_all": "🧩  Merge Clips into Full Video",
        "open_clips": "📂  Open Output Folder",
        "live_log": "Live Log:",
        # Dropdowns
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
SKETCH_STYLES = ["diagram", "photo"]
BACKGROUNDS = ["observatory_lounge", "astro_whiteboard", "star_map_board", "physics_chalkboard", "deep_space_stage"]
EMOTIONS = ["neutral", "playful", "excited", "amazed", "laughing", "shocked", "confused", "skeptical", "sarcastic", "angry", "facepalm"]
SFX_OPTIONS = ["", "pop", "whoosh", "ding", "cosmic_boom", "sparkle", "sci_fi_blip", "chalk", "boing", "wow_shimmer", "gasp_whoosh", "comic_pop"]
CAMERAS = ["auto_speaker_focus", "dramatic_punch_in", "none", "slow_zoom_in", "focus_speaker", "zoom_to_board"]
MOVE_ACTIONS = ["none", "walk_to_board", "step_forward", "step_back"]
OVERLAY_FORMATS = ["green_screen", "transparent"]
EXPORT_MAP = {
    "كليبات منفصلة فقط": "separate",
    "فيديو كامل مدمج فقط": "full_only",
    "الاثنين معًا (كليبات + فيديو كامل)": "both",
    "Separate Clips Only": "separate",
    "Full Merged Video Only": "full_only",
    "Both (Clips + Full Video)": "both",
}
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

        self.configure(fg_color=BG_APP)
        self.title(UI_STRINGS["ar"]["title"])
        self.geometry("1280x820")
        self.minsize(1060, 680)

        self.clips: list[dict] = []
        self.selected_idx: int | None = None
        self._clip_buttons: list[ctk.CTkButton] = []
        self._director_running = False
        self._music_playing = False
        self._ui_queue: queue.Queue = queue.Queue()
        self.ui_lang = "ar"
        self._i18n_widgets: list[tuple[object, str]] = []
        self._pages: dict[str, ctk.CTkFrame] = {}
        self._nav_btns: dict[str, ctk.CTkButton] = {}
        self._active_page = "script"
        self._theme_name = "Observatory Blue"
        self._orb_angle = 0.0
        self._preview_ctk_img = None

        self._build_ui()
        self._load_session()
        self._refresh_projects_dropdown()
        self._switch_page("script")
        self._update_render_summary()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(80, self._poll_ui_queue)
        self.after(60, self._animate_3d_observatory)
        self.after(600, self._poll_telemetry)
        threading.Thread(target=self._populate_gemini_models, daemon=True).start()

    def _reg(self, widget, key: str):
        self._i18n_widgets.append((widget, key))
        return widget

    def _card(self, parent, **kwargs) -> ctk.CTkFrame:
        opts = {
            "fg_color": BG_CARD,
            "corner_radius": 14,
            "border_width": 1,
            "border_color": BORDER_SUBTLE,
        }
        opts.update(kwargs)
        return ctk.CTkFrame(parent, **opts)

    def _switch_page(self, page_id: str) -> None:
        self._active_page = page_id
        for pid, frame in self._pages.items():
            if pid == page_id:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()
        th = LAB_THEMES.get(self._theme_name, LAB_THEMES["Observatory Blue"])
        for pid, btn in self._nav_btns.items():
            if pid == page_id:
                btn.configure(fg_color=th["accent"], text_color="#FFFFFF", hover_color=th["hover"])
            else:
                btn.configure(fg_color="transparent", text_color="#CBD5E1", hover_color=BG_CARD_ALT)
        if page_id == "render":
            self._update_render_summary()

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
        self._update_render_summary()
        self._log("تم التبديل إلى الواجهة العربية" if new_lang == "ar" else "Switched UI to English")

    def _build_ui(self) -> None:
        s = UI_STRINGS[self.ui_lang]
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # ==================== TOP HEADER BAR ====================
        header = ctk.CTkFrame(self, height=58, fg_color=BG_SIDEBAR, corner_radius=0, border_width=0)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(2, weight=1)

        brand_box = ctk.CTkFrame(header, fg_color="transparent")
        brand_box.grid(row=0, column=0, padx=(18, 16), pady=10, sticky="w")
        ctk.CTkLabel(
            brand_box, text="🪐  AstroLab Studio", font=ctk.CTkFont(size=18, weight="bold"), text_color="#F8FAFC"
        ).pack(side="left")

        # Project + Episode Title inline pills + Projects Hub Switcher
        meta_bar = ctk.CTkFrame(header, fg_color="transparent")
        meta_bar.grid(row=0, column=1, columnspan=2, padx=8, pady=10, sticky="ew")
        meta_bar.grid_columnconfigure(5, weight=1)

        self._reg(ctk.CTkLabel(meta_bar, text=s["projects_lbl"], text_color=TEXT_MUTED), "projects_lbl").grid(row=0, column=0, padx=(0, 5))
        self.projects_menu = ctk.CTkOptionMenu(
            meta_bar, values=["astro_demo"], width=140, fg_color=BG_CARD_ALT, command=self._on_project_selected
        )
        self.projects_menu.grid(row=0, column=1, padx=(0, 12))

        self._reg(ctk.CTkLabel(meta_bar, text=s["project"], text_color=TEXT_MUTED), "project").grid(row=0, column=2, padx=(0, 5))
        self.project_entry = ctk.CTkEntry(meta_bar, width=135, fg_color=BG_INPUT, border_color=BORDER_SUBTLE)
        self.project_entry.insert(0, "astro_demo")
        self.project_entry.grid(row=0, column=3, padx=(0, 12))

        self._reg(ctk.CTkLabel(meta_bar, text=s["ep_title"], text_color=TEXT_MUTED), "ep_title").grid(row=0, column=4, padx=(0, 5))
        self.ep_title_entry = ctk.CTkEntry(
            meta_bar, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Event Horizons & Relativity"
        )
        self.ep_title_entry.insert(0, "Event Horizons & Relativity")
        self.ep_title_entry.grid(row=0, column=5, sticky="ew", padx=(0, 8))

        # Right Header Actions (Save + Lang)
        hdr_actions = ctk.CTkFrame(header, fg_color="transparent")
        hdr_actions.grid(row=0, column=3, padx=(6, 18), pady=10, sticky="e")
        self._reg(
            ctk.CTkButton(
                hdr_actions, text=s["save_btn"], width=86, height=32, corner_radius=8,
                fg_color=BG_CARD_ALT, hover_color="#26344F", border_width=1, border_color=BORDER_SUBTLE,
                command=self._save_json,
            ),
            "save_btn",
        ).pack(side="left", padx=(0, 8))
        self._reg(
            ctk.CTkButton(
                hdr_actions, text=s["lang_btn"], width=98, height=32, corner_radius=8,
                fg_color=ACCENT_INDIGO, hover_color=ACCENT_INDIGO_HOVER, command=self._toggle_language,
            ),
            "lang_btn",
        ).pack(side="left")

        # ==================== LEFT NAVIGATION SIDEBAR ====================
        sidebar = ctk.CTkFrame(self, width=220, fg_color=BG_SIDEBAR, corner_radius=0)
        sidebar.grid(row=1, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(7, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        # Live 3D Rotating Wireframe Planet / Accretion Disk Observatory Canvas
        orb_card = ctk.CTkFrame(sidebar, fg_color="#090D18", corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
        orb_card.grid(row=0, column=0, padx=12, pady=(12, 6), sticky="ew")
        self.orb_canvas = tk.Canvas(orb_card, width=190, height=106, bg="#090D18", highlightthickness=0)
        self.orb_canvas.pack(padx=2, pady=2)

        self._reg(
            ctk.CTkLabel(sidebar, text=s["brand_sub"], font=ctk.CTkFont(size=12), text_color=TEXT_MUTED),
            "brand_sub",
        ).grid(row=1, column=0, padx=16, pady=(2, 10), sticky="w")

        nav_items = [
            ("script", "nav_script"),
            ("board", "nav_board"),
            ("audio", "nav_audio"),
            ("render", "nav_render"),
        ]
        for idx, (pid, skey) in enumerate(nav_items, start=2):
            btn = self._reg(
                ctk.CTkButton(
                    sidebar,
                    text=s[skey],
                    anchor="w",
                    height=44,
                    corner_radius=10,
                    font=ctk.CTkFont(size=14, weight="bold"),
                    fg_color="transparent",
                    hover_color=BG_CARD_ALT,
                    command=lambda p=pid: self._switch_page(p),
                ),
                skey,
            )
            btn.grid(row=idx, column=0, padx=12, pady=4, sticky="ew")
            self._nav_btns[pid] = btn

        # Sidebar bottom mini-status card
        status_card = ctk.CTkFrame(sidebar, fg_color=BG_CARD, corner_radius=10, border_width=1, border_color=BORDER_SUBTLE)
        status_card.grid(row=8, column=0, padx=12, pady=12, sticky="ew")
        self.sidebar_status_lbl = ctk.CTkLabel(
            status_card,
            text="0 clips  •  Auto-Save ON",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
            justify="left",
        )
        self.sidebar_status_lbl.pack(padx=12, pady=10, anchor="w")

        # ==================== MAIN CONTENT CONTAINER ====================
        main_area = ctk.CTkFrame(self, fg_color=BG_APP, corner_radius=0)
        main_area.grid(row=1, column=1, sticky="nsew", padx=18, pady=(14, 8))
        main_area.grid_rowconfigure(0, weight=1)
        main_area.grid_columnconfigure(0, weight=1)

        # ==================== BOTTOM LAB TELEMETRY BAR ====================
        tele_bar = ctk.CTkFrame(self, height=34, fg_color="#090D16", corner_radius=0, border_width=1, border_color=BORDER_SUBTLE)
        tele_bar.grid(row=2, column=0, columnspan=2, sticky="ew")
        tele_bar.grid_columnconfigure(1, weight=1)
        self.tele_left_lbl = ctk.CTkLabel(
            tele_bar, text="📡 VoiceStudio: Checking...   |   🧠 RAM: --   |   ⏱️ Est. Video: 00:00",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED,
        )
        self.tele_left_lbl.grid(row=0, column=0, padx=16, pady=4, sticky="w")
        theme_box = ctk.CTkFrame(tele_bar, fg_color="transparent")
        theme_box.grid(row=0, column=2, padx=14, pady=3, sticky="e")
        ctk.CTkLabel(theme_box, text="🎨 Lab Theme:", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(side="left", padx=(0, 6))
        self.theme_menu = ctk.CTkOptionMenu(
            theme_box, values=list(LAB_THEMES.keys()), width=155, height=24, font=ctk.CTkFont(size=11),
            command=self._on_theme_changed,
        )
        self.theme_menu.set("Observatory Blue")
        self.theme_menu.pack(side="left")

        self._build_page_script(main_area, s)
        self._build_page_storyboard(main_area, s)
        self._build_page_audio(main_area, s)
        self._build_page_render(main_area, s)

        key_cnt = get_key_pool(BASE_DIR).count
        load_channel_profile(BASE_DIR)
        self._log(
            f"AstroLab Studio جاهز | المحاور=Astro ({HOST_PROFILE['kokoro_voice']}) | {key_cnt} مفتاح Gemini | الحفظ التلقائي مُفعّل"
        )

    # ---------- PAGE 1: SCRIPT & AI DIRECTOR ----------
    def _build_page_script(self, parent, s: dict) -> None:
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_rowconfigure(2, weight=1)
        page.grid_columnconfigure(0, weight=1)
        self._pages["script"] = page

        hdr = ctk.CTkFrame(page, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._reg(
            ctk.CTkLabel(hdr, text=s["p1_hdr"], font=ctk.CTkFont(size=22, weight="bold"), text_color="#F8FAFC"),
            "p1_hdr",
        ).pack(anchor="w")
        self._reg(
            ctk.CTkLabel(hdr, text=s["p1_sub"], font=ctk.CTkFont(size=13), text_color=TEXT_MUTED),
            "p1_sub",
        ).pack(anchor="w", pady=(2, 0))

        # Director Options Card
        opt_card = self._card(page)
        opt_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        opt_card.grid_columnconfigure(1, weight=2)
        opt_card.grid_columnconfigure(3, weight=1)

        self._reg(ctk.CTkLabel(opt_card, text=s["acad_style"], text_color=TEXT_MUTED), "acad_style").grid(
            row=0, column=0, padx=(16, 8), pady=12, sticky="w"
        )
        self.academic_level_menu = ctk.CTkOptionMenu(opt_card, values=s["acad_levels"])
        self.academic_level_menu.set(s["acad_levels"][0])
        self.academic_level_menu.grid(row=0, column=1, padx=(0, 16), pady=12, sticky="ew")

        self.backend_var = ctk.StringVar(value="gemini")
        ctk.CTkOptionMenu(opt_card, values=["gemini", "ollama", "offline"], variable=self.backend_var, width=105).grid(
            row=0, column=2, padx=(0, 8), pady=12, sticky="w"
        )
        self.gemini_model_var = ctk.StringVar(value="Auto (Latest Flash)")
        self.gemini_model_menu = ctk.CTkOptionMenu(
            opt_card, values=["Auto (Latest Flash)"], variable=self.gemini_model_var
        )
        self.gemini_model_menu.grid(row=0, column=3, padx=(0, 16), pady=12, sticky="ew")

        # Main Script Card
        script_card = self._card(page)
        script_card.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        script_card.grid_rowconfigure(1, weight=1)
        script_card.grid_columnconfigure(0, weight=1)

        self._reg(
            ctk.CTkLabel(script_card, text=s["script_lbl"], font=ctk.CTkFont(size=14, weight="bold")),
            "script_lbl",
        ).grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")

        self.script_box = ctk.CTkTextbox(
            script_card, wrap="word", fg_color=BG_INPUT, border_width=1, border_color=BORDER_SUBTLE,
            font=ctk.CTkFont(size=14),
        )
        self.script_box.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="nsew")
        self.script_box.insert(
            "1.0",
            "Astro: Welcome back to AstroLab! Today we explore how general relativity defines the exact boundary of a black hole.\n"
            "Dr. Nova: When a massive star collapses past its Schwarzschild radius, the escape velocity exceeds the speed of light and an event horizon forms.\n"
            "Astro: How does that compare to the escape velocity of Earth, the Sun, or even a neutron star?\n"
            "Dr. Nova: Earth needs just eleven kilometers per second, a neutron star requires half the speed of light, and at the horizon nothing escapes—confirmed directly by the Event Horizon Telescope.\n",
        )

        inst_row = ctk.CTkFrame(script_card, fg_color="transparent")
        inst_row.grid(row=2, column=0, padx=16, pady=(0, 14), sticky="ew")
        inst_row.grid_columnconfigure(1, weight=1)
        self._reg(ctk.CTkLabel(inst_row, text=s["inst_lbl"], text_color=TEXT_MUTED), "inst_lbl").grid(
            row=0, column=0, padx=(0, 10), sticky="w"
        )
        self.inst_entry = ctk.CTkEntry(
            inst_row, fg_color=BG_INPUT, border_color=BORDER_SUBTLE,
            placeholder_text="e.g., physics_chalkboard + black_hole_sim...",
        )
        self.inst_entry.grid(row=0, column=1, sticky="ew")

        # Bottom CTA Bar
        cta_row = ctk.CTkFrame(page, fg_color="transparent")
        cta_row.grid(row=3, column=0, sticky="ew")
        cta_row.grid_columnconfigure(0, weight=1)
        self.btn_run_director = self._reg(
            ctk.CTkButton(
                cta_row, text=s["run_dir"], height=46, corner_radius=12,
                font=ctk.CTkFont(size=15, weight="bold"),
                fg_color=ACCENT_BLUE, hover_color=ACCENT_BLUE_HOVER,
                command=self._run_director,
            ),
            "run_dir",
        )
        self.btn_run_director.grid(row=0, column=0, padx=(0, 16), sticky="ew")

        self.offline_fast_var = ctk.BooleanVar(value=False)
        self.offline_fast_chk = self._reg(
            ctk.CTkSwitch(cta_row, text=s["offline_fast"], variable=self.offline_fast_var),
            "offline_fast",
        )
        self.offline_fast_chk.grid(row=0, column=1, sticky="e")

    # ---------- PAGE 2: STORYBOARD & TABBED INSPECTOR ----------
    def _build_page_storyboard(self, parent, s: dict) -> None:
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_rowconfigure(0, weight=1)
        page.grid_columnconfigure(0, weight=4)
        page.grid_columnconfigure(1, weight=6)
        self._pages["board"] = page

        # Left Card: Clip List
        list_card = self._card(page)
        list_card.grid(row=0, column=0, padx=(0, 12), sticky="nsew")
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)

        lhdr = ctk.CTkFrame(list_card, fg_color="transparent")
        lhdr.grid(row=0, column=0, padx=14, pady=(14, 8), sticky="ew")
        lhdr.grid_columnconfigure(0, weight=1)
        self._reg(
            ctk.CTkLabel(lhdr, text=s["p2_hdr"], font=ctk.CTkFont(size=17, weight="bold")),
            "p2_hdr",
        ).grid(row=0, column=0, sticky="w")
        self._reg(
            ctk.CTkButton(
                lhdr, text=s["add_clip"], width=110, height=32, corner_radius=8,
                fg_color=ACCENT_BLUE, hover_color=ACCENT_BLUE_HOVER, command=self._add_clip,
            ),
            "add_clip",
        ).grid(row=0, column=1, sticky="e")

        self.clip_scroll = ctk.CTkScrollableFrame(list_card, fg_color=BG_INPUT, corner_radius=10)
        self.clip_scroll.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self.clip_scroll.grid_columnconfigure(0, weight=1)

        # Right Card: Live Observatory Preview Monitor + Tabbed Inspector
        insp_card = self._card(page)
        insp_card.grid(row=0, column=1, sticky="nsew")
        insp_card.grid_rowconfigure(1, weight=1)
        insp_card.grid_columnconfigure(0, weight=1)

        # Compact Live Observatory Preview Strip
        prev_bar = ctk.CTkFrame(insp_card, fg_color="#090D18", corner_radius=10, border_width=1, border_color=BORDER_SUBTLE)
        prev_bar.grid(row=0, column=0, padx=14, pady=(12, 4), sticky="ew")
        prev_bar.grid_columnconfigure(0, weight=1)
        self.preview_img_lbl = ctk.CTkLabel(
            prev_bar, text="🔭 اضغط 'معاينة حية' لعرض المشهد المحدد هنا قبل الرندر",
            height=138, text_color=TEXT_MUTED, font=ctk.CTkFont(size=12),
        )
        self.preview_img_lbl.grid(row=0, column=0, padx=10, pady=6, sticky="ew")
        self.btn_live_preview = self._reg(
            ctk.CTkButton(
                prev_bar, text=s["live_preview"], width=168, height=34, corner_radius=8,
                fg_color=ACCENT_INDIGO, hover_color=ACCENT_INDIGO_HOVER, command=self._render_live_preview,
            ),
            "live_preview",
        )
        self.btn_live_preview.grid(row=0, column=1, padx=(4, 10), pady=6)

        self.insp_tabs = ctk.CTkTabview(
            insp_card, fg_color="transparent",
            segmented_button_fg_color=BG_INPUT,
            segmented_button_selected_color=ACCENT_BLUE,
            segmented_button_selected_hover_color=ACCENT_BLUE_HOVER,
            segmented_button_unselected_color=BG_INPUT,
            segmented_button_unselected_hover_color=BG_CARD_ALT,
        )
        self.insp_tabs.grid(row=1, column=0, padx=14, pady=(2, 6), sticky="nsew")

        t_basic = self.insp_tabs.add("🎬 Basic / الأساسي")
        t_sci = self.insp_tabs.add("🧪 Science / السبورة")
        t_adv = self.insp_tabs.add("⚙️ Advanced / متقدم")

        for tb in (t_basic, t_sci, t_adv):
            tb.grid_columnconfigure(1, weight=1)

        # -- Tab 1: Basic --
        self._reg(ctk.CTkLabel(t_basic, text=s["dlg_lbl"], font=ctk.CTkFont(weight="bold")), "dlg_lbl").grid(
            row=0, column=0, columnspan=2, padx=8, pady=(8, 4), sticky="w"
        )
        self.clip_text_box = ctk.CTkTextbox(
            t_basic, height=110, wrap="word", fg_color=BG_INPUT, border_width=1, border_color=BORDER_SUBTLE,
            font=ctk.CTkFont(size=13),
        )
        self.clip_text_box.grid(row=1, column=0, columnspan=2, padx=8, pady=(0, 10), sticky="ew")

        self.speaker_menu = ctk.CTkOptionMenu(t_basic, values=s["speakers"])
        self.mode_menu = ctk.CTkOptionMenu(t_basic, values=MODES, command=self._on_mode_changed)
        self.bg_menu = ctk.CTkOptionMenu(t_basic, values=BACKGROUNDS)
        self.doc_em_menu = ctk.CTkOptionMenu(t_basic, values=EMOTIONS)
        self.fr_em_menu = ctk.CTkOptionMenu(t_basic, values=EMOTIONS)
        self.sfx_menu = ctk.CTkOptionMenu(t_basic, values=SFX_OPTIONS)

        for r_i, (k, w) in enumerate(
            [
                ("f_speaker", self.speaker_menu),
                ("f_mode", self.mode_menu),
                ("f_bg", self.bg_menu),
                ("f_hem", self.doc_em_menu),
                ("f_gem", self.fr_em_menu),
                ("f_sfx", self.sfx_menu),
            ],
            start=2,
        ):
            self._reg(ctk.CTkLabel(t_basic, text=s[k], text_color=TEXT_MUTED), k).grid(
                row=r_i, column=0, padx=8, pady=6, sticky="w"
            )
            w.grid(row=r_i, column=1, padx=8, pady=6, sticky="ew")

        # -- Tab 2: Board & Science --
        self._reg(ctk.CTkLabel(t_sci, text=s["formula_bank"], text_color=TEXT_MUTED), "formula_bank").grid(row=0, column=0, padx=8, pady=5, sticky="w")
        self.formula_menu = ctk.CTkOptionMenu(
            t_sci, values=["-- Select Equation --"] + ASTRO_FORMULA_LABELS, command=self._on_formula_picked
        )
        self.formula_menu.set("-- Select Equation --")
        self.formula_menu.grid(row=0, column=1, padx=8, pady=5, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["wb_eq"], text_color=TEXT_MUTED), "wb_eq").grid(row=1, column=0, padx=8, pady=5, sticky="w")
        self.wb_entry = ctk.CTkEntry(t_sci, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Title\\n$$r_s = \\frac{2GM}{c^2}$$")
        self.wb_entry.grid(row=1, column=1, padx=8, pady=5, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["f_sim"], text_color=TEXT_MUTED), "f_sim").grid(row=2, column=0, padx=8, pady=5, sticky="w")
        self.board_sim_menu = ctk.CTkOptionMenu(t_sci, values=BOARD_SIMS)
        self.board_sim_menu.grid(row=2, column=1, padx=8, pady=5, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["chart_lbl"], text_color=TEXT_MUTED), "chart_lbl").grid(row=3, column=0, padx=8, pady=5, sticky="w")
        self.chart_entry = ctk.CTkEntry(t_sci, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Earth: 11.2 km/s | Sun: 618 km/s")
        self.chart_entry.grid(row=3, column=1, padx=8, pady=5, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["chap_cit"], text_color=TEXT_MUTED), "chap_cit").grid(row=4, column=0, padx=8, pady=5, sticky="w")
        acad_meta = ctk.CTkFrame(t_sci, fg_color="transparent")
        acad_meta.grid(row=4, column=1, padx=8, pady=5, sticky="ew")
        acad_meta.grid_columnconfigure(0, weight=2)
        acad_meta.grid_columnconfigure(1, weight=3)
        self.chapter_entry = ctk.CTkEntry(acad_meta, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="01. Phenomenon")
        self.chapter_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.citation_entry = ctk.CTkEntry(acad_meta, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Ref: Einstein (1915)")
        self.citation_entry.grid(row=0, column=1, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["board_media"], text_color=TEXT_MUTED), "board_media").grid(row=5, column=0, padx=8, pady=5, sticky="w")
        img_row = ctk.CTkFrame(t_sci, fg_color="transparent")
        img_row.grid(row=5, column=1, padx=8, pady=5, sticky="ew")
        img_row.grid_columnconfigure(0, weight=1)
        self.img_entry = ctk.CTkEntry(img_row, fg_color=BG_INPUT, border_color=BORDER_SUBTLE)
        self.img_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._reg(ctk.CTkButton(img_row, text=s["browse"], width=68, command=self._browse_media), "browse").grid(row=0, column=1, padx=(0, 6))
        self.btn_gen_sketch = self._reg(
            ctk.CTkButton(img_row, text=s["gen_sketch"], width=124, fg_color=ACCENT_INDIGO, hover_color=ACCENT_INDIGO_HOVER, command=self._generate_sketch_now),
            "gen_sketch",
        )
        self.btn_gen_sketch.grid(row=0, column=2)

        self._reg(ctk.CTkLabel(t_sci, text=s["f_sketch"], text_color=TEXT_MUTED), "f_sketch").grid(row=6, column=0, padx=8, pady=5, sticky="w")
        self.sketch_style_menu = ctk.CTkOptionMenu(t_sci, values=SKETCH_STYLES)
        self.sketch_style_menu.grid(row=6, column=1, padx=8, pady=5, sticky="ew")

        self._reg(ctk.CTkLabel(t_sci, text=s["delay_lbl"], text_color=TEXT_MUTED), "delay_lbl").grid(row=7, column=0, padx=8, pady=5, sticky="w")
        self.delay_entry = ctk.CTkEntry(t_sci, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="0.0")
        self.delay_entry.grid(row=7, column=1, padx=8, pady=5, sticky="ew")

        sk_row = ctk.CTkFrame(t_sci, fg_color="transparent")
        sk_row.grid(row=8, column=0, columnspan=2, padx=8, pady=6, sticky="w")
        self.show_hand_var = ctk.BooleanVar(value=True)
        self.reveal_color_var = ctk.BooleanVar(value=True)
        self._reg(ctk.CTkSwitch(sk_row, text=s["show_hand"], variable=self.show_hand_var), "show_hand").pack(side="left", padx=(0, 18))
        self._reg(ctk.CTkSwitch(sk_row, text=s["reveal_col"], variable=self.reveal_color_var), "reveal_col").pack(side="left")

        # -- Tab 3: Advanced --
        self.cam_menu = ctk.CTkOptionMenu(t_adv, values=CAMERAS)
        self.move_menu = ctk.CTkOptionMenu(t_adv, values=MOVE_ACTIONS)
        self.prop_icon_menu = ctk.CTkOptionMenu(t_adv, values=PROP_ICONS)
        self.clip_guest_menu = ctk.CTkOptionMenu(t_adv, values=CLIP_GUEST_OPTIONS)
        self.overlay_menu = ctk.CTkOptionMenu(t_adv, values=OVERLAY_FORMATS)

        for r_i, (k, w) in enumerate(
            [
                ("f_cam", self.cam_menu),
                ("f_move", self.move_menu),
                ("f_prop", self.prop_icon_menu),
                ("f_cguest", self.clip_guest_menu),
                ("f_overlay", self.overlay_menu),
            ],
            start=0,
        ):
            self._reg(ctk.CTkLabel(t_adv, text=s[k], text_color=TEXT_MUTED), k).grid(row=r_i, column=0, padx=8, pady=7, sticky="w")
            w.grid(row=r_i, column=1, padx=8, pady=7, sticky="ew")

        self._reg(ctk.CTkLabel(t_adv, text=s["cust_aud"], text_color=TEXT_MUTED), "cust_aud").grid(row=5, column=0, padx=8, pady=7, sticky="w")
        aud_row = ctk.CTkFrame(t_adv, fg_color="transparent")
        aud_row.grid(row=5, column=1, padx=8, pady=7, sticky="ew")
        aud_row.grid_columnconfigure(0, weight=1)
        self.custom_audio_entry = ctk.CTkEntry(aud_row, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Optional: overrides TTS")
        self.custom_audio_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._reg(ctk.CTkButton(aud_row, text=s["browse"], width=70, command=self._browse_audio), "browse").grid(row=0, column=1)

        self.clip_nameplate_var = ctk.BooleanVar(value=False)
        self._reg(ctk.CTkSwitch(t_adv, text=s["clip_np"], variable=self.clip_nameplate_var), "clip_np").grid(
            row=6, column=0, columnspan=2, padx=8, pady=12, sticky="w"
        )

        # Sticky Apply Button at bottom of Inspector
        self._reg(
            ctk.CTkButton(
                insp_card, text=s["apply_clip"], height=40, corner_radius=10,
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER, command=self._apply_clip_edits,
            ),
            "apply_clip",
        ).grid(row=2, column=0, padx=16, pady=(4, 12), sticky="ew")

    # ---------- PAGE 3: AUDIO, CAST & VISUAL POLISH ----------
    def _build_page_audio(self, parent, s: dict) -> None:
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_rowconfigure(0, weight=1)
        page.grid_columnconfigure(0, weight=1)
        page.grid_columnconfigure(1, weight=1)
        self._pages["audio"] = page

        # Left Card: Cast & Voices
        cast_card = self._card(page)
        cast_card.grid(row=0, column=0, padx=(0, 12), sticky="nsew")
        cast_card.grid_columnconfigure(1, weight=1)

        self._reg(
            ctk.CTkLabel(cast_card, text=s["p3_cast_hdr"], font=ctk.CTkFont(size=18, weight="bold")),
            "p3_cast_hdr",
        ).grid(row=0, column=0, columnspan=3, padx=18, pady=(18, 14), sticky="w")

        self._reg(ctk.CTkLabel(cast_card, text=s["ep_guest"], text_color=TEXT_MUTED), "ep_guest").grid(row=1, column=0, padx=(18, 8), pady=10, sticky="w")
        self.episode_guest_menu = ctk.CTkOptionMenu(cast_card, values=GUEST_LABELS, command=self._on_episode_guest_changed)
        self.episode_guest_menu.set(GUEST_CAST["dr_nova"]["label"])
        self.episode_guest_menu.grid(row=1, column=1, columnspan=2, padx=(0, 18), pady=10, sticky="ew")

        self.lock_guest_var = ctk.BooleanVar(value=True)
        self._reg(
            ctk.CTkSwitch(cast_card, text=s["lock_guest"], variable=self.lock_guest_var, command=self._refresh_clip_list),
            "lock_guest",
        ).grid(row=2, column=0, columnspan=3, padx=18, pady=(4, 14), sticky="w")

        self._reg(ctk.CTkLabel(cast_card, text=s["voice_eng"], text_color=TEXT_MUTED), "voice_eng").grid(row=3, column=0, padx=(18, 8), pady=10, sticky="w")
        self.voice_engine_menu = ctk.CTkOptionMenu(cast_card, values=s["voice_engines"], command=self._on_voice_engine_changed)
        self.voice_engine_menu.set(s["voice_engines"][0])
        self.voice_engine_menu.grid(row=3, column=1, padx=(0, 8), pady=10, sticky="ew")
        self.btn_refresh_vs = ctk.CTkButton(
            cast_card, text="↻", width=38, fg_color=ACCENT_INDIGO, hover_color=ACCENT_INDIGO_HOVER, command=self._refresh_voicestudio_voices
        )
        self.btn_refresh_vs.grid(row=3, column=2, padx=(0, 18), pady=10)

        self._reg(ctk.CTkLabel(cast_card, text=s["host_voice"], text_color=TEXT_MUTED), "host_voice").grid(row=4, column=0, padx=(18, 8), pady=10, sticky="w")
        self.doc_voice_menu = ctk.CTkOptionMenu(cast_card, values=KOKORO_VOICE_OPTIONS)
        self.doc_voice_menu.set(get_kokoro_option_for_voice(HOST_PROFILE["kokoro_voice"]))
        self.doc_voice_menu.grid(row=4, column=1, padx=(0, 8), pady=10, sticky="ew")
        self.btn_test_doc = ctk.CTkButton(
            cast_card, text="▶", width=38, fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER, command=lambda: self._preview_voice("doc")
        )
        self.btn_test_doc.grid(row=4, column=2, padx=(0, 18), pady=10)

        self._reg(ctk.CTkLabel(cast_card, text=s["guest_voice"], text_color=TEXT_MUTED), "guest_voice").grid(row=5, column=0, padx=(18, 8), pady=10, sticky="w")
        self.friend_voice_menu = ctk.CTkOptionMenu(cast_card, values=KOKORO_VOICE_OPTIONS)
        self.friend_voice_menu.set(get_kokoro_option_for_voice(GUEST_CAST["dr_nova"]["kokoro_voice"]))
        self.friend_voice_menu.grid(row=5, column=1, padx=(0, 8), pady=10, sticky="ew")
        self.btn_test_friend = ctk.CTkButton(
            cast_card, text="▶", width=38, fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER, command=lambda: self._preview_voice("friend")
        )
        self.btn_test_friend.grid(row=5, column=2, padx=(0, 18), pady=10)

        # Right Card: Music & Visual Switches
        music_card = self._card(page)
        music_card.grid(row=0, column=1, sticky="nsew")
        music_card.grid_columnconfigure(1, weight=1)

        self._reg(
            ctk.CTkLabel(music_card, text=s["p3_music_hdr"], font=ctk.CTkFont(size=18, weight="bold")),
            "p3_music_hdr",
        ).grid(row=0, column=0, columnspan=3, padx=18, pady=(18, 14), sticky="w")

        self._reg(ctk.CTkLabel(music_card, text=s["music_style"], text_color=TEXT_MUTED), "music_style").grid(row=1, column=0, padx=(18, 8), pady=8, sticky="w")
        self.music_preset_menu = ctk.CTkOptionMenu(music_card, values=s["music_presets"])
        self.music_preset_menu.set(s["music_presets"][0])
        self.music_preset_menu.grid(row=1, column=1, padx=(0, 8), pady=8, sticky="ew")
        self.btn_test_music = ctk.CTkButton(
            music_card, text="▶", width=38, fg_color=ACCENT_INDIGO, hover_color=ACCENT_INDIGO_HOVER, command=self._toggle_music_preview
        )
        self.btn_test_music.grid(row=1, column=2, padx=(0, 18), pady=8)

        self._reg(ctk.CTkLabel(music_card, text=s["music_vol"], text_color=TEXT_MUTED), "music_vol").grid(row=2, column=0, padx=(18, 8), pady=8, sticky="w")
        self.bg_music_vol_var = ctk.DoubleVar(value=0.18)
        self.music_vol_slider = ctk.CTkSlider(
            music_card, from_=0.05, to=0.60, number_of_steps=55, variable=self.bg_music_vol_var, command=self._on_music_vol_changed
        )
        self.music_vol_slider.grid(row=2, column=1, padx=(0, 8), pady=8, sticky="ew")
        self.music_vol_lbl = ctk.CTkLabel(music_card, text="18%", width=38, anchor="e")
        self.music_vol_lbl.grid(row=2, column=2, padx=(0, 18), pady=8)

        self._reg(ctk.CTkLabel(music_card, text=s["music_bed"], text_color=TEXT_MUTED), "music_bed").grid(row=3, column=0, padx=(18, 8), pady=8, sticky="w")
        self.bg_music_entry = ctk.CTkEntry(
            music_card, fg_color=BG_INPUT, border_color=BORDER_SUBTLE, placeholder_text="Optional .mp3/.wav (e.g. Interstellar)"
        )
        self.bg_music_entry.grid(row=3, column=1, padx=(0, 8), pady=8, sticky="ew")
        self._reg(ctk.CTkButton(music_card, text=s["browse"], width=72, command=self._browse_music), "browse").grid(row=3, column=2, padx=(0, 18), pady=8)

        # Clean 2-column grid of switches
        sw_frame = ctk.CTkFrame(music_card, fg_color=BG_INPUT, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
        sw_frame.grid(row=4, column=0, columnspan=3, padx=18, pady=(16, 18), sticky="ew")
        sw_frame.grid_columnconfigure(0, weight=1)
        sw_frame.grid_columnconfigure(1, weight=1)

        self.show_captions_var = ctk.BooleanVar(value=True)
        self.chapter_bar_var = ctk.BooleanVar(value=True)
        self.title_card_var = ctk.BooleanVar(value=True)
        self.summary_card_var = ctk.BooleanVar(value=True)
        self.bg_music_var = ctk.BooleanVar(value=True)
        self.smooth_trans_var = ctk.BooleanVar(value=True)
        self.lively_mode_var = ctk.BooleanVar(value=True)
        self.show_nameplates_var = ctk.BooleanVar(value=False)

        switches = [
            ("captions", self.show_captions_var),
            ("space_music", self.bg_music_var),
            ("chapter_bar", self.chapter_bar_var),
            ("crossfades", self.smooth_trans_var),
            ("title_card", self.title_card_var),
            ("lively_mode", self.lively_mode_var),
            ("recap_card", self.summary_card_var),
            ("nameplates", self.show_nameplates_var),
        ]
        for idx, (k, var) in enumerate(switches):
            self._reg(ctk.CTkSwitch(sw_frame, text=s[k], variable=var), k).grid(
                row=idx // 2, column=idx % 2, padx=16, pady=10, sticky="w"
            )

    # ---------- PAGE 4: RENDER & EXPORT DASHBOARD ----------
    def _build_page_render(self, parent, s: dict) -> None:
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_rowconfigure(3, weight=1)
        page.grid_columnconfigure(0, weight=1)
        self._pages["render"] = page

        hdr = ctk.CTkFrame(page, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._reg(
            ctk.CTkLabel(hdr, text=s["p4_hdr"], font=ctk.CTkFont(size=22, weight="bold"), text_color="#F8FAFC"),
            "p4_hdr",
        ).pack(anchor="w")
        self._reg(
            ctk.CTkLabel(hdr, text=s["p4_sub"], font=ctk.CTkFont(size=13), text_color=TEXT_MUTED),
            "p4_sub",
        ).pack(anchor="w", pady=(2, 0))

        # Summary Banner Card
        sum_card = self._card(page, fg_color=BG_CARD_ALT)
        sum_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self.render_summary_lbl = ctk.CTkLabel(
            sum_card, text="", font=ctk.CTkFont(size=14, weight="bold"), text_color="#E2E8F0", justify="left"
        )
        self.render_summary_lbl.pack(padx=18, pady=14, anchor="w")

        # Controls Card
        ctrl_card = self._card(page)
        ctrl_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        ctrl_card.grid_columnconfigure(1, weight=1)

        self._reg(ctk.CTkLabel(ctrl_card, text=s["export_lbl"], text_color=TEXT_MUTED), "export_lbl").grid(
            row=0, column=0, padx=(18, 10), pady=14, sticky="w"
        )
        self.export_menu = ctk.CTkOptionMenu(ctrl_card, values=s["export_modes"])
        self.export_menu.set(s["export_modes"][2])
        self.export_menu.grid(row=0, column=1, padx=(0, 16), pady=14, sticky="ew")

        self.resume_render_var = ctk.BooleanVar(value=False)
        self._reg(ctk.CTkSwitch(ctrl_card, text=s["resume_render"], variable=self.resume_render_var), "resume_render").grid(
            row=0, column=2, padx=(0, 14), pady=14, sticky="e"
        )
        self.shorts_9x16_var = ctk.BooleanVar(value=False)
        self._reg(ctk.CTkSwitch(ctrl_card, text=s["shorts_9x16"], variable=self.shorts_9x16_var), "shorts_9x16").grid(
            row=0, column=3, padx=(0, 18), pady=14, sticky="e"
        )

        # Primary + Secondary Action Buttons
        btn_grid = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        btn_grid.grid(row=1, column=0, columnspan=4, padx=18, pady=(0, 14), sticky="ew")
        btn_grid.grid_columnconfigure(0, weight=2)
        btn_grid.grid_columnconfigure(1, weight=1)
        btn_grid.grid_columnconfigure(2, weight=1)
        btn_grid.grid_columnconfigure(3, weight=1)

        self.btn_render_all = self._reg(
            ctk.CTkButton(
                btn_grid, text=s["render_all"], height=46, corner_radius=12,
                font=ctk.CTkFont(size=15, weight="bold"),
                fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER,
                command=lambda: self._start_render(selected_only=False),
            ),
            "render_all",
        )
        self.btn_render_all.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.btn_render_one = self._reg(
            ctk.CTkButton(
                btn_grid, text=s["render_one"], height=46, corner_radius=12,
                fg_color=ACCENT_BLUE, hover_color=ACCENT_BLUE_HOVER,
                command=lambda: self._start_render(selected_only=True),
            ),
            "render_one",
        )
        self.btn_render_one.grid(row=0, column=1, padx=(0, 8), sticky="ew")

        self._reg(
            ctk.CTkButton(
                btn_grid, text=s["merge_all"], height=46, corner_radius=12,
                fg_color=ACCENT_AMBER, hover_color=ACCENT_AMBER_HOVER,
                command=self._merge_now,
            ),
            "merge_all",
        ).grid(row=0, column=2, padx=(0, 8), sticky="ew")

        self._reg(
            ctk.CTkButton(
                btn_grid, text=s["open_clips"], height=46, corner_radius=12,
                fg_color=BG_CARD_ALT, hover_color="#26344F", border_width=1, border_color=BORDER_SUBTLE,
                command=self._open_clips_folder,
            ),
            "open_clips",
        ).grid(row=0, column=3, sticky="ew")

        # Progress bar
        prog_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        prog_row.grid(row=2, column=0, columnspan=4, padx=18, pady=(0, 16), sticky="ew")
        prog_row.grid_columnconfigure(0, weight=1)
        self.progress_bar = ctk.CTkProgressBar(prog_row, height=12, progress_color=ACCENT_GREEN)
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=0, column=0, padx=(0, 12), sticky="ew")
        self.progress_pct_lbl = ctk.CTkLabel(prog_row, text="0%", width=42, font=ctk.CTkFont(weight="bold"))
        self.progress_pct_lbl.grid(row=0, column=1)

        # Terminal Live Log Card
        log_card = self._card(page)
        log_card.grid(row=3, column=0, sticky="nsew")
        log_card.grid_rowconfigure(1, weight=1)
        log_card.grid_columnconfigure(0, weight=1)

        self._reg(
            ctk.CTkLabel(log_card, text=s["live_log"], font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_MUTED),
            "live_log",
        ).grid(row=0, column=0, padx=16, pady=(12, 4), sticky="w")
        self.log_box = ctk.CTkTextbox(
            log_card, wrap="word", fg_color="#080C14", border_width=1, border_color=BORDER_SUBTLE,
            font=ctk.CTkFont(family="Consolas", size=12), text_color="#CBD5E1",
        )
        self.log_box.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="nsew")

    # ==================== 3D OBSERVATORY, THEMES, TELEMETRY & LIVE PREVIEW ====================
    def _animate_3d_observatory(self) -> None:
        """Render a lightweight real-time 3D wireframe ringed planet / accretion disk on the sidebar canvas."""
        try:
            c = self.orb_canvas
            c.delete("all")
            w, h = 190, 106
            cx, cy = w * 0.5, h * 0.52
            th = LAB_THEMES.get(self._theme_name, LAB_THEMES["Observatory Blue"])
            a = self._orb_angle
            tilt = 0.42  # 24-degree axial tilt

            # Subtle background starfield
            for sx, sy in [(18, 16), (42, 88), (162, 22), (174, 80), (26, 54), (150, 56), (95, 10)]:
                c.create_oval(sx, sy, sx + 1.5, sy + 1.5, fill="#475569", outline="")

            def proj(x, y, z):
                # Rotate Y then tilt X
                rx = x * math.cos(a) + z * math.sin(a)
                rz = -x * math.sin(a) + z * math.cos(a)
                ry = y * math.cos(tilt) - rz * math.sin(tilt)
                rz2 = y * math.sin(tilt) + rz * math.cos(tilt)
                scale = 220.0 / (220.0 + rz2)
                return cx + rx * scale, cy + ry * scale, rz2

            # Back half of 3D accretion / Saturn ring
            ring_pts_back, ring_pts_front = [], []
            for deg in range(0, 365, 12):
                rad = math.radians(deg)
                px, py, pz = proj(math.cos(rad) * 62, 0.0, math.sin(rad) * 62)
                (ring_pts_back if pz >= 0 else ring_pts_front).append((px, py))
            for i in range(len(ring_pts_back) - 1):
                c.create_line(*ring_pts_back[i], *ring_pts_back[i + 1], fill="#334155", width=1.5)

            # 3D Wireframe Planet Sphere (3 latitude + 6 longitude ellipses)
            R = 30.0
            c.create_oval(cx - R, cy - R, cx + R, cy + R, fill="#0F172A", outline=th["sphere"], width=1.6)
            for lon in range(0, 180, 36):
                lrad = math.radians(lon)
                pts = []
                for lat in range(-90, 95, 22):
                    ph = math.radians(lat)
                    x = R * math.cos(ph) * math.cos(lrad)
                    y = R * math.sin(ph)
                    z = R * math.cos(ph) * math.sin(lrad)
                    px, py, pz = proj(x, y, z)
                    if pz < 18:
                        pts.append((px, py))
                for i in range(len(pts) - 1):
                    c.create_line(*pts[i], *pts[i + 1], fill=th["sphere"], width=1)

            # Front glowing half of 3D accretion ring
            for i in range(len(ring_pts_front) - 1):
                c.create_line(*ring_pts_front[i], *ring_pts_front[i + 1], fill=th["ring"], width=2.0)

            # Orbiting glowing moon
            mx, my, _ = proj(math.cos(a * 1.7) * 72, -10.0, math.sin(a * 1.7) * 72)
            c.create_oval(mx - 3.5, my - 3.5, mx + 3.5, my + 3.5, fill=th["moon"], outline="")

            c.create_text(10, 96, text="ASTROLAB 3D TELEMETRY", anchor="w", fill="#64748B", font=("Consolas", 8))
            self._orb_angle = (self._orb_angle + 0.055) % (2 * math.pi)
        except Exception:
            pass
        self.after(60, self._animate_3d_observatory)

    def _on_theme_changed(self, name: str) -> None:
        if name in LAB_THEMES:
            self._theme_name = name
            th = LAB_THEMES[name]
            self.btn_run_director.configure(fg_color=th["accent"], hover_color=th["hover"])
            self.insp_tabs.configure(
                segmented_button_selected_color=th["accent"],
                segmented_button_selected_hover_color=th["hover"],
            )
            self._switch_page(self._active_page)
            self._log(f"[Lab Theme] Switched to {name}")

    def _poll_telemetry(self) -> None:
        def worker() -> None:
            info = get_system_telemetry()
            self._ui_queue.put(("call", lambda d=info: self._apply_telemetry(d)))
        threading.Thread(target=worker, daemon=True).start()
        self.after(6000, self._poll_telemetry)

    def _apply_telemetry(self, info: dict) -> None:
        vs_txt = "🟢 VoiceStudio: Online" if info.get("voicestudio_online") else "⚪ VoiceStudio: Offline"
        ram_txt = f"🧠 Free RAM: {info.get('free_gb', 0.0):.1f}/{info.get('total_gb', 0.0):.1f} GB"
        est_sec = estimate_video_duration_sec(
            self.clips,
            include_title=bool(self.title_card_var.get()),
            include_summary=bool(self.summary_card_var.get()),
        )
        self.tele_left_lbl.configure(text=f"📡 {vs_txt}   |   {ram_txt}   |   ⏱️ Est. Video: ~{format_mmss(est_sec)}")

    def _on_formula_picked(self, label: str) -> None:
        if label not in ASTRO_FORMULA_MAP:
            return
        wb_txt, sim_id = ASTRO_FORMULA_MAP[label]
        self.wb_entry.delete(0, "end")
        self.wb_entry.insert(0, wb_txt.replace("\n", "\\n"))
        if sim_id in BOARD_SIMS:
            self.board_sim_menu.set(sim_id)
        self.mode_menu.set("whiteboard_ref")
        if self.bg_menu.get() not in ("astro_whiteboard", "physics_chalkboard", "star_map_board"):
            self.bg_menu.set("astro_whiteboard")
        self._apply_clip_edits(silent=True)
        self._log(f"[Formula Bank] Inserted {label} (+ sim={sim_id})")

    def _render_live_preview(self) -> None:
        if self.selected_idx is None or self.selected_idx >= len(self.clips):
            return
        self._apply_clip_edits(silent=True)
        clip_cfg = dict(self.clips[self.selected_idx])
        ep_guest = self._get_episode_guest_id()
        lock_guest = bool(self.lock_guest_var.get())
        show_cap = bool(self.show_captions_var.get())
        show_ch = bool(self.chapter_bar_var.get())
        chapters = []
        for c in self.clips:
            ch = (c.get("chapter") or "").strip()
            if ch and ch not in chapters:
                chapters.append(ch)
        out_png = BASE_DIR / "cache" / "live_preview.png"
        self.btn_live_preview.configure(state="disabled", text="⏳ Rendering...")

        def worker() -> None:
            try:
                render_single_preview_frame(
                    clip_cfg=clip_cfg,
                    out_png=out_png,
                    default_guest=ep_guest,
                    lock_episode_guest=lock_guest,
                    show_captions=show_cap,
                    show_chapter_bar=show_ch,
                    ordered_chapters=chapters,
                )
                self._ui_queue.put(("call", lambda p=out_png: self._show_preview_png(p)))
            except Exception as exc:
                err = str(exc)
                self._ui_queue.put(("call", lambda m=err: self._log(f"[Preview Error] {m}")))
            finally:
                self._ui_queue.put(("call", lambda: self.btn_live_preview.configure(state="normal", text=UI_STRINGS[self.ui_lang]["live_preview"])))

        threading.Thread(target=worker, daemon=True).start()

    def _show_preview_png(self, png_path: Path) -> None:
        if not png_path.exists():
            return
        im = Image.open(png_path)
        self._preview_ctk_img = ctk.CTkImage(light_image=im, dark_image=im, size=(244, 137))
        self.preview_img_lbl.configure(image=self._preview_ctk_img, text="")

    def _refresh_projects_dropdown(self) -> None:
        proj_dir = BASE_DIR / "projects"
        proj_dir.mkdir(parents=True, exist_ok=True)
        names = sorted({p.stem for p in proj_dir.glob("*.json")})
        cur = self.project_entry.get().strip() or "astro_demo"
        if cur not in names:
            names.insert(0, cur)
        self.projects_menu.configure(values=names)
        self.projects_menu.set(cur)

    def _on_project_selected(self, proj_name: str) -> None:
        pf = BASE_DIR / "projects" / f"{proj_name}.json"
        if pf.exists():
            self._load_session(pf)
            self._log(f"[Projects] Loaded episode: {proj_name}")

    # ==================== CORE LOGIC & HANDLERS ====================
    def _update_render_summary(self) -> None:
        proj = self.project_entry.get().strip() or "astro_demo"
        guest = get_guest_info(self._get_episode_guest_id())["name"]
        eng = self._active_voice_engine_id()
        _, _, preset, vol = self._get_music_settings()
        n = len(self.clips)
        self.sidebar_status_lbl.configure(text=f"🎬 {n} clips  •  💾 Auto-Save")
        self.render_summary_lbl.configure(
            text=f"📁 {proj}    |    🎬 {n} Clips    |    🧑‍🔬 Astro + {guest}    |    🎙️ {eng}    |    🎵 {preset} ({int(vol*100)}%)"
        )

    def _poll_ui_queue(self) -> None:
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
        self._update_render_summary()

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
                    self._update_render_summary()
                    self._log(f"[VoiceStudio] تم الاتصال بنجاح! تم تحميل {len(vlist)} صوت.")

                self._ui_queue.put(("call", _apply))
            except Exception as exc:
                err = str(exc)
                self._ui_queue.put(("call", lambda m=err: self._log(f"[VoiceStudio] تعذر الاتصال: {m}")))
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
        self._log(f"[{eng.upper()} Preview] Synthesizing {speaker} ({voice_id})...")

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
                err = str(exc)
                self._log(f"[{eng.upper()} Preview Error] {err}")
                self._ui_queue.put(("call", lambda m=err: messagebox.showwarning("Voice Preview", m)))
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
            proj_dir = BASE_DIR / "projects"
            proj_dir.mkdir(parents=True, exist_ok=True)
            safe_proj = "".join(ch if (ch.isalnum() or ch in ("_", "-")) else "_" for ch in state["project_name"])
            (proj_dir / f"{safe_proj}.json").write_text(
                json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            self._refresh_projects_dropdown()
            if self.clips:
                (BASE_DIR / "storyboard.json").write_text(
                    json.dumps(self.clips, indent=2, ensure_ascii=False), encoding="utf-8"
                )
            if not silent:
                self._log("تم حفظ الجلسة والمشروع بالكامل (session_state.json)")
        except Exception:
            pass

    def _load_session(self, custom_file: Path | None = None) -> None:
        sf = custom_file if custom_file is not None else (BASE_DIR / "session_state.json")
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
            self._log(f"تم استرجاع آخر جلسة تلقائياً ({st.get('project_name', 'astro_demo')} — {len(self.clips)} مشهد)")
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
        self._update_render_summary()
        self._log(f"[Cast] Episode Guest set to {info['label']}")

    def _refresh_clip_list(self) -> None:
        for b in self._clip_buttons:
            b.destroy()
        self._clip_buttons.clear()

        ep_guest = self._get_episode_guest_id()
        lock_guest = bool(self.lock_guest_var.get())
        for idx, c in enumerate(self.clips):
            preview = (c.get("text") or "")[:36]
            mode_lbl = c.get("mode") or "two_shot"
            if (c.get("speaker") or "doc") == "doc":
                spk_lbl = "Astro"
            else:
                gid = ep_guest if lock_guest else normalize_guest_id(c.get("guest"), fallback=ep_guest)
                spk_lbl = get_guest_info(gid)["name"].title()
            label = f"#{idx+1:02d}  [{mode_lbl}]  {spk_lbl}: {preview}..."
            is_sel = idx == self.selected_idx
            btn = ctk.CTkButton(
                self.clip_scroll,
                text=label,
                anchor="w",
                height=38,
                corner_radius=8,
                fg_color=ACCENT_BLUE if is_sel else BG_CARD,
                hover_color=ACCENT_BLUE_HOVER if is_sel else BG_CARD_ALT,
                border_width=1,
                border_color=ACCENT_BLUE if is_sel else BORDER_SUBTLE,
                command=lambda i=idx: self._select_clip(i),
            )
            btn.grid(row=idx, column=0, padx=4, pady=3, sticky="ew")
            self._clip_buttons.append(btn)
        self._update_render_summary()

    def _select_clip(self, idx: int) -> None:
        if self.selected_idx is not None and self.selected_idx != idx and 0 <= self.selected_idx < len(self.clips):
            self._apply_clip_edits(silent=True)
        self.selected_idx = idx
        c = self.clips[idx]
        mode_val = c.get("mode") or "two_shot"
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
        self.doc_em_menu.set(c.get("doc_emotion") if c.get("doc_emotion") in EMOTIONS else "neutral")
        self.fr_em_menu.set(c.get("friend_emotion") if c.get("friend_emotion") in EMOTIONS else "neutral")
        self.sfx_menu.set(c.get("sfx") if c.get("sfx") in SFX_OPTIONS else "")
        self.prop_icon_menu.set(c.get("prop_icon") if c.get("prop_icon") in PROP_ICONS else "")
        self.board_sim_menu.set(c.get("board_sim") if c.get("board_sim") in BOARD_SIMS else "")
        self.cam_menu.set(c.get("camera") if c.get("camera") in CAMERAS else "auto_speaker_focus")
        self.move_menu.set(c.get("move_action") if c.get("move_action") in MOVE_ACTIONS else "none")
        self.sketch_style_menu.set(c.get("sketch_style") if c.get("sketch_style") in SKETCH_STYLES else "diagram")
        self.show_hand_var.set(bool(True if c.get("show_hand") is None else c.get("show_hand")))
        self.reveal_color_var.set(bool(True if c.get("reveal_color") is None else c.get("reveal_color")))
        self.clip_nameplate_var.set(bool(False if c.get("show_nameplate") is None else c.get("show_nameplate")))
        self.overlay_menu.set(c.get("overlay_format") if c.get("overlay_format") in OVERLAY_FORMATS else "green_screen")
        for entry, val in [
            (self.wb_entry, str(c.get("whiteboard_text") or "").replace("\n", "\\n")),
            (self.chapter_entry, str(c.get("chapter") or "")),
            (self.citation_entry, str(c.get("citation") or "")),
            (self.chart_entry, str(c.get("chart_data") or "")),
            (self.img_entry, c.get("whiteboard_image") or ""),
            (self.delay_entry, str(c.get("board_reveal_delay") or 0.0)),
            (self.custom_audio_entry, c.get("custom_audio") or ""),
        ]:
            entry.delete(0, "end")
            entry.insert(0, val)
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
                "show_nameplate": False,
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
        self._save_session(silent=True)

    def _save_json(self) -> None:
        self._save_session(silent=False)
        self._log(f"تم حفظ {len(self.clips)} مشهد + السكريبت والإعدادات.")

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
                self._log(f"Clip #{clip_idx + 1}: Could not generate AI sketch.")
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
                    self._log(f"[Music Preview] Playing {target.name}")
                else:
                    os.startfile(str(target))
                    self._ui_queue.put(("call", lambda: self.btn_test_music.configure(state="normal", text="▶")))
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
            self._log(f"Merged full video: {full_path}")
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
        self.btn_run_director.configure(state="disabled", text="⏳ جاري الإخراج...")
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
            self._switch_page("board")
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
        self._switch_page("render")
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
        export_shorts_9x16 = bool(self.shorts_9x16_var.get()) and not selected_only
        instructions = (self.inst_entry.get() or "").strip()

        self.btn_render_one.configure(state="disabled")
        self.btn_render_all.configure(state="disabled")
        self.progress_bar.set(0.0)
        self.progress_pct_lbl.configure(text="0%")
        self._log(
            f"Starting render ({len(indices)} clip(s), guest={default_guest}, voice={voice_engine}, "
            f"resume={'ON' if resume_existing else 'OFF'}, export={export_mode})..."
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
                    export_shorts_9x16=export_shorts_9x16,
                    progress_cb=lambda pct, msg: self._ui_queue.put(
                        ("call", lambda p=pct, m=msg: self._update_progress(p, m))
                    ),
                )
                self._ui_queue.put(("call", self._sync_selected_media_field))
                self._ui_queue.put(("call", self._open_clips_folder))
            except Exception as exc:
                err_msg = str(exc)
                self._ui_queue.put(
                    (
                        "call",
                        lambda m=err_msg: self._log(
                            f"Render Error: {m}\n💡 نصيحة: فعّل خيار 'استكمال الرندر' واضغط 'رندر كل المشاهد' ليكمل من آخر مشهد بدون إعادة البداية."
                        ),
                    )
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
        clamped = max(0.0, min(1.0, pct))
        self.progress_bar.set(clamped)
        self.progress_pct_lbl.configure(text=f"{int(round(clamped * 100))}%")
        self._log(msg)

    def _enable_buttons(self) -> None:
        self.btn_render_one.configure(state="normal")
        self.btn_render_all.configure(state="normal")


if __name__ == "__main__":
    app = AstroLabStudioApp()
    app.mainloop()
