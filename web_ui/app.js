(() => {
  "use strict";

  const EMOTIONS = [
    "neutral", "excited", "amazed", "playful", "laughing",
    "shocked", "confused", "skeptical", "sarcastic", "facepalm", "angry"
  ];
  const ARMS = [
    "explain_open", "both_hands_open", "point_up", "point_friend",
    "hip", "rest", "shrug", "fist", "wave", "hands_on_head", "facepalm", "scratch_head"
  ];
  const SFX_LIST = [
    "", "whoosh", "pop", "ding", "cosmic_boom", "sparkle",
    "sci_fi_blip", "chalk", "boing", "wow_shimmer", "gasp_whoosh", "comic_pop"
  ];
  const WONDER_WORDS = [
    "impossible", "insane", "mind-blowing", "mind blowing", "wait",
    "what if", "never", "always", "secret", "hidden", "strange",
    "paradox", "infinity", "infinite", "zero", "nothing", "everything",
    "faster than light", "time travel", "black hole", "event horizon",
    "singularity", "dark matter", "dark energy", "multiverse"
  ];
  const HOOK_EMO = { excited: 3, shocked: 3, surprised: 2.5, playful: 1, curious: 1.5, amazed: 3 };

  const I18N = {
    ar: {
      save: "حفظ", import_json: "استيراد JSON", open_output: "مجلد الإخراج",
      ws_studio: "استوديو المونتاج", ws_director: "مختبر الإخراج",
      ws_shorts: "الشورتس والنشر", ws_queue: "الطابور والتحليلات",
      keys_lbl: "مفاتيح", merge_btn: "دمج", render_all: "رندر ذكي",
      scenes_lbl: "المشاهد", filter_clips: "تصفية المشاهد...",
      auto_preview: "معاينة تلقائية", guide_9x16: "إطار 9:16",
      bg_theme_lbl: "ثيم الخلفيات", bg_theme_cosmic: "كوني غامق", bg_theme_paper: "ورق دافئ",
      preview_frame: "معاينة الإطار", play_audio: "استماع للصوت",
      render_clip: "رندر المشهد", empty_stage: 'اضغط "معاينة الإطار" لعرض المشهد المحدد بدقة 1080p',
      rendering_preview: "جاري رندر المعاينة...", timeline_lbl: "الشريط الزمني",
      dup_clip: "تكرار", del_clip: "حذف",
      tab_script: "الحوار والشخصية", tab_board: "السبورة والمحاكاة", tab_audio: "الصوت والـ QC",
      speaker_lbl: "المتحدث", mode_lbl: "وضع المشهد", bg_lbl: "الخلفية", chapter_lbl: "الفصل (Chapter)",
      dialogue_lbl: "النص المنطوق", doc_emo_lbl: "تعبير Astro", fr_emo_lbl: "تعبير الضيف",
      doc_arm_lbl: "إيماءة Astro", fr_arm_lbl: "إيماءة الضيف", camera_lbl: "الكاميرا",
      move_lbl: "الحركة", sfx_lbl: "مؤثر صوتي (SFX)", prop_lbl: "أيقونة عائمة",
      citation_lbl: "مرجع علمي (Citation)", quiz_lbl: "بطاقة اختبار سريعة (Quiz Card)",
      formula_bank: "بنك المعادلات الفيزيائية (إدراج بضغطة)", insert_btn: "إدراج",
      wb_text_lbl: "نص السبورة (يدعم [[تظليل]] و $$LaTeX$$)",
      board_sim_lbl: "محاكاة علمية حية (Board Sim)",
      ai_sim_lbl: "توليد محاكاة مخصصة بالذكاء الاصطناعي", gen_btn: "توليد",
      chart_data_lbl: "بيانات رسم بياني مقارن", wb_media_lbl: "صورة أو فيديو للسبورة / Sketch",
      gen_sketch_btn: "رسم بالذكاء الاصطناعي", clear_btn: "مسح",
      nasa_search_lbl: "بحث صور NASA المجانية", search_btn: "بحث",
      reveal_delay_lbl: "تأخير الظهور (ث)", sketch_hand_lbl: "يد الرسم (Sketch)", show_hand: "إظهار اليد",
      custom_audio_lbl: "ملف صوتي مخصص لهذا المشهد (اختياري)", run_qc: "فحص جودة الصوت QC",
      dir_title: "مختبر السيناريو والإخراج الذكي", proj_name_lbl: "اسم المشروع (Slug)",
      ep_title_lbl: "عنوان الحلقة", topic_lbl: "فكرة أو موضوع الحلقة",
      dur_min_lbl: "المدة المستهدفة (دقائق)", acad_lbl: "المستوى العلمي",
      gen_script_btn: "توليد سكربت حواري بالـ AI", build_sb_btn: "تحويل إلى Storyboard (AI)",
      build_sb_fast: "تقسيم محلي سريع", oneclick_pipe: "إنتاج حلقة كاملة بضغطة",
      raw_script_lbl: "السكربت الخام", dir_inst_lbl: "توجيهات المخرج (اختياري)",
      ret_feedback_title: "ذاكرة الاحتفاظ المحقونة تلقائياً في المخرج",
      cast_voice_title: "الطاقم، الأصوات، والموسيقى", guest_lbl: "ضيف الحلقة",
      gemini_model_lbl: "نموذج Gemini", voice_eng_lbl: "محرك الصوت", export_mode_lbl: "وضع التصدير",
      host_voice_lbl: "صوت المقدم (Astro)", guest_voice_lbl: "صوت الضيف",
      music_style_lbl: "الموسيقى الخلفية", music_vol_lbl: "مستوى الموسيقى",
      end_hook_lbl: "جملة تشويق شاشة النهاية (End Screen Hook)",
      prod_flags_title: "خيارات الإنتاج والمؤثرات",
      opt_smart_cache: "كاش رندر ذكي", opt_lock_guest: "ضيف واحد للحلقة",
      opt_captions: "الترجمة الحركية", opt_chapbar: "شريط الفصول",
      opt_title: "بطاقة افتتاحية", opt_summary: "بطاقة ملخص", opt_end: "شاشة النهاية",
      opt_music: "موسيقى خلفية", opt_xfade: "انتقالات ناعمة", opt_lively: "حركة حيوية",
      opt_nameplates: "بطاقات الأسماء", opt_rim: "إضاءة حواف كونية",
      opt_mics: "ميكروفونات بودكاست", opt_react: "تفاعل المستمع",
      shorts_title: "مصنع الشورتس الذكي (9:16)", pick_hook_btn: "اختيار أقوى Hook تلقائياً",
      lay_auto: "يختار Split-Screen للسبورة أو متتبع المتحدث تلقائياً",
      lay_split: "السبورة في النصف العلوي + المتحدث في السفلي",
      lay_speaker: "قص عمودي مركز على المتحدث النشط",
      lay_blur: "الكادر الكامل 16:9 فوق خلفية كونية مموهة",
      hook_clip_lbl: "مشهد البداية", start_sec_lbl: "بداية القص (ث - فارغ=تلقائي)",
      dur_sec_lbl: "المدة (ث)", hook_banner_lbl: "عنوان الـ Hook العلوي (اختياري)",
      cut_short_btn: "قص وتصدير Short (9:16)",
      thumb_lab_title: "معمل الصور المصغرة (A/B/C CTR)", gen_ab_btn: "توليد 3 نسخ A/B/C",
      thumb_hook_lbl: "العنوان الضخم", thumb_sub_lbl: "العنوان الفرعي",
      seo_pack_title: "حزمة YouTube SEO", gen_seo_btn: "توليد SEO Pack",
      queue_title: "طابور الرندر الليلي (Safe Queue)", run_queue_btn: "تشغيل الطابور",
      clear_done_btn: "تنظيف المكتمل", q_topic_lbl: "موضوع الحلقة", q_slug_lbl: "اسم المشروع",
      q_shorts_lbl: "توليد Short تلقائي", add_queue_btn: "+ إضافة للطابور",
      analytics_title: "تحليل احتفاظ الجمهور (YouTube CSV)",
      csv_path_lbl: "ملف CSV داخل مجلد المشروع", analyze_btn: "تحليل وحفظ للمخرج",
      kpi_hook: "احتفاظ أول 30ث", kpi_avg: "متوسط الاحتفاظ", kpi_dur: "المدة",
      chart_placeholder: "ارفع ملف CSV من YouTube Studio لعرض منحنى الاحتفاظ ونقاط الهبوط",
    },
    en: {
      save: "Save", import_json: "Import JSON", open_output: "Output Folder",
      ws_studio: "Studio Editor", ws_director: "Director Lab",
      ws_shorts: "Shorts & Pack", ws_queue: "Queue & Analytics",
      keys_lbl: "Keys", merge_btn: "Merge", render_all: "Smart Render",
      scenes_lbl: "Scenes", filter_clips: "Filter scenes...",
      auto_preview: "Auto Preview", guide_9x16: "9:16 Guide",
      bg_theme_lbl: "Background Theme", bg_theme_cosmic: "Dark Cosmic", bg_theme_paper: "Warm Paper",
      preview_frame: "Preview Frame", play_audio: "Play Audio",
      render_clip: "Render Clip", empty_stage: 'Click "Preview Frame" to inspect the selected scene at 1080p',
      rendering_preview: "Rendering preview...", timeline_lbl: "Visual Timeline",
      dup_clip: "Duplicate", del_clip: "Delete",
      tab_script: "Script & Cast", tab_board: "Board & Sim", tab_audio: "Audio & QC",
      speaker_lbl: "Speaker", mode_lbl: "Scene Mode", bg_lbl: "Background", chapter_lbl: "Chapter",
      dialogue_lbl: "Spoken Dialogue", doc_emo_lbl: "Astro Emotion", fr_emo_lbl: "Guest Emotion",
      doc_arm_lbl: "Astro Gesture", fr_arm_lbl: "Guest Gesture", camera_lbl: "Camera",
      move_lbl: "Move Action", sfx_lbl: "SFX", prop_lbl: "Floating Prop",
      citation_lbl: "Citation", quiz_lbl: "Quick Quiz Card",
      formula_bank: "Astrophysics Formula Bank (1-Click)", insert_btn: "Insert",
      wb_text_lbl: "Whiteboard Text ([[highlight]] & $$LaTeX$$)",
      board_sim_lbl: "Live Board Simulation",
      ai_sim_lbl: "Generate Custom AI Simulation", gen_btn: "Generate",
      chart_data_lbl: "Comparison Chart Data", wb_media_lbl: "Board Media / Sketch Image",
      gen_sketch_btn: "Generate AI Sketch", clear_btn: "Clear",
      nasa_search_lbl: "Free NASA Image Library", search_btn: "Search",
      reveal_delay_lbl: "Reveal Delay (s)", sketch_hand_lbl: "Sketch Hand", show_hand: "Show Hand",
      custom_audio_lbl: "Custom Audio Override (Optional)", run_qc: "Run Voice QC",
      dir_title: "Script & AI Director Lab", proj_name_lbl: "Project Slug",
      ep_title_lbl: "Episode Title", topic_lbl: "Episode Topic / Idea",
      dur_min_lbl: "Target Duration (min)", acad_lbl: "Academic Depth",
      gen_script_btn: "Write AI Script", build_sb_btn: "Build Storyboard (AI)",
      build_sb_fast: "Fast Local Split", oneclick_pipe: "1-Click Full Episode",
      raw_script_lbl: "Raw Script", dir_inst_lbl: "Director Instructions (Optional)",
      ret_feedback_title: "Retention Memory Injected Into Director",
      cast_voice_title: "Cast, Voices & Music", guest_lbl: "Episode Guest",
      gemini_model_lbl: "Gemini Model", voice_eng_lbl: "Voice Engine", export_mode_lbl: "Export Mode",
      host_voice_lbl: "Host Voice (Astro)", guest_voice_lbl: "Guest Voice",
      music_style_lbl: "Background Music", music_vol_lbl: "Music Volume",
      end_hook_lbl: "End Screen Next-Video Hook",
      prod_flags_title: "Production Flags & Effects",
      opt_smart_cache: "Smart Render Cache", opt_lock_guest: "Lock Single Guest",
      opt_captions: "Animated Captions", opt_chapbar: "Chapter Bar",
      opt_title: "Title Card", opt_summary: "Summary Recap", opt_end: "End Screen",
      opt_music: "BG Music", opt_xfade: "Smooth Crossfade", opt_lively: "Lively Motion",
      opt_nameplates: "Nameplates", opt_rim: "Cosmic Rim Light",
      opt_mics: "Podcast Mics", opt_react: "Listener Reactions",
      shorts_title: "Smart Shorts Factory (9:16)", pick_hook_btn: "Auto-Pick Strongest Hook",
      lay_auto: "Split-Screen for boards, active speaker for dialogue",
      lay_split: "Whiteboard top half + active speaker bottom half",
      lay_speaker: "Vertical 9:16 crop centered on active speaker",
      lay_blur: "Full 16:9 frame over blurred dark cosmic backdrop",
      hook_clip_lbl: "Start Clip", start_sec_lbl: "Start Time (s, blank=auto)",
      dur_sec_lbl: "Duration (s)", hook_banner_lbl: "Top Hook Banner (Optional)",
      cut_short_btn: "Cut & Export 9:16 Short",
      thumb_lab_title: "CTR Thumbnail Lab (A/B/C)", gen_ab_btn: "Generate 3 A/B/C Variants",
      thumb_hook_lbl: "Big Hook Headline", thumb_sub_lbl: "Subtitle",
      seo_pack_title: "YouTube SEO Pack", gen_seo_btn: "Generate SEO Pack",
      queue_title: "Overnight Render Queue", run_queue_btn: "Run Queue",
      clear_done_btn: "Clear Done", q_topic_lbl: "Episode Topic", q_slug_lbl: "Project Slug",
      q_shorts_lbl: "Auto-generate Short", add_queue_btn: "+ Add to Queue",
      analytics_title: "Audience Retention Analytics (CSV)",
      csv_path_lbl: "CSV path inside project folder", analyze_btn: "Analyze & Save to Director",
      kpi_hook: "30s Hook Retention", kpi_avg: "Average Retention", kpi_dur: "Duration",
      chart_placeholder: "Pick a YouTube Studio CSV to render the retention curve and drop-offs",
    },
  };

  const app = {
    lang: localStorage.getItem("astrolab_lang") || "ar",
    state: null,
    selectedIdx: 0,
    boot: null,
    simSpecs: {},
    cacheMap: {},
    shortLayout: "auto",
    previewAbort: null,
    previewReqId: 0,
    saveTimer: null,
    autoPreviewTimer: null,
    dragFromIdx: null,
    wasBusy: false,
    cmdActiveIdx: 0,
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function toast(msg, kind = "info") {
    const host = $("toast-host");
    const div = document.createElement("div");
    div.className = `toast ${kind}`;
    div.textContent = msg;
    host.appendChild(div);
    setTimeout(() => div.remove(), 3800);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  function playUrl(url) {
    const a = $("studio-audio");
    a.pause();
    a.src = url;
    a.play().catch((err) => toast(err.message, "err"));
  }

  function switchWorkspace(wsName) {
    document.querySelectorAll(".ws-tab").forEach((b) => {
      const on = b.dataset.ws === wsName;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".workspace").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `ws-${wsName}`);
    });
    if (wsName === "queue") refreshQueue();
    if (wsName === "director") refreshRetentionMemory();
  }

  function applyLanguage(lang) {
    app.lang = lang === "en" ? "en" : "ar";
    localStorage.setItem("astrolab_lang", app.lang);
    document.documentElement.lang = app.lang;
    document.documentElement.dir = app.lang === "ar" ? "rtl" : "ltr";
    $("btn-lang").textContent = app.lang === "ar" ? "EN" : "AR";
    const dict = I18N[app.lang];
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (dict[k]) el.textContent = dict[k];
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      const k = el.getAttribute("data-i18n-ph");
      if (dict[k]) el.placeholder = dict[k];
    });
  }

  function estimateClipDur(c) {
    if (!c) return 2.2;
    if (c.mode === "chapter_card") return 1.8;
    const words = String(c.text || "").replace(/\s*[\(\[][^\)\]]*[\)\]]\s*/g, " ").trim().split(/\s+/).filter(Boolean).length;
    return Math.max(2.2, words / 2.45 + 0.5);
  }

  function fmtMMSS(sec) {
    const s = Math.max(0, Math.round(sec));
    return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  }

  function scoreHookClip(c) {
    const text = String(c?.text || "");
    const low = text.toLowerCase();
    let score = 0;
    if (text.includes("?")) score += 4;
    if (/\d/.test(text)) score += 2;
    for (const w of WONDER_WORDS) if (low.includes(w)) score += 1.5;
    score += HOOK_EMO[String(c?.doc_emotion || "").toLowerCase()] || 0;
    score += HOOK_EMO[String(c?.friend_emotion || "").toLowerCase()] || 0;
    if (["chapter_card", "summary_card", "end_screen"].includes(c?.mode)) score -= 10;
    const n = text.trim().length;
    if (n === 0) score -= 10;
    else if (n >= 40 && n <= 140) score += 2;
    else if (n < 25) score -= 1;
    else if (n > 260) score -= 2;
    return score;
  }

  function getBestHookIdx(clips) {
    if (!clips || !clips.length) return 0;
    let bestI = 0, bestS = -Infinity;
    clips.forEach((c, i) => {
      const s = scoreHookClip(c);
      if (s > bestS) { bestS = s; bestI = i; }
    });
    return bestI;
  }

  function fillSelect(sel, items, getVal = (x) => x, getLbl = (x) => x) {
    sel.innerHTML = items.map((it) => `<option value="${esc(getVal(it))}">${esc(getLbl(it))}</option>`).join("");
  }

  function currentClip() {
    const clips = app.state?.clips || [];
    if (!clips.length) return null;
    app.selectedIdx = Math.max(0, Math.min(clips.length - 1, app.selectedIdx));
    return clips[app.selectedIdx];
  }

  function scheduleSave() {
    clearTimeout(app.saveTimer);
    app.saveTimer = setTimeout(() => saveState(true), 900);
  }

  function scheduleAutoPreview() {
    if (!$("chk-auto-preview").checked) return;
    clearTimeout(app.autoPreviewTimer);
    app.autoPreviewTimer = setTimeout(() => renderPreviewFrame(), 550);
  }

  async function saveState(silent = false) {
    if (!app.state) return;
    syncSettingsFromDOM();
    try {
      const res = await api("/api/save", { method: "POST", body: JSON.stringify(app.state) });
      if (res.projects) {
        fillSelect($("project-select"), res.projects);
        $("project-select").value = app.state.project_name;
      }
      if (!silent) toast(app.lang === "ar" ? "تم حفظ المشروع" : "Project saved", "ok");
    } catch (e) {
      if (!silent) toast(e.message, "err");
    }
  }

  async function syncVoiceDropdowns(engine) {
    const prevHost = $("s-host-voice").value || app.state?.host_voice || "";
    const prevGuest = $("s-guest-voice").value || app.state?.guest_voice || "";
    if (engine === "voicestudio") {
      try {
        const res = await api("/api/voicestudio/voices");
        if (res.voices && res.voices.length) {
          fillSelect($("s-host-voice"), res.voices);
          fillSelect($("s-guest-voice"), res.voices);
          if (res.voices.includes(prevHost)) $("s-host-voice").value = prevHost;
          if (res.voices.includes(prevGuest)) $("s-guest-voice").value = prevGuest;
          return;
        }
      } catch (_) {}
    }
    const kokoro = app.boot?.kokoro_voices || [];
    fillSelect($("s-host-voice"), kokoro);
    fillSelect($("s-guest-voice"), kokoro);
    if (kokoro.includes(prevHost)) $("s-host-voice").value = prevHost;
    if (kokoro.includes(prevGuest)) $("s-guest-voice").value = prevGuest;
  }

  function syncSettingsToDOM() {
    const s = app.state;
    if (!s) return;
    if (s.smart_cache === undefined) s.smart_cache = true;
    $("project-select").value = s.project_name || "astro_demo";
    $("s-project-name").value = s.project_name || "astro_demo";
    $("s-episode-title").value = s.episode_title || "";
    $("s-script-text").value = s.script_text || "";
    $("s-instructions").value = s.instructions || "";
    $("s-academic-level").value = s.academic_level || "university";
    $("s-episode-guest").value = s.episode_guest || "dr_nova";
    $("s-gemini-model").value = s.gemini_model || "Auto (Latest Flash)";
    $("s-voice-engine").value = s.voice_engine || "kokoro";
    $("s-export-mode").value = s.export_mode || "both";
    $("s-bg-theme").value = s.bg_theme === "paper" ? "paper" : "cosmic";
    $("s-host-voice").value = s.host_voice || (app.boot?.kokoro_voices?.[0] || "");
    $("s-guest-voice").value = s.guest_voice || (app.boot?.kokoro_voices?.[2] || "");
    $("s-music-style").value = s.music_style || "interstellar_organ";
    $("s-music-volume").value = s.music_volume ?? 0.18;
    $("music-vol-val").textContent = Number(s.music_volume ?? 0.18).toFixed(2);
    $("s-end-hook").value = s.end_screen_hook || "";

    $("s-smart-cache").checked = s.smart_cache !== false;
    $("s-lock-guest").checked = s.lock_guest !== false;
    $("s-show-captions").checked = s.show_captions !== false;
    $("s-show-chapter-bar").checked = s.show_chapter_bar !== false;
    $("s-title-card").checked = !!s.include_title_card;
    $("s-summary-card").checked = !!s.include_summary_card;
    $("s-end-screen").checked = !!s.include_end_screen;
    $("s-bg-music").checked = s.bg_music_enabled !== false;
    $("s-smooth-trans").checked = s.smooth_transitions !== false;
    $("s-lively-mode").checked = s.lively_mode !== false;
    $("s-nameplates").checked = !!s.show_nameplates;

    const fx = s.char_fx || (s.char_fx = {});
    $("fx-rim").checked = fx.rim_lighting !== false;
    $("fx-mics").checked = fx.podcast_mics !== false;
    $("fx-react").checked = fx.listener_react !== false;

    const words = String(s.script_text || "").trim().split(/\s+/).filter(Boolean).length;
    $("dir-word-badge").textContent = `${words} words`;
    $("th-hook").value = (s.episode_title || "TIME STOPS?").split(/\s+/).slice(0, 3).join(" ").toUpperCase();
    $("th-sub").value = s.episode_title || "The Physics Nobody Explains";
  }

  function syncSettingsFromDOM() {
    const s = app.state;
    if (!s) return;
    s.project_name = $("s-project-name").value.trim() || "astro_demo";
    s.episode_title = $("s-episode-title").value;
    s.script_text = $("s-script-text").value;
    s.instructions = $("s-instructions").value;
    s.academic_level = $("s-academic-level").value;
    s.episode_guest = $("s-episode-guest").value;
    s.gemini_model = $("s-gemini-model").value;
    s.voice_engine = $("s-voice-engine").value;
    s.export_mode = $("s-export-mode").value;
    s.bg_theme = $("s-bg-theme").value === "paper" ? "paper" : "cosmic";
    s.host_voice = $("s-host-voice").value;
    s.guest_voice = $("s-guest-voice").value;
    s.music_style = $("s-music-style").value;
    s.music_volume = parseFloat($("s-music-volume").value) || 0.18;
    s.end_screen_hook = $("s-end-hook").value;
    s.smart_cache = $("s-smart-cache").checked;
    s.lock_guest = $("s-lock-guest").checked;
    s.show_captions = $("s-show-captions").checked;
    s.show_chapter_bar = $("s-show-chapter-bar").checked;
    s.include_title_card = $("s-title-card").checked;
    s.include_summary_card = $("s-summary-card").checked;
    s.include_end_screen = $("s-end-screen").checked;
    s.bg_music_enabled = $("s-bg-music").checked;
    s.smooth_transitions = $("s-smooth-trans").checked;
    s.lively_mode = $("s-lively-mode").checked;
    s.show_nameplates = $("s-nameplates").checked;
    s.char_fx = {
      ...(s.char_fx || {}),
      rim_lighting: $("fx-rim").checked,
      podcast_mics: $("fx-mics").checked,
      listener_react: $("fx-react").checked,
    };
  }

  function renderClipListAndTimeline() {
    const clips = app.state?.clips || [];
    const filter = ($("clip-filter").value || "").trim().toLowerCase();
    const bestHook = getBestHookIdx(clips);

    let totalSec = app.state?.include_title_card ? 2.6 : 0;
    clips.forEach((c) => { totalSec += estimateClipDur(c); });
    if (app.state?.include_summary_card && clips.length) totalSec += 3.8;

    $("clip-count-lbl").textContent = `(${clips.length})`;
    $("total-dur-lbl").textContent = fmtMMSS(totalSec);
    $("tl-hook-info").textContent = clips.length ? `★ Hook #${bestHook + 1}` : "—";

    const listEl = $("clip-list");
    const tlEl = $("timeline-track");
    listEl.innerHTML = "";
    tlEl.innerHTML = "";

    const shSel = $("sh-clip-idx");
    const prevShVal = shSel.value;
    shSel.innerHTML = clips.map((c, i) =>
      `<option value="${i}">#${i + 1} ${i === bestHook ? "★ " : ""}${esc(String(c.text || c.chapter || c.mode).slice(0, 44))}</option>`
    ).join("");
    if (prevShVal !== "" && Number(prevShVal) < clips.length) shSel.value = prevShVal;
    else shSel.value = String(bestHook);

    clips.forEach((c, idx) => {
      const dur = estimateClipDur(c);
      const cacheSt = app.cacheMap[idx] || "new";
      const spk = c.speaker === "friend" ? "friend" : "doc";
      const isHook = idx === bestHook;
      const snippet = String(c.text || c.chapter || "(empty)");

      const blk = document.createElement("div");
      const modeCls = c.mode === "whiteboard_sketch" ? "mode-sketch" : `spk-${spk}`;
      blk.className = `tl-block ${modeCls} ${idx === app.selectedIdx ? "selected" : ""}`;
      blk.style.width = `${Math.max(84, Math.min(220, Math.round(dur * 22)))}px`;
      blk.innerHTML = `
        <div class="tl-top">
          <span>#${String(idx + 1).padStart(2, "0")}${isHook ? " ★" : ""}</span>
          <span>${dur.toFixed(1)}s</span>
        </div>
        <div class="tl-snippet">${esc(snippet)}</div>
        <div class="tl-foot">
          <span>${esc(c.mode || "two_shot")}</span>
          <span>${c.sfx ? "♪ " + esc(c.sfx) : ""}</span>
        </div>
      `;
      blk.addEventListener("click", () => selectClip(idx));
      tlEl.appendChild(blk);

      if (filter && !`${snippet} ${c.chapter || ""} ${c.mode || ""} ${c.board_sim || ""}`.toLowerCase().includes(filter)) {
        return;
      }

      const card = document.createElement("div");
      card.className = `clip-card ${idx === app.selectedIdx ? "selected" : ""}`;
      card.draggable = true;
      card.dataset.idx = String(idx);
      const cacheLabel = cacheSt === "cached" ? "CACHED" : cacheSt === "modified" ? "MOD" : "NEW";
      card.innerHTML = `
        <div class="clip-top">
          <div class="row" style="gap:5px">
            <span class="clip-num">#${String(idx + 1).padStart(2, "0")}</span>
            <span class="badge ${spk === "doc" ? "badge-doc" : "badge-friend"}">${spk === "doc" ? "Astro" : "Guest"}</span>
            ${isHook ? '<span class="badge badge-hook">★ Hook</span>' : ""}
          </div>
          <span class="badge badge-${cacheSt}">${cacheLabel}</span>
        </div>
        <div class="clip-text">${esc(snippet)}</div>
        <div class="clip-meta">
          <span class="badge badge-mode">${esc(c.mode || "two_shot")}</span>
          ${c.board_sim ? `<span class="badge badge-doc">${esc(c.board_sim)}</span>` : ""}
          <span class="mono" style="margin-inline-start:auto">${dur.toFixed(1)}s</span>
        </div>
      `;
      card.addEventListener("click", () => selectClip(idx));
      card.addEventListener("dragstart", () => { app.dragFromIdx = idx; card.classList.add("dragging"); });
      card.addEventListener("dragend", () => { card.classList.remove("dragging"); document.querySelectorAll(".drag-over").forEach((el) => el.classList.remove("drag-over")); });
      card.addEventListener("dragover", (e) => { e.preventDefault(); card.classList.add("drag-over"); });
      card.addEventListener("dragleave", () => card.classList.remove("drag-over"));
      card.addEventListener("drop", (e) => {
        e.preventDefault();
        card.classList.remove("drag-over");
        if (app.dragFromIdx === null || app.dragFromIdx === idx) return;
        const [moved] = app.state.clips.splice(app.dragFromIdx, 1);
        app.state.clips.splice(idx, 0, moved);
        app.selectedIdx = idx;
        app.dragFromIdx = null;
        renderClipListAndTimeline();
        syncInspectorToClip();
        scheduleSave();
        refreshCacheStatus();
      });
      listEl.appendChild(card);
    });
  }

  function renderSimSliders() {
    const box = $("sim-sliders-box");
    const c = currentClip();
    const sim = c?.board_sim || "";
    const spec = app.simSpecs[sim];
    if (!c || !spec) {
      box.classList.remove("show");
      box.innerHTML = "";
      return;
    }
    if (!c.sim_params || typeof c.sim_params !== "object") c.sim_params = {};
    box.classList.add("show");
    box.innerHTML = `<div style="font-size:11.5px;font-weight:700;color:var(--cyan)">Parametric Controls — ${esc(sim)}</div>`;
    Object.entries(spec).forEach(([key, cfg]) => {
      const val = c.sim_params[key] !== undefined ? Number(c.sim_params[key]) : Number(cfg.default);
      const step = (cfg.max - cfg.min) <= 2 ? 0.05 : 1;
      const row = document.createElement("div");
      row.className = "sim-slider-row";
      row.innerHTML = `
        <div class="field-label">
          <span class="mono">${esc(key)}</span>
          <span class="mono" style="color:var(--gold)">${val.toFixed(step < 1 ? 2 : 0)}</span>
        </div>
        <input type="range" min="${cfg.min}" max="${cfg.max}" step="${step}" value="${val}" />
      `;
      const valSpan = row.querySelectorAll("span")[1];
      const rng = row.querySelector("input");
      rng.addEventListener("input", () => {
        const nv = parseFloat(rng.value);
        c.sim_params[key] = nv;
        valSpan.textContent = nv.toFixed(step < 1 ? 2 : 0);
        scheduleSave();
        scheduleAutoPreview();
      });
      box.appendChild(row);
    });
  }

  function syncInspectorToClip() {
    const c = currentClip();
    if (!c) return;
    $("stage-clip-badge").textContent = `#${String(app.selectedIdx + 1).padStart(2, "0")} / ${app.state.clips.length}`;
    const st = app.cacheMap[app.selectedIdx] || "new";
    const sb = $("stage-cache-badge");
    sb.className = `badge badge-${st}`;
    sb.textContent = st === "cached" ? "CACHED" : st === "modified" ? "MODIFIED" : "NEW";

    $("f-speaker").value = c.speaker || "doc";
    $("f-mode").value = c.mode || "two_shot";
    $("f-background").value = c.background || "observatory_lounge";
    $("f-chapter").value = c.chapter || "";
    $("f-text").value = c.text || "";
    $("f-doc-emotion").value = c.doc_emotion || "neutral";
    $("f-friend-emotion").value = c.friend_emotion || "neutral";
    $("f-doc-arm").value = c.doc_arm || "explain_open";
    $("f-friend-arm").value = c.friend_arm || "hip";
    $("f-camera").value = c.camera || "auto_speaker_focus";
    $("f-move-action").value = c.move_action || "none";
    $("f-sfx").value = c.sfx || "";
    $("f-prop-icon").value = c.prop_icon || "";
    $("f-citation").value = c.citation || "";
    $("f-quiz-card").value = c.quiz_card || "";

    $("f-wb-text").value = c.whiteboard_text || "";
    $("f-board-sim").value = c.board_sim || "";
    $("f-chart-data").value = c.chart_data || "";
    $("f-wb-image").value = c.whiteboard_image || "";
    $("f-reveal-delay").value = c.board_reveal_delay ?? 0;
    $("f-show-hand").checked = c.show_hand !== false;
    $("f-custom-audio").value = c.custom_audio || "";

    const w = String(c.text || "").trim().split(/\s+/).filter(Boolean).length;
    $("f-word-count").textContent = `${w}w • ${estimateClipDur(c).toFixed(1)}s`;
    renderSimSliders();
  }

  function selectClip(idx) {
    app.selectedIdx = idx;
    renderClipListAndTimeline();
    syncInspectorToClip();
    scheduleAutoPreview();
  }

  function bindClipField(elId, key, transform = (v) => v, rerenderList = false) {
    const el = $(elId);
    const ev = el.type === "checkbox" || el.tagName === "SELECT" ? "change" : "input";
    el.addEventListener(ev, () => {
      const c = currentClip();
      if (!c) return;
      c[key] = transform(el.type === "checkbox" ? el.checked : el.value);
      app.cacheMap[app.selectedIdx] = "modified";
      if (key === "text") {
        const w = String(c.text || "").trim().split(/\s+/).filter(Boolean).length;
        $("f-word-count").textContent = `${w}w • ${estimateClipDur(c).toFixed(1)}s`;
      }
      if (key === "board_sim") renderSimSliders();
      if (rerenderList) renderClipListAndTimeline();
      const sb = $("stage-cache-badge");
      sb.className = "badge badge-modified";
      sb.textContent = "MODIFIED";
      scheduleSave();
      scheduleAutoPreview();
    });
  }

  async function renderPreviewFrame() {
    const c = currentClip();
    if (!c) return;
    if (app.previewAbort) app.previewAbort.abort();
    const ctrl = new AbortController();
    app.previewAbort = ctrl;
    const reqId = ++app.previewReqId;

    $("monitor-loading").classList.add("show");
    syncSettingsFromDOM();
    const chapters = [...new Set((app.state.clips || []).map((x) => (x.chapter || "").trim()).filter(Boolean))];
    try {
      const res = await fetch("/api/preview_frame", {
        method: "POST",
        signal: ctrl.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          clip: c,
          default_guest: app.state.episode_guest || "dr_nova",
          lock_guest: app.state.lock_guest !== false,
          show_captions: app.state.show_captions !== false,
          show_chapter_bar: app.state.show_chapter_bar !== false,
          chapters,
          char_fx: app.state.char_fx || {},
          bg_theme: app.state.bg_theme === "paper" ? "paper" : "cosmic",
        }),
      });
      const data = await res.json();
      if (reqId !== app.previewReqId) return;
      if (!data.ok) throw new Error(data.error || "Preview failed");
      $("preview-img").src = data.url;
      $("preview-img").style.display = "block";
      $("monitor-empty").style.display = "none";
    } catch (e) {
      if (e.name !== "AbortError") toast(e.message, "err");
    } finally {
      if (reqId === app.previewReqId) $("monitor-loading").classList.remove("show");
    }
  }

  async function refreshCacheStatus() {
    if (!app.state) return;
    syncSettingsFromDOM();
    try {
      const res = await api("/api/cache/status", {
        method: "POST",
        body: JSON.stringify({ state: app.state }),
      });
      app.cacheMap = {};
      (res.statuses || []).forEach((s) => { app.cacheMap[s.index] = s.status; });
      renderClipListAndTimeline();
      syncInspectorToClip();
    } catch (_) {}
  }

  async function playSelectedClipAudio() {
    const c = currentClip();
    if (!c) return;
    syncSettingsFromDOM();
    const ve = app.state.voice_engine || "kokoro";
    let voiceOverride = "";
    if (ve === "kokoro" || ve === "voicestudio") {
      voiceOverride = c.speaker === "friend" ? (app.state.guest_voice || "") : (app.state.host_voice || "");
    }
    try {
      toast(app.lang === "ar" ? "جاري تحضير صوت المشهد..." : "Preparing clip audio...", "info");
      const res = await api("/api/clip/audio_preview", {
        method: "POST",
        body: JSON.stringify({
          clip: c,
          voice_engine: ve,
          episode_guest: app.state.episode_guest || "dr_nova",
          voice_override: voiceOverride,
        }),
      });
      playUrl(res.url);
    } catch (e) {
      toast(e.message, "err");
    }
  }

  async function triggerRender(selectedOnly = false) {
    if (!app.state || !(app.state.clips || []).length) {
      toast(app.lang === "ar" ? "لا توجد مشاهد للرندر" : "No clips to render", "warn");
      return;
    }
    syncSettingsFromDOM();
    try {
      await api("/api/render", {
        method: "POST",
        body: JSON.stringify({
          state: app.state,
          selected_only: selectedOnly,
          selected_idx: app.selectedIdx,
        }),
      });
      $("console-drawer").classList.add("open");
      toast(selectedOnly ? "Started single clip render" : "Started Smart Cache render", "ok");
    } catch (e) {
      toast(e.message, "err");
    }
  }

  async function refreshRetentionMemory() {
    const box = $("dir-retention-box");
    try {
      const res = await api("/api/profile/retention");
      const rules = res.rules || [];
      const history = res.history || [];
      if (!rules.length && !history.length) {
        box.innerHTML = `<div class="list-item" style="color:var(--text-muted)">${app.lang === "ar" ? "لا توجد تقارير احتفاظ محفوظة بعد — حلّل ملف CSV من تبويب الطابور والتحليلات لتعليم المخرج الذكي." : "No retention feedback saved yet — analyze a YouTube CSV in Queue & Analytics to train the AI Director."}</div>`;
        return;
      }
      const items = [];
      rules.forEach((r) => items.push(`<div class="list-item" style="border-inline-start:3px solid var(--gold)"><span>${esc(r)}</span></div>`));
      history.slice(-3).reverse().forEach((h) => {
        const hk = Math.round((h.hook_retention_30s || 0) * 100);
        const av = Math.round((h.average_retention || 0) * 100);
        items.push(`<div class="list-item"><span>${esc(h.episode)}</span><span class="mono" style="color:var(--cyan)">30s: ${hk}% • Avg: ${av}%</span></div>`);
      });
      box.innerHTML = items.join("");
    } catch (_) {}
  }

  async function refreshQueue() {
    const box = $("queue-list");
    try {
      const res = await api("/api/queue");
      const jobs = res.jobs || [];
      if (!jobs.length) {
        box.innerHTML = `<div class="list-item" style="color:var(--text-muted)">${app.lang === "ar" ? "الطابور فارغ حالياً." : "Queue is empty."}</div>`;
        return;
      }
      box.innerHTML = jobs.map((j) => {
        const st = j.status || "pending";
        const cls = st === "done" ? "badge-cached" : st === "running" ? "badge-hook" : st === "failed" ? "badge-modified" : "badge-new";
        return `
          <div class="list-item">
            <div style="min-width:0">
              <strong>${esc(j.project_name)}</strong>
              <div style="font-size:11.5px;color:var(--text-secondary)">${esc(j.topic)}</div>
              ${j.error ? `<div style="font-size:11px;color:var(--rose)">${esc(j.error)}</div>` : ""}
            </div>
            <span class="badge ${cls}">${esc(st.toUpperCase())}</span>
          </div>
        `;
      }).join("");
    } catch (_) {}
  }

  function renderRetentionChart(series, dropOffs) {
    const box = $("retention-chart-box");
    if (!series || series.length < 2) {
      box.innerHTML = `<span style="color:var(--text-muted);font-size:12.5px">No chart data</span>`;
      return;
    }
    const W = 560, H = 176, padL = 34, padR = 12, padT = 14, padB = 24;
    const maxT = Math.max(1, series[series.length - 1].t);
    const maxR = Math.max(1.0, ...series.map((p) => p.r));
    const sx = (t) => padL + (t / maxT) * (W - padL - padR);
    const sy = (r) => padT + (1 - Math.max(0, Math.min(maxR, r)) / maxR) * (H - padT - padB);

    const pts = series.map((p) => `${sx(p.t).toFixed(1)},${sy(p.r).toFixed(1)}`).join(" ");
    const area = `${padL},${H - padB} ${pts} ${sx(maxT).toFixed(1)},${H - padB}`;

    let markers = "";
    (dropOffs || []).slice(0, 4).forEach((d) => {
      const x = sx(d.at_sec || 0);
      const nearest = series.reduce((a, b) => Math.abs(b.t - d.at_sec) < Math.abs(a.t - d.at_sec) ? b : a, series[0]);
      const y = sy(nearest.r);
      markers += `<line x1="${x.toFixed(1)}" y1="${padT}" x2="${x.toFixed(1)}" y2="${H - padB}" stroke="#F43F5E" stroke-width="1" stroke-dasharray="3 3" opacity="0.7"/>`;
      markers += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="#F43F5E" stroke="#070B14" stroke-width="1.5"/>`;
      markers += `<text x="${Math.min(W - 44, x + 5).toFixed(1)}" y="${Math.max(22, y - 6).toFixed(1)}" fill="#FDA4AF" font-size="10" font-family="JetBrains Mono, monospace">${esc(d.at)}</text>`;
    });

    box.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}">
        <defs>
          <linearGradient id="retGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="rgba(56,189,248,0.35)"/>
            <stop offset="100%" stop-color="rgba(56,189,248,0.02)"/>
          </linearGradient>
        </defs>
        <line x1="${padL}" y1="${sy(0.5).toFixed(1)}" x2="${W - padR}" y2="${sy(0.5).toFixed(1)}" stroke="rgba(148,163,184,0.18)" stroke-dasharray="4 4"/>
        <text x="4" y="${(sy(1.0) + 3).toFixed(1)}" fill="#64748B" font-size="10" font-family="monospace">100%</text>
        <text x="8" y="${(sy(0.5) + 3).toFixed(1)}" fill="#64748B" font-size="10" font-family="monospace">50%</text>
        <polygon points="${area}" fill="url(#retGrad)"/>
        <polyline points="${pts}" fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-linejoin="round"/>
        ${markers}
        <text x="${padL}" y="${H - 6}" fill="#64748B" font-size="10" font-family="monospace">0:00</text>
        <text x="${W - 40}" y="${H - 6}" fill="#64748B" font-size="10" font-family="monospace">${fmtMMSS(maxT)}</text>
      </svg>
    `;
  }

  async function pollTelemetry() {
    try {
      const res = await fetch("/api/telemetry");
      if (!res.ok) return;
      const { telemetry, job } = await res.json();
      if (telemetry) {
        $("tel-ram").textContent = `${Number(telemetry.free_gb || 0).toFixed(1)} GB`;
        $("dot-vs").className = `dot ${telemetry.voicestudio_online ? "online" : ""}`;
      }
      if (job) {
        const busy = !!(job.rendering || job.director_running || job.pipeline_running || job.queue_running);
        const pct = Math.round(Number(job.progress || 0) * 100);
        $("progress-fill").style.width = `${pct}%`;
        $("progress-pct").textContent = `${pct}%`;
        $("console-status").textContent = job.status || "Ready";
        $("dot-job").className = `dot ${busy ? "busy" : "online"}`;
        const logsEl = $("console-logs");
        const nextText = (job.logs || []).join("\n");
        if (logsEl.textContent !== nextText) {
          logsEl.textContent = nextText;
          logsEl.scrollTop = logsEl.scrollHeight;
        }
        if (app.wasBusy && !busy) {
          refreshCacheStatus();
          refreshQueue();
        }
        app.wasBusy = busy;
      }
    } catch (_) {}
  }

  // Command Palette
  function getCommands() {
    return [
      { id: "save", label: "Save Project / حفظ المشروع", kbd: "Ctrl+S", run: () => saveState(false) },
      { id: "preview", label: "Preview Selected Frame / معاينة الإطار", kbd: "P", run: () => renderPreviewFrame() },
      { id: "render_all", label: "Smart Render Full Episode / رندر ذكي للحلقة", kbd: "R", run: () => triggerRender(false) },
      { id: "render_one", label: "Render Selected Clip / رندر المشهد المحدد", kbd: "", run: () => triggerRender(true) },
      { id: "ws_studio", label: "Go to Studio Editor / استوديو المونتاج", kbd: "1", run: () => switchWorkspace("studio") },
      { id: "ws_director", label: "Go to Director Lab / مختبر الإخراج", kbd: "2", run: () => switchWorkspace("director") },
      { id: "ws_shorts", label: "Go to Shorts & Creator Pack / الشورتس والنشر", kbd: "3", run: () => switchWorkspace("shorts") },
      { id: "ws_queue", label: "Go to Queue & Analytics / الطابور والتحليلات", kbd: "4", run: () => switchWorkspace("queue") },
      { id: "lang", label: "Toggle Arabic / English", kbd: "", run: () => applyLanguage(app.lang === "ar" ? "en" : "ar") },
      { id: "folder", label: "Open Output Folder / فتح مجلد الإخراج", kbd: "", run: () => $("btn-open-folder").click() },
    ];
  }

  function openCmdPalette() {
    $("cmd-backdrop").classList.add("open");
    $("cmd-input").value = "";
    app.cmdActiveIdx = 0;
    renderCmdList("");
    $("cmd-input").focus();
  }

  function closeCmdPalette() {
    $("cmd-backdrop").classList.remove("open");
  }

  function renderCmdList(query) {
    const q = query.trim().toLowerCase();
    const items = getCommands().filter((c) => !q || c.label.toLowerCase().includes(q));
    app.cmdActiveIdx = Math.max(0, Math.min(items.length - 1, app.cmdActiveIdx));
    const list = $("cmd-list");
    list.innerHTML = items.map((c, i) => `
      <button class="cmd-item ${i === app.cmdActiveIdx ? "active" : ""}" data-cmd="${c.id}">
        <span>${esc(c.label)}</span>
        ${c.kbd ? `<span class="kbd">${esc(c.kbd)}</span>` : ""}
      </button>
    `).join("");
    list.querySelectorAll(".cmd-item").forEach((btn, i) => {
      btn.addEventListener("click", () => {
        closeCmdPalette();
        items[i].run();
      });
    });
    return items;
  }

  function wireEvents() {
    // Workspace Tabs
    document.querySelectorAll(".ws-tab").forEach((b) => {
      b.addEventListener("click", () => switchWorkspace(b.dataset.ws));
    });

    // Inspector Tabs
    document.querySelectorAll(".insp-tab").forEach((b) => {
      b.addEventListener("click", () => {
        document.querySelectorAll(".insp-tab").forEach((x) => x.classList.toggle("active", x === b));
        document.querySelectorAll(".insp-pane").forEach((p) => p.classList.toggle("active", p.id === `insp-${b.dataset.insp}`));
      });
    });

    // Language & Console Drawer
    $("btn-lang").addEventListener("click", () => applyLanguage(app.lang === "ar" ? "en" : "ar"));
    $("console-bar").addEventListener("click", () => {
      const open = $("console-drawer").classList.toggle("open");
      $("console-toggle-lbl").textContent = open ? "▼ Logs" : "▲ Logs";
    });

    // Project Selector & Top Actions
    $("project-select").addEventListener("change", async (e) => {
      try {
        const res = await api(`/api/project?name=${encodeURIComponent(e.target.value)}`);
        app.state = res.session;
        app.selectedIdx = 0;
        syncSettingsToDOM();
        await syncVoiceDropdowns(app.state.voice_engine);
        renderClipListAndTimeline();
        syncInspectorToClip();
        refreshCacheStatus();
        toast(`Loaded ${app.state.project_name}`, "ok");
      } catch (err) {
        toast(err.message, "err");
      }
    });

    $("btn-save").addEventListener("click", () => saveState(false));
    $("btn-open-folder").addEventListener("click", async () => {
      syncSettingsFromDOM();
      try { await api("/api/open_folder", { method: "POST", body: JSON.stringify({ project_name: app.state.project_name }) }); }
      catch (e) { toast(e.message, "err"); }
    });

    $("btn-import-sb").addEventListener("click", async () => {
      try {
        const br = await api("/api/browse", { method: "POST", body: JSON.stringify({ kind: "json" }) });
        if (!br.path) return;
        const imp = await api("/api/storyboard/import", { method: "POST", body: JSON.stringify({ path: br.path }) });
        app.state.clips = imp.clips;
        app.selectedIdx = 0;
        renderClipListAndTimeline();
        syncInspectorToClip();
        await saveState(true);
        refreshCacheStatus();
        toast(`Imported ${imp.count} scenes`, "ok");
      } catch (e) {
        toast(e.message, "err");
      }
    });

    $("btn-merge").addEventListener("click", async () => {
      syncSettingsFromDOM();
      try {
        const res = await api("/api/merge", { method: "POST", body: JSON.stringify(app.state) });
        toast(`Merged: ${res.path}`, "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-render-all").addEventListener("click", () => triggerRender(false));
    $("btn-render-one").addEventListener("click", () => triggerRender(true));

    // Studio Controls
    $("clip-filter").addEventListener("input", () => renderClipListAndTimeline());
    $("btn-refresh-cache").addEventListener("click", () => refreshCacheStatus());
    $("btn-preview-frame").addEventListener("click", () => renderPreviewFrame());
    $("s-bg-theme").addEventListener("change", () => {
      syncSettingsFromDOM();
      scheduleSave();
      renderPreviewFrame();
    });
    $("btn-play-clip-audio").addEventListener("click", () => playSelectedClipAudio());
    $("btn-insp-play-audio").addEventListener("click", () => playSelectedClipAudio());
    $("btn-toggle-shorts-guide").addEventListener("click", () => {
      $("monitor-frame").classList.toggle("show-shorts");
    });

    $("btn-add-clip").addEventListener("click", () => {
      const clips = app.state.clips || (app.state.clips = []);
      const prev = currentClip();
      const nextSpeaker = prev?.speaker === "doc" ? "friend" : "doc";
      clips.splice(app.selectedIdx + 1, 0, {
        mode: "two_shot", background: "observatory_lounge", speaker: nextSpeaker,
        guest: "", chapter: prev?.chapter || "", citation: "", chart_data: "",
        board_sim: "", sim_params: {}, text: "New dialogue line...",
        doc_emotion: "excited", friend_emotion: "amazed",
        doc_arm: "explain_open", friend_arm: "hip",
        whiteboard_text: "", whiteboard_image: "", sfx: "", prop_icon: "",
        camera: "auto_speaker_focus", move_action: "none", board_reveal_delay: 0,
        show_hand: true, reveal_color: true, overlay_format: "green_screen",
      });
      app.selectedIdx = Math.min(clips.length - 1, app.selectedIdx + 1);
      renderClipListAndTimeline();
      syncInspectorToClip();
      scheduleSave();
    });

    $("btn-dup-clip").addEventListener("click", () => {
      const c = currentClip();
      if (!c) return;
      app.state.clips.splice(app.selectedIdx + 1, 0, JSON.parse(JSON.stringify(c)));
      app.selectedIdx += 1;
      renderClipListAndTimeline();
      syncInspectorToClip();
      scheduleSave();
    });

    $("btn-del-clip").addEventListener("click", () => {
      if (!(app.state.clips || []).length) return;
      app.state.clips.splice(app.selectedIdx, 1);
      app.selectedIdx = Math.max(0, Math.min(app.state.clips.length - 1, app.selectedIdx));
      renderClipListAndTimeline();
      syncInspectorToClip();
      scheduleSave();
      refreshCacheStatus();
    });

    // Bind Clip Inspector Fields
    bindClipField("f-speaker", "speaker", (v) => v, true);
    bindClipField("f-mode", "mode", (v) => v, true);
    bindClipField("f-background", "background");
    bindClipField("f-chapter", "chapter", (v) => v, true);
    bindClipField("f-text", "text", (v) => v, true);
    bindClipField("f-doc-emotion", "doc_emotion");
    bindClipField("f-friend-emotion", "friend_emotion");
    bindClipField("f-doc-arm", "doc_arm");
    bindClipField("f-friend-arm", "friend_arm");
    bindClipField("f-camera", "camera");
    bindClipField("f-move-action", "move_action");
    bindClipField("f-sfx", "sfx", (v) => v, true);
    bindClipField("f-prop-icon", "prop_icon");
    bindClipField("f-citation", "citation");
    bindClipField("f-quiz-card", "quiz_card");
    bindClipField("f-wb-text", "whiteboard_text");
    bindClipField("f-board-sim", "board_sim", (v) => v, true);
    bindClipField("f-chart-data", "chart_data");
    bindClipField("f-wb-image", "whiteboard_image");
    bindClipField("f-reveal-delay", "board_reveal_delay", (v) => parseFloat(v) || 0);
    bindClipField("f-show-hand", "show_hand", Boolean);
    bindClipField("f-custom-audio", "custom_audio");

    // Formula Bank, AI Sim, Media Browse, NASA Search, Sketch
    $("btn-insert-formula").addEventListener("click", () => {
      const c = currentClip();
      if (!c) return;
      const idx = Number($("formula-select").value || 0);
      const f = (app.boot?.formulas || [])[idx];
      if (!f) return;
      c.mode = "whiteboard_ref";
      c.background = "physics_chalkboard";
      c.whiteboard_text = f.wb;
      c.board_sim = f.sim;
      syncInspectorToClip();
      renderClipListAndTimeline();
      scheduleSave();
      renderPreviewFrame();
      toast(`Inserted ${f.label}`, "ok");
    });

    $("btn-gen-sim").addEventListener("click", async () => {
      const c = currentClip();
      const topic = $("ai-sim-topic").value.trim();
      if (!c || !topic) return;
      try {
        toast("Generating custom AI simulation...", "info");
        const res = await api("/api/generate_sim", { method: "POST", body: JSON.stringify({ topic }) });
        c.board_sim = "custom_ai";
        c.custom_sim_code = res.code;
        c.mode = "whiteboard_ref";
        syncInspectorToClip();
        scheduleSave();
        toast("Custom AI simulation ready!", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-browse-media").addEventListener("click", async () => {
      try {
        const res = await api("/api/browse", { method: "POST", body: JSON.stringify({ kind: "media" }) });
        if (!res.path) return;
        $("f-wb-image").value = res.path;
        $("f-wb-image").dispatchEvent(new Event("input"));
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-clear-media").addEventListener("click", () => {
      $("f-wb-image").value = "";
      $("f-wb-image").dispatchEvent(new Event("input"));
    });

    $("btn-gen-sketch").addEventListener("click", async () => {
      const c = currentClip();
      if (!c) return;
      syncSettingsFromDOM();
      try {
        toast("Generating AI whiteboard diagram...", "info");
        const res = await api("/api/sketch", {
          method: "POST",
          body: JSON.stringify({
            project_name: app.state.project_name,
            text: c.text || "",
            whiteboard_text: c.whiteboard_text || "",
            instructions: app.state.instructions || "",
          }),
        });
        c.whiteboard_image = res.path;
        c.mode = "whiteboard_sketch";
        syncInspectorToClip();
        renderClipListAndTimeline();
        scheduleSave();
        toast("Diagram attached!", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-nasa-search").addEventListener("click", async () => {
      const q = $("nasa-query").value.trim() || "black hole";
      const grid = $("nasa-results");
      grid.innerHTML = `<div style="color:var(--text-muted);font-size:12px">Searching NASA...</div>`;
      try {
        const res = await api(`/api/nasa/search?q=${encodeURIComponent(q)}`);
        grid.innerHTML = (res.items || []).map((it) => `
          <button class="nasa-item" data-url="${esc(it.thumb)}" data-id="${esc(it.nasa_id)}">
            <img src="${esc(it.thumb)}" alt="${esc(it.title)}" loading="lazy" />
            <span>${esc(it.title)}</span>
          </button>
        `).join("") || `<div style="color:var(--text-muted);font-size:12px">No results</div>`;
        grid.querySelectorAll(".nasa-item").forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              const dl = await api("/api/nasa/download", {
                method: "POST",
                body: JSON.stringify({ url: btn.dataset.url, nasa_id: btn.dataset.id, project_name: app.state.project_name }),
              });
              $("f-wb-image").value = dl.path;
              $("f-wb-image").dispatchEvent(new Event("input"));
              toast("NASA image attached!", "ok");
            } catch (e) { toast(e.message, "err"); }
          });
        });
      } catch (e) { grid.innerHTML = ""; toast(e.message, "err"); }
    });

    $("btn-browse-audio").addEventListener("click", async () => {
      try {
        const res = await api("/api/browse", { method: "POST", body: JSON.stringify({ kind: "audio" }) });
        if (!res.path) return;
        $("f-custom-audio").value = res.path;
        $("f-custom-audio").dispatchEvent(new Event("input"));
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-run-qc").addEventListener("click", async () => {
      syncSettingsFromDOM();
      const box = $("qc-results");
      box.innerHTML = `<div class="list-item">Analyzing WAV files...</div>`;
      try {
        const res = await api("/api/voice_qc", {
          method: "POST",
          body: JSON.stringify({ project_name: app.state.project_name }),
        });
        const rep = res.report || {};
        const recs = rep.recommendations || [];
        const outs = rep.outliers || [];
        box.innerHTML = [
          `<div class="list-item"><span>Analyzed WAVs</span><span class="mono">${res.files}</span></div>`,
          ...recs.map((r) => `<div class="list-item" style="border-inline-start:3px solid ${outs.length ? "var(--amber)" : "var(--emerald)"}"><span>${esc(r)}</span></div>`),
        ].join("");
      } catch (e) {
        box.innerHTML = `<div class="list-item" style="color:var(--rose)">${esc(e.message)}</div>`;
      }
    });

    // Director & Settings Events
    [
      "s-project-name", "s-episode-title", "s-script-text", "s-instructions",
      "s-academic-level", "s-episode-guest", "s-gemini-model", "s-export-mode",
      "s-host-voice", "s-guest-voice", "s-music-style", "s-end-hook",
      "s-smart-cache", "s-lock-guest", "s-show-captions", "s-show-chapter-bar",
      "s-title-card", "s-summary-card", "s-end-screen", "s-bg-music",
      "s-smooth-trans", "s-lively-mode", "s-nameplates", "fx-rim", "fx-mics", "fx-react",
    ].forEach((id) => {
      const el = $(id);
      el.addEventListener(el.type === "checkbox" || el.tagName === "SELECT" ? "change" : "input", () => {
        if (id === "s-script-text") {
          const w = el.value.trim().split(/\s+/).filter(Boolean).length;
          $("dir-word-badge").textContent = `${w} words`;
        }
        syncSettingsFromDOM();
        scheduleSave();
      });
    });

    $("s-music-volume").addEventListener("input", () => {
      $("music-vol-val").textContent = Number($("s-music-volume").value).toFixed(2);
      syncSettingsFromDOM();
      scheduleSave();
    });

    $("s-voice-engine").addEventListener("change", async () => {
      syncSettingsFromDOM();
      await syncVoiceDropdowns(app.state.voice_engine);
      scheduleSave();
    });

    $("btn-audition-host").addEventListener("click", async () => {
      syncSettingsFromDOM();
      try {
        const r = await api("/api/voice/preview", { method: "POST", body: JSON.stringify({ voice: app.state.host_voice, speaker: "doc", engine: app.state.voice_engine }) });
        playUrl(r.url);
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-audition-guest").addEventListener("click", async () => {
      syncSettingsFromDOM();
      try {
        const r = await api("/api/voice/preview", { method: "POST", body: JSON.stringify({ voice: app.state.guest_voice, speaker: "friend", engine: app.state.voice_engine }) });
        playUrl(r.url);
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-preview-music").addEventListener("click", () => {
      syncSettingsFromDOM();
      const q = new URLSearchParams({ preset: app.state.music_style || "interstellar_organ", path: app.state.custom_music_path || "" });
      playUrl(`/api/audio/music_preview?${q.toString()}`);
    });

    $("btn-gen-script").addEventListener("click", async () => {
      const topic = $("dir-topic").value.trim() || $("s-episode-title").value.trim();
      if (!topic) { toast(app.lang === "ar" ? "اكتب موضوع الحلقة أولاً" : "Enter a topic first", "warn"); return; }
      syncSettingsFromDOM();
      try {
        toast("Writing AI script...", "info");
        const res = await api("/api/generate_script", {
          method: "POST",
          body: JSON.stringify({
            topic,
            duration_min: parseFloat($("dir-duration").value) || 3,
            academic_level: app.state.academic_level,
            episode_guest: app.state.episode_guest,
            gemini_model: app.state.gemini_model,
          }),
        });
        app.state.script_text = res.script;
        app.state.episode_title = res.title;
        app.state.project_name = res.slug;
        syncSettingsToDOM();
        await saveState(true);
        toast(`Script ready (${res.word_count} words)`, "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    async function runDirector(offlineFast) {
      syncSettingsFromDOM();
      try {
        toast(offlineFast ? "Splitting locally..." : "Running AI Director...", "info");
        const res = await api("/api/director", {
          method: "POST",
          body: JSON.stringify({ ...app.state, offline_fast: offlineFast }),
        });
        app.state.clips = res.clips || [];
        app.selectedIdx = 0;
        renderClipListAndTimeline();
        syncInspectorToClip();
        await saveState(true);
        refreshCacheStatus();
        switchWorkspace("studio");
        toast(res.message || `Created ${app.state.clips.length} scenes`, "ok");
      } catch (e) { toast(e.message, "err"); }
    }

    $("btn-run-director").addEventListener("click", () => runDirector(false));
    $("btn-run-director-offline").addEventListener("click", () => runDirector(true));
    $("btn-refresh-ret").addEventListener("click", () => refreshRetentionMemory());

    $("btn-oneclick-pipeline").addEventListener("click", async () => {
      syncSettingsFromDOM();
      const topic = $("dir-topic").value.trim() || app.state.episode_title || app.state.project_name;
      try {
        await api("/api/pipeline", {
          method: "POST",
          body: JSON.stringify({
            topic,
            project_name: app.state.project_name,
            script: app.state.script_text || "",
            make_shorts: true,
            voice_engine: app.state.voice_engine || "kokoro",
          }),
        });
        $("console-drawer").classList.add("open");
        toast("1-Click Pipeline started!", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    // Shorts & Creator Pack
    document.querySelectorAll("#short-layouts .layout-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        app.shortLayout = btn.dataset.layout;
        document.querySelectorAll("#short-layouts .layout-card").forEach((b) => b.classList.toggle("active", b === btn));
      });
    });

    $("btn-auto-hook").addEventListener("click", () => {
      const clips = app.state?.clips || [];
      if (!clips.length) return;
      const idx = getBestHookIdx(clips);
      $("sh-clip-idx").value = String(idx);
      $("sh-start").value = "";
      $("sh-hook-text").value = String(clips[idx].text || "").slice(0, 72);
      toast(`Picked Hook Clip #${idx + 1}`, "ok");
    });

    $("btn-make-short").addEventListener("click", async () => {
      syncSettingsFromDOM();
      try {
        toast("Cutting 9:16 Short...", "info");
        const res = await api("/api/shorts/make", {
          method: "POST",
          body: JSON.stringify({
            project_name: app.state.project_name,
            clips: app.state.clips || [],
            clip_index: Number($("sh-clip-idx").value || 0),
            start: $("sh-start").value.trim(),
            duration: parseFloat($("sh-duration").value) || 40,
            layout: app.shortLayout,
            hook_text: $("sh-hook-text").value.trim(),
          }),
        });
        $("short-player-wrap").style.display = "flex";
        $("short-video").src = res.url;
        toast(`Short ready (start ${res.start}s)`, "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-gen-thumbs-ab").addEventListener("click", async () => {
      syncSettingsFromDOM();
      const grid = $("thumb-variants-grid");
      grid.innerHTML = `<div style="color:var(--text-muted);font-size:12px">Rendering 3 variants...</div>`;
      try {
        const res = await api("/api/youtube/thumbnails_ab", {
          method: "POST",
          body: JSON.stringify({
            project_name: app.state.project_name,
            hook_text: $("th-hook").value.trim() || "TIME STOPS?",
            subtitle: $("th-sub").value.trim(),
            guest_id: app.state.episode_guest || "dr_nova",
          }),
        });
        grid.innerHTML = (res.variants || []).map((v, i) => `
          <div class="thumb-card">
            <img src="${esc(v.url)}" alt="${esc(v.name)}" />
            <div class="thumb-card-foot">
              <span>Variant ${String.fromCharCode(65 + i)}</span>
              <a href="${esc(v.url)}" download="${esc(v.name)}" class="btn btn-sm btn-ghost">↓</a>
            </div>
          </div>
        `).join("");
        toast("Generated A/B/C Thumbnails!", "ok");
      } catch (e) { grid.innerHTML = ""; toast(e.message, "err"); }
    });

    $("btn-gen-seo").addEventListener("click", async () => {
      syncSettingsFromDOM();
      const box = $("seo-output");
      box.innerHTML = `<div class="list-item">Generating SEO Pack...</div>`;
      try {
        const res = await api("/api/youtube/seo", { method: "POST", body: JSON.stringify(app.state) });
        const seo = res.seo || {};
        const blocks = [
          { k: "High-CTR Titles", v: (seo.titles || []).join("\n") },
          { k: "Description", v: seo.description || "" },
          { k: "Tags", v: seo.tags || "" },
          { k: "Pinned Comment", v: seo.pinned_comment || "" },
          { k: "Next-Video Hook", v: seo.next_video_hook || "" },
        ];
        box.innerHTML = blocks.map((b, i) => `
          <div class="list-item" style="flex-direction:column;align-items:stretch;gap:6px">
            <div class="row" style="justify-content:space-between">
              <strong style="font-size:12px;color:var(--gold)">${esc(b.k)}</strong>
              <button class="btn btn-sm btn-ghost" data-copy="${i}">Copy</button>
            </div>
            <div class="ltr" style="font-size:12px;white-space:pre-wrap;color:var(--text-secondary)">${esc(b.v)}</div>
          </div>
        `).join("");
        box.querySelectorAll("[data-copy]").forEach((btn) => {
          btn.addEventListener("click", () => {
            navigator.clipboard.writeText(blocks[Number(btn.dataset.copy)].v);
            toast("Copied!", "ok");
          });
        });
      } catch (e) { box.innerHTML = ""; toast(e.message, "err"); }
    });

    // Queue & Analytics
    $("btn-queue-add").addEventListener("click", async () => {
      const topic = $("q-topic").value.trim();
      const project_name = $("q-project").value.trim() || topic.toLowerCase().replace(/[^a-z0-9]+/g, "_").slice(0, 28);
      if (!topic) { toast("Enter a topic", "warn"); return; }
      try {
        await api("/api/queue/add", {
          method: "POST",
          body: JSON.stringify({
            topic,
            project_name,
            voice_engine: $("q-voice").value,
            make_shorts: $("q-shorts").checked,
          }),
        });
        $("q-topic").value = "";
        $("q-project").value = "";
        refreshQueue();
        toast("Added to overnight queue", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-queue-run").addEventListener("click", async () => {
      try {
        await api("/api/queue/run", { method: "POST", body: "{}" });
        $("console-drawer").classList.add("open");
        toast("Queue started!", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-queue-clear").addEventListener("click", async () => {
      try {
        await api("/api/queue/clear", { method: "POST", body: "{}" });
        refreshQueue();
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-browse-csv").addEventListener("click", async () => {
      try {
        const res = await api("/api/browse", { method: "POST", body: JSON.stringify({ kind: "csv" }) });
        if (res.path) $("an-csv-path").value = res.path;
      } catch (e) { toast(e.message, "err"); }
    });

    $("btn-run-analytics").addEventListener("click", async () => {
      const csv_path = $("an-csv-path").value.trim();
      if (!csv_path) { toast("Pick a retention CSV first", "warn"); return; }
      try {
        const res = await api("/api/analytics", {
          method: "POST",
          body: JSON.stringify({
            csv_path,
            episode_title: app.state?.episode_title || app.state?.project_name || "",
            save_feedback: true,
          }),
        });
        const rep = res.report || {};
        $("kpi-hook-val").textContent = `${Math.round((rep.hook_retention_30s || 0) * 100)}%`;
        $("kpi-avg-val").textContent = `${Math.round((rep.average_retention || 0) * 100)}%`;
        $("kpi-dur-val").textContent = fmtMMSS(rep.duration_sec || 0);
        renderRetentionChart(res.series || [], rep.drop_offs || []);
        $("analytics-recs").innerHTML = (rep.recommendations || []).map((r) =>
          `<div class="list-item" style="border-inline-start:3px solid var(--cyan)"><span>${esc(r)}</span></div>`
        ).join("");
        refreshRetentionMemory();
        toast(app.lang === "ar" ? "تم التحليل وحفظ التوصيات للمخرج الذكي" : "Analyzed & saved to Director memory", "ok");
      } catch (e) { toast(e.message, "err"); }
    });

    // Command Palette & Shortcuts
    $("btn-cmd").addEventListener("click", openCmdPalette);
    $("cmd-backdrop").addEventListener("click", (e) => { if (e.target === $("cmd-backdrop")) closeCmdPalette(); });
    $("cmd-input").addEventListener("input", () => { app.cmdActiveIdx = 0; renderCmdList($("cmd-input").value); });
    $("cmd-input").addEventListener("keydown", (e) => {
      if (e.key === "Escape") { closeCmdPalette(); return; }
      if (e.key === "ArrowDown") { e.preventDefault(); app.cmdActiveIdx++; renderCmdList($("cmd-input").value); }
      if (e.key === "ArrowUp") { e.preventDefault(); app.cmdActiveIdx--; renderCmdList($("cmd-input").value); }
      if (e.key === "Enter") {
        e.preventDefault();
        const items = renderCmdList($("cmd-input").value);
        if (items[app.cmdActiveIdx]) { closeCmdPalette(); items[app.cmdActiveIdx].run(); }
      }
    });

    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openCmdPalette();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        saveState(false);
      } else if (e.altKey && e.key === "ArrowDown") {
        e.preventDefault();
        const n = (app.state?.clips || []).length;
        if (n) selectClip(Math.min(n - 1, app.selectedIdx + 1));
      } else if (e.altKey && e.key === "ArrowUp") {
        e.preventDefault();
        if ((app.state?.clips || []).length) selectClip(Math.max(0, app.selectedIdx - 1));
      }
    });
  }

  async function init() {
    applyLanguage(app.lang);
    fillSelect($("f-doc-emotion"), EMOTIONS);
    fillSelect($("f-friend-emotion"), EMOTIONS);
    fillSelect($("f-doc-arm"), ARMS);
    fillSelect($("f-friend-arm"), ARMS);
    fillSelect($("f-sfx"), SFX_LIST, (x) => x, (x) => x || "(none)");

    wireEvents();

    try {
      const [boot, simRes] = await Promise.all([
        api("/api/bootstrap"),
        api("/api/sim_specs").catch(() => ({ specs: {} })),
      ]);
      app.boot = boot;
      app.state = boot.session;
      app.simSpecs = simRes.specs || {};

      $("tel-keys").textContent = String(boot.gemini_keys || 0);
      fillSelect($("project-select"), boot.projects || ["astro_demo"]);
      fillSelect($("s-episode-guest"), boot.guests || [], (g) => g.id, (g) => g.label);
      fillSelect($("s-gemini-model"), boot.gemini_models || ["Auto (Latest Flash)"]);
      fillSelect($("f-board-sim"), boot.board_sims || [""], (x) => x, (x) => x || "(none)");
      fillSelect($("f-prop-icon"), boot.prop_icons || [""], (x) => x, (x) => x || "(none)");
      fillSelect($("formula-select"), (boot.formulas || []).map((f, i) => ({ i, label: f.label })), (x) => x.i, (x) => x.label);

      await syncVoiceDropdowns(app.state.voice_engine || "kokoro");
      syncSettingsToDOM();
      renderClipListAndTimeline();
      syncInspectorToClip();
      refreshCacheStatus();
      refreshRetentionMemory();
      pollTelemetry();
      setInterval(pollTelemetry, 2500);
    } catch (e) {
      toast(`Bootstrap failed: ${e.message}`, "err");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
