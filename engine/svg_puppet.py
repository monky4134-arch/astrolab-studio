"""
Version 8 (AstroLab Studio — Documentary Cast Edition):
- Main Host (doc slot): Young space-obsessed host ("Astro") with messy youthful hair,
  space hoodie (ringed-planet & rocket emblem), and studio headphones around neck.
- 6 Documentary Guest Characters (friend slot, switchable per episode OR per clip):
    1. dr_nova    : Dr. Nova (Astrophysicist & Cosmologist)
    2. commander  : Commander Marcus (Astronaut & Mission Pilot)
    3. prof_orion : Prof. Orion (Theoretical Physicist)
    4. eng_lyra   : Eng. Lyra (Rocket & Telescope Engineer)
    5. friend     : Sam (Curious Space Fan)
    6. aria_ai    : A.R.I.A. (Cosmic AI Hologram)
- Optional Broadcast Documentary Lower-Third Nameplate (#doc_nameplate)
- 5 selectable layered illustrated backgrounds:
    observatory_lounge, astro_whiteboard, star_map_board, physics_chalkboard, deep_space_stage
"""

import base64
import os
from functools import lru_cache
from pathlib import Path

HOST_PROFILE = {
    "id": "astro",
    "name": "ASTRO",
    "role": "Space Documentary Host",
    "kokoro_voice": "am_echo",
    "gemini_voice": "Puck",
    "edge_voice": {"voice": "en-US-AndrewMultilingualNeural", "rate": "+3%", "pitch": "+2Hz"},
    "accent": "#E9C46A",
}

GUEST_CAST = {
    "dr_nova": {
        "id": "dr_nova",
        "label": "Dr. Nova — Astrophysicist",
        "name": "DR. NOVA",
        "role": "Astrophysicist & Cosmologist",
        "kokoro_voice": "af_bella",
        "gemini_voice": "Kore",
        "edge_voice": {"voice": "en-US-AriaNeural", "rate": "+0%", "pitch": "+0Hz"},
        "accent": "#6C63FF",
    },
    "commander": {
        "id": "commander",
        "label": "Commander Marcus — Astronaut",
        "name": "CMDR. MARCUS",
        "role": "Astronaut & Mission Pilot",
        "kokoro_voice": "am_fenrir",
        "gemini_voice": "Fenrir",
        "edge_voice": {"voice": "en-US-ChristopherNeural", "rate": "+0%", "pitch": "-2Hz"},
        "accent": "#E76F51",
    },
    "prof_orion": {
        "id": "prof_orion",
        "label": "Prof. Orion — Theoretical Physicist",
        "name": "PROF. ORION",
        "role": "Theoretical Physicist",
        "kokoro_voice": "bm_george",
        "gemini_voice": "Charon",
        "edge_voice": {"voice": "en-GB-RyanNeural", "rate": "-2%", "pitch": "-2Hz"},
        "accent": "#E9C46A",
    },
    "eng_lyra": {
        "id": "eng_lyra",
        "label": "Eng. Lyra — Rocket Engineer",
        "name": "ENG. LYRA",
        "role": "Rocket & Telescope Engineer",
        "kokoro_voice": "af_nova",
        "gemini_voice": "Aoede",
        "edge_voice": {"voice": "en-US-JennyNeural", "rate": "+3%", "pitch": "+1Hz"},
        "accent": "#F4A261",
    },
    "friend": {
        "id": "friend",
        "label": "Sam — Curious Space Fan",
        "name": "SAM",
        "role": "Curious Space Enthusiast",
        "kokoro_voice": "am_liam",
        "gemini_voice": "Puck",
        "edge_voice": {"voice": "en-US-BrianMultilingualNeural", "rate": "+4%", "pitch": "+0Hz"},
        "accent": "#2A9D8F",
    },
    "aria_ai": {
        "id": "aria_ai",
        "label": "A.R.I.A. — Cosmic AI Hologram",
        "name": "A.R.I.A.",
        "role": "Cosmic AI Hologram",
        "kokoro_voice": "bf_emma",
        "gemini_voice": "Leda",
        "edge_voice": {"voice": "en-GB-SoniaNeural", "rate": "+2%", "pitch": "+2Hz"},
        "accent": "#4CC9F0",
    },
    "dj_pulse": {
        "id": "dj_pulse",
        "label": "Pulse — Radio & SETI Analyst",
        "name": "PULSE",
        "role": "Radio & SETI Analyst",
        "kokoro_voice": "am_puck",
        "gemini_voice": "Puck",
        "edge_voice": {"voice": "en-US-AndrewMultilingualNeural", "rate": "+3%", "pitch": "+2Hz"},
        "accent": "#4DA8B4",
    },
    "dr_nightshift": {
        "id": "dr_nightshift",
        "label": "Dr. Nightshift — Observatory Astronomer",
        "name": "DR. NIGHTSHIFT",
        "role": "Observatory Night-Shift Astronomer",
        "kokoro_voice": "am_onyx",
        "gemini_voice": "Charon",
        "edge_voice": {"voice": "en-US-GuyNeural", "rate": "-3%", "pitch": "-3Hz"},
        "accent": "#8B3A4E",
    },
    "leo_viz": {
        "id": "leo_viz",
        "label": "Leo Viz — Cosmic Illustrator",
        "name": "LEO VIZ",
        "role": "Cosmic Data Illustrator",
        "kokoro_voice": "bm_fable",
        "gemini_voice": "Aoede",
        "edge_voice": {"voice": "en-GB-RyanNeural", "rate": "+0%", "pitch": "+1Hz"},
        "accent": "#D9A752",
    },
    "max_thrust": {
        "id": "max_thrust",
        "label": "Max Thrust — Extreme Physics Challenger",
        "name": "MAX THRUST",
        "role": "Extreme Astrophysics Challenger",
        "kokoro_voice": "am_adam",
        "gemini_voice": "Fenrir",
        "edge_voice": {"voice": "en-US-ChristopherNeural", "rate": "+4%", "pitch": "+0Hz"},
        "accent": "#C94A4A",
    },
    "quanta": {
        "id": "quanta",
        "label": "Quanta — Theoretical Physics Nerd",
        "name": "QUANTA",
        "role": "Theoretical Physics Researcher",
        "kokoro_voice": "bm_daniel",
        "gemini_voice": "Leda",
        "edge_voice": {"voice": "en-GB-LibbyNeural", "rate": "+2%", "pitch": "+1Hz"},
        "accent": "#7FA67E",
    },
}

GUEST_IDS = list(GUEST_CAST.keys())
GUEST_LABELS = [GUEST_CAST[gid]["label"] for gid in GUEST_IDS]
GUEST_LABEL_TO_ID = {GUEST_CAST[gid]["label"]: gid for gid in GUEST_IDS}
PROP_ICONS = ["", "idea", "alert", "black_hole", "rocket", "clock", "atom", "mind_blown"]
BOARD_SIMS = [
    "",
    "black_hole_sim",
    "spacetime_well",
    "kepler_orbit",
    "doppler_wave",
    "cosmic_scale",
    "wormhole_bridge",
    "gravitational_waves",
    "time_dilation_clocks",
    "quantum_entanglement",
    "double_slit",
    "pulsar_beam",
    "supernova_collapse",
    "big_bang_inflation",
    "dark_matter_halo",
    "hawking_radiation",
    "custom_ai",
]

# --- Photographic backgrounds (assets/backgrounds/<theme>_<name>.jpg) ---
# Two episode themes: "cosmic" (dark cinematic) and "paper" (warm hand-drawn
# paper). The stage shows the photo for the scene's background+theme when the
# file exists and falls back to the hand-drawn SVG room otherwise. Only ONE
# image is ever embedded/injected per scene — never all five.
BG_THEMES = ("cosmic", "paper")
COSMIC_BACKGROUNDS = (
    "observatory_lounge",
    "astro_whiteboard",
    "star_map_board",
    "physics_chalkboard",
    "deep_space_stage",
)
# Legacy storyboard names -> canonical background. MUST stay in sync with the
# bgAliases map inside applyFrame (JS) and legacy_bg_map in engine/renderer.py.
BACKGROUND_ALIASES = {
    "vanilla_tea_room": "observatory_lounge",
    "cozy_tea_room": "observatory_lounge",
    "vanilla_whiteboard": "astro_whiteboard",
    "whiteboard_studio": "astro_whiteboard",
    "cork_evidence_board": "star_map_board",
    "doctor_office": "star_map_board",
    "slate_gray_board": "physics_chalkboard",
    "vanilla_minimal_stage": "deep_space_stage",
    "dramatic_stage": "deep_space_stage",
}


def normalize_background(raw: str | None, mode: str | None = None) -> str:
    """Canonical background name for a clip, mirroring applyFrame's JS logic:
    explicit background (aliases resolved), else the whiteboard default for
    whiteboard modes, else the observatory lounge. Unknown names pass through
    unchanged (the stage then uses its SVG fallback / plain backdrop)."""
    val = (raw or "").strip()
    if not val:
        val = "astro_whiteboard" if mode in ("whiteboard_ref", "whiteboard_sketch") else "observatory_lounge"
    return BACKGROUND_ALIASES.get(val, val)


def normalize_theme(raw: str | None) -> str:
    """Canonical background theme: "paper" only when asked, else "cosmic"."""
    return "paper" if (raw or "").strip().lower() == "paper" else "cosmic"


@lru_cache(maxsize=len(COSMIC_BACKGROUNDS) * len(BG_THEMES))
def background_image_uri(background: str, theme: str = "cosmic") -> str:
    """base64 data URI for assets/backgrounds/<theme>_<background>.jpg, or ""
    when the background has no photo (unknown name or missing file)."""
    name = normalize_background(background)
    if name not in COSMIC_BACKGROUNDS:
        return ""
    path = (
        Path(__file__).resolve().parent.parent / "assets" / "backgrounds"
        / f"{normalize_theme(theme)}_{name}.jpg"
    )
    try:
        data = path.read_bytes()
    except OSError:
        # The repo stores the photos as .jpg.b64 text (the push tooling is
        # UTF-8 only); decode on the fly when the raw jpg is absent.
        try:
            encoded = path.with_suffix(".jpg.b64").read_text(encoding="ascii")
            data = base64.b64decode("".join(encoded.split()))
        except (OSError, ValueError):
            return ""
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")


def normalize_guest_id(raw: str | None, fallback: str = "dr_nova") -> str:
    val = (raw or "").strip()
    if not val:
        return fallback
    if val in GUEST_CAST:
        return val
    if val in GUEST_LABEL_TO_ID:
        return GUEST_LABEL_TO_ID[val]
    low = val.lower()
    aliases = {
        "nova": "dr_nova",
        "dr nova": "dr_nova",
        "dr. nova": "dr_nova",
        "astrophysicist": "dr_nova",
        "marcus": "commander",
        "cmdr": "commander",
        "cmdr. marcus": "commander",
        "commander marcus": "commander",
        "astronaut": "commander",
        "orion": "prof_orion",
        "prof orion": "prof_orion",
        "prof. orion": "prof_orion",
        "professor": "prof_orion",
        "lyra": "eng_lyra",
        "eng lyra": "eng_lyra",
        "eng. lyra": "eng_lyra",
        "engineer": "eng_lyra",
        "sam": "friend",
        "aria": "aria_ai",
        "a.r.i.a.": "aria_ai",
        "ai": "aria_ai",
        "hologram": "aria_ai",
        "pulse": "dj_pulse",
        "dj pulse": "dj_pulse",
        "headphones": "dj_pulse",
        "seti": "dj_pulse",
        "nightshift": "dr_nightshift",
        "dr nightshift": "dr_nightshift",
        "dr. nightshift": "dr_nightshift",
        "tired": "dr_nightshift",
        "coffee": "dr_nightshift",
        "leo": "leo_viz",
        "leo viz": "leo_viz",
        "artist": "leo_viz",
        "beret": "leo_viz",
        "max": "max_thrust",
        "max thrust": "max_thrust",
        "thrust": "max_thrust",
        "headband": "max_thrust",
        "quanta": "quanta",
        "bookworm": "quanta",
        "nerd": "quanta",
        "curly": "quanta",
    }
    return aliases.get(low, fallback)


def get_guest_info(guest_id: str | None) -> dict:
    gid = normalize_guest_id(guest_id, fallback="dr_nova")
    return GUEST_CAST[gid]


DOC_SVG_INNER = r"""
  <g id="doc_root">
    <ellipse id="doc_shadow" cx="490" cy="892" rx="140" ry="22" fill="rgba(35,28,20,0.14)"/>

    <g id="doc_legs" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" fill="#1E1E24">
      <g id="doc_leg_l" transform="rotate(0 424 714)">
        <path d="M 424 714 C 422 775 416 825 412 872" fill="none"/>
        <ellipse cx="424" cy="884" rx="23" ry="11" transform="rotate(22 424 884)"/>
      </g>
      <g id="doc_leg_r" transform="rotate(0 558 714)">
        <path d="M 558 714 C 562 770 558 820 556 866" fill="none"/>
        <ellipse cx="574" cy="870" rx="24" ry="10" transform="rotate(5 574 870)"/>
      </g>
      <!-- Seated bent legs (shown when sitting on Observatory chairs) -->
      <g id="doc_legs_seated" style="display:none">
        <path d="M 452 708 L 542 718 Q 562 722 560 744 L 552 868" fill="none"/>
        <ellipse cx="572" cy="874" rx="24" ry="11" transform="rotate(4 572 874)"/>
        <path d="M 526 706 L 606 718 Q 624 722 622 744 L 616 862" fill="none"/>
        <ellipse cx="636" cy="868" rx="24" ry="11" transform="rotate(4 636 868)"/>
      </g>
    </g>

    <g id="doc_arm_left_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="doc_arm_left" d="M 415 446 Q 362 535 346 648" fill="none"/>
      <g id="doc_hand_left" transform="translate(346, 648)"></g>
    </g>

    <!-- Young Space-Obsessed Host: Space Hoodie + Headphones around neck -->
    <g id="doc_torso">
      <!-- Hoodie hood fold resting behind shoulders -->
      <path id="doc_hoodie_fold" d="M 404 446 C 428 486 552 486 576 446 C 562 418 418 418 404 446 Z"
            fill="#2B3E63" stroke="#1E1E24" stroke-width="10" stroke-linejoin="round"/>
      <!-- Main Hoodie Torso (warm cosmic navy-slate tint, clean doodle ink) -->
      <path id="doc_hoodie_main" d="M 420 436 C 392 522 375 645 385 692 C 425 724 550 724 592 692 C 605 640 585 515 562 436 Z"
            fill="#344B75" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Cosmic Rim Lighting on Hoodie (toggled via fx.rim_lighting) -->
      <g id="doc_torso_rim" style="display:none" pointer-events="none">
        <path d="M 556 448 C 578 520 595 634 584 686" fill="none" stroke="#60A5FA" stroke-width="9" stroke-linecap="round" opacity="0.58"/>
        <path d="M 396 686 C 435 716 544 716 582 686" fill="none" stroke="rgba(10,16,32,0.34)" stroke-width="14" stroke-linecap="round"/>
      </g>
      <!-- Hoodie kangaroo pocket seam -->
      <path d="M 416 678 L 434 624 L 548 624 L 566 678" fill="#2A3E63" stroke="#1E1E24" stroke-width="6.5" stroke-linejoin="round"/>
      <!-- Hoodie drawstrings with gold aglets -->
      <g id="doc_drawstrings" stroke-linecap="round">
        <path d="M 464 468 Q 458 510 462 542" fill="none" stroke="#FAF7F2" stroke-width="6"/>
        <path d="M 522 468 Q 528 510 524 542" fill="none" stroke="#FAF7F2" stroke-width="6"/>
        <circle cx="462" cy="544" r="4.5" fill="#E9C46A" stroke="#1E1E24" stroke-width="2.5"/>
        <circle cx="524" cy="544" r="4.5" fill="#E9C46A" stroke="#1E1E24" stroke-width="2.5"/>
      </g>
      <!-- Space-nerd Chest Graphic: Ringed Saturn + Tiny Orbiting Rocket & Stars -->
      <g transform="translate(494, 560)">
        <ellipse cx="0" cy="0" rx="46" ry="15" transform="rotate(-18)" fill="none" stroke="#E9C46A" stroke-width="6"/>
        <circle cx="0" cy="0" r="22" fill="#E76F51" stroke="#1E1E24" stroke-width="5"/>
        <path d="M -38 11 Q 0 22 40 -10" fill="none" stroke="#E9C46A" stroke-width="6" stroke-linecap="round"/>
        <!-- Tiny white stars on hoodie -->
        <circle cx="-44" cy="-22" r="3.5" fill="#FAF7F2"/>
        <circle cx="44" cy="-26" r="3" fill="#E9C46A"/>
        <circle cx="38" cy="24" r="2.8" fill="#FAF7F2"/>
      </g>
      <!-- Over-Ear Studio Headphones resting casually around neck -->
      <g id="doc_headphones" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 432 448 Q 492 492 552 448" fill="none" stroke="#222630" stroke-width="11"/>
        <!-- Left & Right Ear Cups -->
        <rect x="412" y="454" width="32" height="48" rx="14" transform="rotate(-18 428 478)" fill="#E76F51" stroke-width="6"/>
        <rect x="418" y="463" width="12" height="30" rx="6" transform="rotate(-18 424 478)" fill="#222630" stroke="none"/>
        <rect x="540" y="454" width="32" height="48" rx="14" transform="rotate(18 556 478)" fill="#E76F51" stroke-width="6"/>
        <rect x="554" y="463" width="12" height="30" rx="6" transform="rotate(18 560 478)" fill="#222630" stroke="none"/>
      </g>
    </g>

    <g id="doc_arm_right_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="doc_arm_right" d="M 562 446 Q 618 575 702 526" fill="none"/>
      <g id="doc_hand_right" transform="translate(702, 526)"></g>
    </g>

    <g id="doc_head_group" transform="rotate(0 490 444)">
      <g id="doc_head_base">
        <!-- Back messy hair tuft silhouette -->
        <path id="doc_hair_back" d="M 332 272 C 304 218 326 150 388 140 C 420 96 510 92 554 128 C 608 118 656 168 648 228 L 622 232 C 612 182 558 164 490 168 C 420 172 364 204 352 268 Z"
              fill="#2B2A33" stroke="#1E1E24" stroke-width="10" stroke-linejoin="round"/>
        <!-- Cartoon Ears (left & right with subtle inner curve) -->
        <g id="doc_ears" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
          <ellipse cx="342" cy="304" rx="22" ry="30" fill="#FAF7F2" stroke-width="10"/>
          <path d="M 346 292 Q 334 304 346 316" fill="none" stroke-width="5.5"/>
          <ellipse cx="638" cy="304" rx="22" ry="30" fill="#FAF7F2" stroke-width="10"/>
          <path d="M 634 292 Q 646 304 634 316" fill="none" stroke-width="5.5"/>
        </g>
        <!-- Face -->
        <ellipse cx="490" cy="292" rx="150" ry="154" fill="#FAF7F2" stroke="#1E1E24" stroke-width="13"/>
        <!-- Cosmic Rim Lighting & Soft Depth Shading on Face (toggled via fx.rim_lighting) -->
        <g id="doc_head_rim" style="display:none" pointer-events="none">
          <path d="M 622 238 A 140 144 0 0 1 564 416" fill="none" stroke="#38BDF8" stroke-width="10" stroke-linecap="round" opacity="0.52"/>
          <path d="M 358 340 A 142 142 0 0 0 562 424" fill="none" stroke="rgba(15,23,42,0.14)" stroke-width="16" stroke-linecap="round"/>
        </g>
        <!-- Subtle youthful warm cheek blush -->
        <ellipse cx="426" cy="346" rx="20" ry="10" fill="rgba(235,130,120,0.22)"/>
        <ellipse cx="602" cy="340" rx="18" ry="10" fill="rgba(235,130,120,0.22)"/>
        <!-- Youthful spiky / tousled front bangs (space-nerd vibe, NO old-man glasses!) -->
        <path id="doc_hair_front" d="M 342 252 C 350 184 416 138 496 138 C 578 138 634 176 638 238
                 C 618 202 588 184 556 208 C 566 184 548 172 512 204
                 C 514 178 486 166 444 206 C 446 182 414 182 384 222
                 C 372 236 356 248 342 252 Z"
              fill="#2B2A33" stroke="#1E1E24" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
        <!-- Energetic cowlick spikes on top -->
        <path id="doc_cowlick" d="M 454 136 Q 436 96 472 114 Q 496 86 516 122" fill="#2B2A33" stroke="#1E1E24" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
      <g id="doc_eyes"></g>
      <g id="doc_brows" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"></g>
      <!-- Optional Customizer Glasses for Host -->
      <g id="doc_custom_glasses" style="display:none" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round" stroke-linejoin="round">
        <rect x="424" y="256" width="84" height="60" rx="18" fill="rgba(56,189,248,0.10)"/>
        <rect x="532" y="256" width="84" height="60" rx="18" fill="rgba(56,189,248,0.10)"/>
        <path d="M 508 282 Q 520 274 532 282"/>
        <path d="M 424 282 L 350 276"/>
      </g>
      <g id="doc_mouth"></g>
      <g id="doc_accents"></g>
    </g>

    <g id="doc_arm_front_overlay" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"></g>
  </g>
"""

FRIEND_SVG_INNER = r"""
  <g id="friend_root">
    <ellipse id="friend_shadow" cx="500" cy="914" rx="145" ry="22" fill="rgba(35,28,20,0.14)"/>

    <g id="friend_legs" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" fill="#1E1E24">
      <g id="friend_leg_l" transform="rotate(0 428 724)">
        <path d="M 428 724 C 428 785 430 842 432 896" fill="none"/>
        <ellipse cx="416" cy="902" rx="25" ry="11" transform="rotate(-12 416 902)"/>
      </g>
      <g id="friend_leg_r" transform="rotate(0 568 724)">
        <path d="M 568 724 C 574 785 582 845 588 906" fill="none"/>
        <ellipse cx="576" cy="914" rx="24" ry="11" transform="rotate(-24 576 914)"/>
      </g>
      <!-- Seated bent legs (shown when sitting on Observatory chairs) -->
      <g id="friend_legs_seated" style="display:none">
        <path d="M 548 708 L 458 718 Q 438 722 440 744 L 448 868" fill="none"/>
        <ellipse cx="428" cy="874" rx="24" ry="11" transform="rotate(-4 428 874)"/>
        <path d="M 474 706 L 394 718 Q 376 722 378 744 L 384 862" fill="none"/>
        <ellipse cx="364" cy="868" rx="24" ry="11" transform="rotate(-4 364 868)"/>
      </g>
    </g>

    <g id="friend_arm_left_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="friend_arm_left" d="M 418 450 Q 374 535 362 654" fill="none"/>
      <g id="friend_hand_left" transform="translate(362, 654)"></g>
    </g>

    <g id="friend_torso">
      <!-- Base Torso Shape (used by Sam/friend) -->
      <path id="friend_torso_base" d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
            fill="#FAF7F2" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>

      <!-- GUEST 1: Dr. Nova (Astrophysicist blazer + lapels + gold star pin) -->
      <g class="guest-layer" data-guest="dr_nova" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#4A3F6B" stroke-width="13"/>
        <polygon points="452,448 544,448 498,568" fill="#FAF7F2" stroke-width="6"/>
        <path d="M 452 448 L 434 516 L 468 532 L 498 568" fill="#3B3157" stroke-width="6"/>
        <path d="M 544 448 L 562 516 L 528 532 L 498 568" fill="#3B3157" stroke-width="6"/>
        <polygon points="544,536 549,548 562,549 552,557 555,569 544,562 533,569 536,557 526,549 539,548"
                 fill="#E9C46A" stroke-width="3.5"/>
        <circle cx="498" cy="604" r="7" fill="#E9C46A" stroke-width="3.5"/>
        <circle cx="498" cy="648" r="7" fill="#E9C46A" stroke-width="3.5"/>
      </g>

      <!-- GUEST 2: Commander Marcus (Astronaut Flight Suit + Mission Patch + Collar Ring) -->
      <g class="guest-layer" data-guest="commander" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#F2F4F8" stroke-width="13"/>
        <ellipse cx="498" cy="454" rx="74" ry="18" fill="#D47452" stroke-width="7"/>
        <path d="M 448 470 L 438 712" fill="none" stroke="#3B5B92" stroke-width="12"/>
        <path d="M 548 470 L 558 712" fill="none" stroke="#3B5B92" stroke-width="12"/>
        <rect x="462" y="536" width="72" height="58" rx="9" fill="#DCE3EE" stroke-width="6"/>
        <circle cx="482" cy="558" r="8" fill="#E63946" stroke-width="3.5"/>
        <circle cx="508" cy="558" r="8" fill="#2A9D8F" stroke-width="3.5"/>
        <line x1="474" y1="578" x2="522" y2="578" stroke="#1E1E24" stroke-width="5"/>
        <circle cx="446" cy="512" r="19" fill="#264653" stroke-width="4.5"/>
        <path d="M 436 518 Q 446 500 458 506" fill="none" stroke="#E9C46A" stroke-width="4"/>
      </g>

      <!-- GUEST 3: Prof. Orion (Academic Sweater Vest + Collared Shirt + Bowtie) -->
      <g class="guest-layer" data-guest="prof_orion" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#6B705C" stroke-width="13"/>
        <polygon points="454,446 542,446 498,526" fill="#FAF7F2" stroke-width="6"/>
        <polygon points="498,554 522,592 498,630 474,592" fill="rgba(233,196,106,0.35)" stroke="#1E1E24" stroke-width="4"/>
        <g transform="translate(498, 474)">
          <polygon points="-28,-13 0,0 -28,13" fill="#9B2226" stroke-width="5"/>
          <polygon points="28,-13 0,0 28,13" fill="#9B2226" stroke-width="5"/>
          <circle cx="0" cy="0" r="8" fill="#AE2012" stroke-width="4"/>
        </g>
        <rect x="530" y="544" width="32" height="10" rx="3" fill="#FAF7F2" stroke-width="4"/>
        <line x1="546" y1="522" x2="546" y2="544" stroke="#E9C46A" stroke-width="6"/>
      </g>

      <!-- GUEST 4: Eng. Lyra (Ochre Utility Engineering Jacket + Lanyard + Pocket Tools) -->
      <g class="guest-layer" data-guest="eng_lyra" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#D9822B" stroke-width="13"/>
        <path d="M 468 446 L 498 506 L 528 446 Z" fill="#2B2D42" stroke-width="6"/>
        <line x1="498" y1="506" x2="498" y2="718" stroke="#1E1E24" stroke-width="7"/>
        <path d="M 462 450 L 498 552 L 534 450" fill="none" stroke="#264653" stroke-width="7"/>
        <rect x="478" y="550" width="40" height="28" rx="5" fill="#FAF7F2" stroke-width="5"/>
        <rect x="524" y="586" width="46" height="44" rx="6" fill="#C46E1E" stroke-width="5.5"/>
        <line x1="540" y1="564" x2="540" y2="586" stroke="#DCE3EE" stroke-width="7"/>
        <line x1="556" y1="568" x2="556" y2="586" stroke="#E9C46A" stroke-width="6"/>
      </g>

      <!-- GUEST 5: Sam (Classic Curious Friend — clean casual tee) -->
      <g class="guest-layer" data-guest="friend" style="display:none">
        <path d="M 460 448 Q 498 476 536 448" fill="none" stroke="#1E1E24" stroke-width="7" stroke-linecap="round"/>
      </g>

      <!-- GUEST 6: A.R.I.A. (Cosmic AI Hologram — glowing cyan circuit torso) -->
      <g class="guest-layer" data-guest="aria_ai" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="rgba(76,201,240,0.28)" stroke="#00B4D8" stroke-width="11"/>
        <polygon points="498,504 532,554 498,604 464,554" fill="rgba(76,201,240,0.45)" stroke="#0077B6" stroke-width="6"/>
        <circle cx="498" cy="554" r="12" fill="#90E0EF" stroke="#0077B6" stroke-width="4"/>
        <path d="M 464 554 L 424 554 L 414 596 M 532 554 L 572 554 L 582 596 M 498 604 L 498 674"
              fill="none" stroke="#00B4D8" stroke-width="5"/>
        <circle cx="414" cy="596" r="6" fill="#4CC9F0"/>
        <circle cx="582" cy="596" r="6" fill="#4CC9F0"/>
        <circle cx="498" cy="674" r="6" fill="#4CC9F0"/>
      </g>

      <!-- GUEST 7: Pulse (Radio & SETI Analyst — clean cartoon torso) -->
      <g class="guest-layer" data-guest="dj_pulse" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#FAF7F2" stroke-width="13"/>
        <path d="M 464 448 Q 498 474 532 448" fill="none" stroke="#4DA8B4" stroke-width="7"/>
      </g>

      <!-- GUEST 8: Dr. Nightshift (Tired Observatory Astronomer — maroon crooked tie; coffee mug attached to moving hand!) -->
      <g class="guest-layer" data-guest="dr_nightshift" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#FAF7F2" stroke-width="13"/>
        <!-- Crooked maroon tie -->
        <polygon points="484,454 512,454 506,478 490,478" fill="#8B3A4E" stroke-width="6"/>
        <polygon points="490,478 506,478 514,578 496,604 478,578" fill="#8B3A4E" stroke-width="6.5"/>
      </g>

      <!-- GUEST 9: Leo Viz (Cosmic Illustrator — clean artist torso; paintbrush attached to moving hand!) -->
      <g class="guest-layer" data-guest="leo_viz" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#FAF7F2" stroke-width="13"/>
      </g>

      <!-- GUEST 10: Max Thrust (Extreme Physics Challenger — athletic clean torso) -->
      <g class="guest-layer" data-guest="max_thrust" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#FAF7F2" stroke-width="13"/>
      </g>

      <!-- GUEST 11: Quanta (Theoretical Physics Nerd — clean torso + open sage-green textbook) -->
      <g class="guest-layer" data-guest="quanta" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
        <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
              fill="#FAF7F2" stroke-width="13"/>
        <!-- Open Sage-Green Physics Textbook held in front -->
        <g transform="translate(498, 594)">
          <path d="M -78 -36 L -2 -20 L 78 -36 L 68 48 L -2 62 L -68 48 Z" fill="#7FA67E" stroke="#1E1E24" stroke-width="7"/>
          <path d="M -68 -26 L -2 -14 L -2 50 L -60 38 Z" fill="#FAF7F2" stroke="#1E1E24" stroke-width="5"/>
          <path d="M 68 -26 L 2 -14 L 2 50 L 60 38 Z" fill="#FAF7F2" stroke="#1E1E24" stroke-width="5"/>
          <line x1="-54" y1="-6" x2="-14" y2="2" stroke="#64748B" stroke-width="3.5"/>
          <line x1="-52" y1="10" x2="-14" y2="18" stroke="#64748B" stroke-width="3.5"/>
          <line x1="-50" y1="26" x2="-16" y2="34" stroke="#64748B" stroke-width="3.5"/>
          <line x1="54" y1="-6" x2="14" y2="2" stroke="#64748B" stroke-width="3.5"/>
          <line x1="52" y1="10" x2="14" y2="18" stroke="#64748B" stroke-width="3.5"/>
          <line x1="50" y1="26" x2="16" y2="34" stroke="#64748B" stroke-width="3.5"/>
        </g>
      </g>
    </g>

    <g id="friend_arm_right_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="friend_arm_right" d="M 576 452 Q 674 535 612 624" fill="none"/>
      <g id="friend_hand_right" transform="translate(612, 624)"></g>
    </g>

    <g id="friend_head_group" transform="rotate(0 492 454)">
      <!-- Back Hair / Halo Layers (behind face ellipse) -->
      <g id="friend_hair_back">
        <g class="guest-layer" data-guest="dr_nova" stroke="#1E1E24" stroke-width="11" stroke-linejoin="round">
          <circle cx="584" cy="148" r="56" fill="#3A2A24"/>
          <path d="M 326 300 C 314 196 382 126 492 128 C 606 130 668 198 658 312 C 646 376 618 410 590 426 L 392 424 C 354 402 332 362 326 300 Z"
                fill="#3A2A24"/>
        </g>
        <g class="guest-layer" data-guest="prof_orion" stroke="#1E1E24" stroke-width="10" stroke-linejoin="round" style="display:none">
          <path d="M 332 288 C 282 260 284 198 332 190 C 316 144 374 114 422 142 C 458 106 534 106 568 142 C 618 116 672 148 652 196 C 698 206 694 268 648 292 Z"
                fill="#E5E5EA"/>
        </g>
        <g class="guest-layer" data-guest="eng_lyra" stroke="#1E1E24" stroke-width="10" stroke-linejoin="round" style="display:none">
          <path d="M 624 218 C 700 184 736 254 708 340 C 682 316 654 300 634 294 Z" fill="#5C3A21"/>
          <circle cx="634" cy="232" r="16" fill="#E76F51" stroke-width="6"/>
        </g>
        <g class="guest-layer" data-guest="aria_ai" style="display:none">
          <ellipse cx="492" cy="116" rx="112" ry="22" fill="none" stroke="#4CC9F0" stroke-width="7"/>
          <circle cx="604" cy="116" r="8" fill="#90E0EF"/>
        </g>
        <!-- Pulse: Over-ear headphones arch behind hair -->
        <g class="guest-layer" data-guest="dj_pulse" stroke="#1E1E24" stroke-linejoin="round" style="display:none">
          <path d="M 326 276 C 320 144 406 110 492 110 C 578 110 664 144 658 276" fill="none" stroke="#4DA8B4" stroke-width="24" stroke-linecap="round"/>
          <path d="M 326 276 C 320 144 406 110 492 110 C 578 110 664 144 658 276" fill="none" stroke="#1E1E24" stroke-width="28" stroke-linecap="round" opacity="0.25"/>
          <path d="M 326 276 C 320 144 406 110 492 110 C 578 110 664 144 658 276" fill="none" stroke="#4DA8B4" stroke-width="18" stroke-linecap="round"/>
        </g>
        <!-- Max Thrust: Headband fluttering tails behind head -->
        <g class="guest-layer" data-guest="max_thrust" stroke="#1E1E24" stroke-width="8" stroke-linejoin="round" style="display:none">
          <path d="M 638 206 L 708 188 L 696 220 L 640 226 Z" fill="#C94A4A"/>
          <path d="M 642 222 L 716 238 L 698 262 L 638 238 Z" fill="#A93838"/>
        </g>
        <!-- Quanta: Fluffy curly hair cloud behind head -->
        <g class="guest-layer" data-guest="quanta" stroke="#1E1E24" stroke-width="9" stroke-linejoin="round" fill="#FAF7F2" style="display:none">
          <circle cx="348" cy="230" r="38"/>
          <circle cx="366" cy="176" r="42"/>
          <circle cx="422" cy="144" r="44"/>
          <circle cx="492" cy="134" r="46"/>
          <circle cx="562" cy="146" r="44"/>
          <circle cx="618" cy="182" r="42"/>
          <circle cx="638" cy="236" r="38"/>
          <circle cx="336" cy="276" r="30"/>
          <circle cx="648" cy="280" r="30"/>
        </g>
      </g>

      <g id="friend_head_base">
        <!-- Cartoon Ears for Guests (auto-hidden for headphone/hologram guests) -->
        <g id="friend_ears" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
          <ellipse cx="332" cy="308" rx="22" ry="30" fill="#FAF7F2" stroke-width="10"/>
          <path d="M 336 296 Q 324 308 336 320" fill="none" stroke-width="5.5"/>
          <ellipse cx="652" cy="308" rx="22" ry="30" fill="#FAF7F2" stroke-width="10"/>
          <path d="M 648 296 Q 660 308 648 320" fill="none" stroke-width="5.5"/>
        </g>
        <ellipse id="friend_face_ellipse" cx="492" cy="300" rx="162" ry="156" fill="#FAF7F2" stroke="#1E1E24" stroke-width="13"/>
        <!-- Cosmic Rim Lighting & Depth Shading on Guest Face -->
        <g id="friend_head_rim" style="display:none" pointer-events="none">
          <path d="M 352 240 A 152 146 0 0 0 416 426" fill="none" stroke="#FBBF24" stroke-width="10" stroke-linecap="round" opacity="0.52"/>
          <path d="M 412 432 A 150 144 0 0 0 634 344" fill="none" stroke="rgba(15,23,42,0.14)" stroke-width="16" stroke-linecap="round"/>
        </g>
        <ellipse cx="378" cy="345" rx="20" ry="11" fill="rgba(235,130,120,0.22)"/>
        <ellipse cx="556" cy="348" rx="22" ry="12" fill="rgba(235,130,120,0.22)"/>

        <!-- Dr. Nova front bangs -->
        <g class="guest-layer" data-guest="dr_nova" stroke="#1E1E24" stroke-width="10" stroke-linecap="round" stroke-linejoin="round">
          <path d="M 334 266 C 350 184 422 142 500 144 C 578 146 642 188 652 266 C 618 220 568 192 508 194 C 446 196 382 224 334 266 Z"
                fill="#3A2A24"/>
        </g>
        <!-- Commander Marcus short crew-cut + comms earpiece -->
        <g class="guest-layer" data-guest="commander" stroke="#1E1E24" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 346 238 C 362 152 442 128 518 134 C 588 140 636 178 642 234 C 606 196 544 184 476 188 C 414 192 372 212 346 238 Z"
                fill="#3D342E"/>
          <rect x="642" y="286" width="22" height="46" rx="10" fill="#264653" stroke-width="6"/>
          <path d="M 650 326 Q 630 378 552 384" fill="none" stroke="#264653" stroke-width="6"/>
          <circle cx="548" cy="384" r="7" fill="#E76F51" stroke-width="4"/>
        </g>
        <!-- Prof. Orion front silver wisps & neat mustache -->
        <g class="guest-layer" data-guest="prof_orion" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 346 244 Q 418 164 494 176 Q 570 164 638 240" fill="none" stroke-width="10"/>
          <path d="M 426 352 Q 452 332 474 348 Q 496 332 522 352 Q 496 364 474 356 Q 452 364 426 352 Z"
                fill="#E5E5EA" stroke-width="6"/>
        </g>
        <!-- Eng. Lyra front bangs + forehead safety goggles -->
        <g class="guest-layer" data-guest="eng_lyra" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 340 256 C 356 176 426 138 504 142 C 582 146 640 186 646 254 C 602 214 548 194 490 202 C 430 210 374 226 340 256 Z"
                fill="#5C3A21" stroke-width="10"/>
          <path d="M 340 226 Q 492 204 644 226" fill="none" stroke="#264653" stroke-width="11"/>
          <rect x="382" y="182" width="84" height="52" rx="18" fill="#8ECAE6" stroke-width="7"/>
          <rect x="492" y="182" width="84" height="52" rx="18" fill="#8ECAE6" stroke-width="7"/>
          <line x1="466" y1="208" x2="492" y2="208" stroke-width="7"/>
          <line x1="398" y1="196" x2="416" y2="212" stroke="#FFFFFF" stroke-width="4.5"/>
          <line x1="508" y1="196" x2="526" y2="212" stroke="#FFFFFF" stroke-width="4.5"/>
        </g>
        <!-- Sam (Classic Curious Friend spiky tuft) -->
        <g class="guest-layer" data-guest="friend" fill="none" stroke="#1E1E24" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 448 180 C 370 164 352 130 436 146"/>
          <path d="M 494 166 C 436 126 432 98 482 122 C 518 138 552 155 572 178"/>
          <path d="M 588 134 L 596 184"/>
          <path d="M 596 184 L 630 174"/>
        </g>
        <!-- A.R.I.A. sleek digital hologram headset nodes & scanlines -->
        <g class="guest-layer" data-guest="aria_ai" style="display:none">
          <rect x="318" y="274" width="22" height="56" rx="10" fill="#4CC9F0" stroke="#0077B6" stroke-width="6"/>
          <rect x="644" y="274" width="22" height="56" rx="10" fill="#4CC9F0" stroke="#0077B6" stroke-width="6"/>
          <path d="M 380 212 Q 492 184 604 212" fill="none" stroke="#00B4D8" stroke-width="6" stroke-dasharray="12 8"/>
        </g>
        <!-- Pulse: Swooshy light hair tufts + big teal over-ear headphone cups -->
        <g class="guest-layer" data-guest="dj_pulse" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 358 220 C 378 158 446 132 518 148 C 560 124 612 134 624 176 C 600 184 580 198 566 212 C 534 188 474 184 428 206 C 398 198 378 208 358 220 Z"
                fill="#FAF7F2" stroke-width="10"/>
          <!-- Left headphone cup -->
          <ellipse cx="326" cy="296" rx="28" ry="52" fill="#4DA8B4" stroke-width="9"/>
          <ellipse cx="322" cy="296" rx="12" ry="30" fill="#3B8B96" stroke-width="5"/>
          <!-- Right headphone cup -->
          <ellipse cx="658" cy="296" rx="28" ry="52" fill="#4DA8B4" stroke-width="9"/>
          <ellipse cx="662" cy="296" rx="12" ry="30" fill="#3B8B96" stroke-width="5"/>
        </g>
        <!-- Dr. Nightshift: Messy unruly wispy hair (visible on dark & light backgrounds) + tired forehead creases -->
        <g class="guest-layer" data-guest="dr_nightshift" fill="none" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 340 248 Q 312 206 346 184 M 368 206 Q 344 146 392 146 M 416 172 Q 422 118 462 146 M 484 156 Q 508 106 534 152 M 552 162 Q 594 114 606 164 M 618 198 Q 664 168 656 222" stroke="#94A3B8" stroke-width="11"/>
          <path d="M 340 248 Q 312 206 346 184 M 368 206 Q 344 146 392 146 M 416 172 Q 422 118 462 146 M 484 156 Q 508 106 534 152 M 552 162 Q 594 114 606 164 M 618 198 Q 664 168 656 222" stroke="#1E1E24" stroke-width="6.5"/>
          <path d="M 334 276 Q 308 260 326 236 M 646 266 Q 674 244 654 226" stroke="#94A3B8" stroke-width="9"/>
          <path d="M 334 276 Q 308 260 326 236 M 646 266 Q 674 244 654 226" stroke="#1E1E24" stroke-width="5.5"/>
          <path d="M 442 222 Q 492 214 542 222 M 456 238 Q 492 232 528 238" stroke="#1E1E24" stroke-width="4.5" opacity="0.65"/>
        </g>
        <!-- Leo Viz: Warm mustard-gold French beret tilted jauntily on head -->
        <g class="guest-layer" data-guest="leo_viz" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <!-- Little beret stem -->
          <path d="M 426 122 C 420 96 446 92 454 116 Z" fill="#D9A752" stroke-width="8"/>
          <!-- Main beret dome -->
          <path d="M 314 238 C 304 168 386 104 494 110 C 588 116 638 158 632 204 C 586 178 486 176 382 224 C 350 238 326 248 314 238 Z"
                fill="#D9A752" stroke-width="10"/>
          <!-- Beret lower rim band -->
          <path d="M 332 236 C 414 190 540 176 626 206" fill="none" stroke="#1E1E24" stroke-width="9"/>
          <path d="M 358 174 C 418 138 502 130 568 148" fill="none" stroke="#F0C97A" stroke-width="6" opacity="0.7"/>
        </g>
        <!-- Max Thrust: Spiky upright hair + bold crimson headband -->
        <g class="guest-layer" data-guest="max_thrust" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <!-- Spiky hair burst above headband -->
          <path d="M 350 202 L 336 146 L 392 162 L 418 102 L 474 146 L 522 104 L 552 152 L 614 128 L 604 176 L 642 198 Z"
                fill="#FAF7F2" stroke-width="10"/>
          <!-- Crimson red headband across forehead -->
          <path d="M 336 226 Q 492 184 648 226 L 644 258 Q 492 216 340 258 Z"
                fill="#C94A4A" stroke-width="9"/>
          <path d="M 366 232 Q 492 200 618 232" fill="none" stroke="#E57373" stroke-width="5" opacity="0.65"/>
        </g>
        <!-- Quanta: Front curly bangs loops -->
        <g class="guest-layer" data-guest="quanta" fill="#FAF7F2" stroke="#1E1E24" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M 354 226 C 344 194 388 180 404 206 C 416 176 466 174 476 202 C 492 172 544 176 552 206 C 574 182 622 194 618 228"/>
          <path d="M 382 188 Q 402 164 426 184 M 456 178 Q 486 154 514 178 M 542 186 Q 570 166 592 190" fill="none" stroke-width="6"/>
        </g>
      </g>

      <g id="friend_eyes"></g>
      <g id="friend_brows" fill="none" stroke="#1E1E24" stroke-width="10" stroke-linecap="round"></g>

      <!-- Optional Guest Eyewear (drawn ABOVE eyes) -->
      <g id="friend_glasses">
        <g class="guest-layer" data-guest="dr_nova" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">
          <rect x="336" y="266" width="94" height="68" rx="22"/>
          <rect x="466" y="268" width="94" height="68" rx="22"/>
          <path d="M 430 296 Q 448 286 466 296"/>
          <path d="M 560 294 L 642 288"/>
        </g>
        <g class="guest-layer" data-guest="prof_orion" fill="none" stroke="#1E1E24" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <circle cx="382" cy="302" r="46"/>
          <circle cx="512" cy="305" r="46"/>
          <path d="M 428 302 Q 447 290 466 303"/>
          <path d="M 558 303 L 646 296"/>
        </g>
        <!-- Dr. Nightshift: Tired under-eye bags & heavy upper lids -->
        <g class="guest-layer" data-guest="dr_nightshift" fill="none" stroke="#1E1E24" stroke-linecap="round" style="display:none">
          <path d="M 358 334 Q 388 348 418 332" stroke-width="6" opacity="0.65"/>
          <path d="M 476 336 Q 506 350 536 334" stroke-width="6" opacity="0.65"/>
          <path d="M 356 286 Q 388 294 420 286" stroke-width="6.5" opacity="0.75"/>
          <path d="M 474 288 Q 506 296 538 288" stroke-width="6.5" opacity="0.75"/>
        </g>
        <!-- Quanta: Chunky rectangular nerd glasses -->
        <g class="guest-layer" data-guest="quanta" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <rect x="334" y="262" width="100" height="76" rx="14" fill="rgba(255,255,255,0.18)"/>
          <rect x="462" y="264" width="100" height="76" rx="14" fill="rgba(255,255,255,0.18)"/>
          <line x1="434" y1="298" x2="462" y2="298"/>
          <line x1="562" y1="294" x2="646" y2="288"/>
        </g>
      </g>

      <g id="friend_mouth"></g>
      <g id="friend_accents"></g>
    </g>

    <g id="friend_arm_front_overlay" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"></g>
  </g>
"""

PUPPET_JS_ENGINE = r"""
// ---- DOM caches: stage elements are static, look them up once per page ----
const _elCache = {};
function el(id) { return _elCache[id] || (_elCache[id] = document.getElementById(id)); }
const _htmlCache = {};
function setHTML(elm, key, html) {
  if (!elm) return;
  if (_htmlCache[key] !== html) { _htmlCache[key] = html; elm.innerHTML = html; }
}
let _guestLayers = null;
const _starCache = {};
function renderHandSVG(style) {
  // Properly proportioned cartoon hands anchored cleanly to the wrist
  if (style === "point_up") {
    return `
      <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
        <rect x="-15" y="-12" width="30" height="28" rx="12"/>
        <!-- Distinct index finger pointing up -->
        <rect x="-12" y="-42" width="12" height="34" rx="6"/>
        <!-- Curled tucked fingers -->
        <ellipse cx="5" cy="-4" rx="7" ry="9"/>
        <ellipse cx="13" cy="2" rx="6" ry="8"/>
        <!-- Thumb -->
        <ellipse cx="-16" cy="2" rx="9" ry="6" transform="rotate(-20 -16 2)"/>
      </g>
    `;
  }
  if (style === "point_right") {
    return `
      <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
        <rect x="-14" y="-14" width="28" height="28" rx="12"/>
        <!-- Distinct index finger pointing right -->
        <rect x="6" y="-13" width="36" height="12" rx="6"/>
        <!-- Curled tucked fingers -->
        <ellipse cx="10" cy="4" rx="8" ry="6"/>
        <ellipse cx="6" cy="11" rx="7" ry="5"/>
        <!-- Thumb -->
        <ellipse cx="2" cy="-16" rx="10" ry="6" transform="rotate(-15 2 -16)"/>
      </g>
    `;
  }
  if (style === "point_left") {
    return `
      <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
        <rect x="-14" y="-14" width="28" height="28" rx="12"/>
        <!-- Distinct index finger pointing left -->
        <rect x="-42" y="-13" width="36" height="12" rx="6"/>
        <!-- Curled tucked fingers -->
        <ellipse cx="-10" cy="4" rx="8" ry="6"/>
        <ellipse cx="-6" cy="11" rx="7" ry="5"/>
        <!-- Thumb -->
        <ellipse cx="-2" cy="-16" rx="10" ry="6" transform="rotate(15 -2 -16)"/>
      </g>
    `;
  }
  if (style === "fist") {
    return `
      <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
        <rect x="-18" y="-16" width="36" height="32" rx="13"/>
        <path d="M -8 -14 L -8 2 M 0 -15 L 0 3 M 8 -14 L 8 2" fill="none" stroke-width="5"/>
        <path d="M -16 4 Q -2 12 10 4" fill="none" stroke-width="6"/>
      </g>
    `;
  }
  if (style === "wave" || style === "open") {
    return `
      <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
        <ellipse cx="0" cy="4" rx="18" ry="15"/>
        <!-- Clean thumb + curved fingers -->
        <rect x="-16" y="-24" width="10" height="24" rx="5" transform="rotate(-14 -11 -12)"/>
        <rect x="-4" y="-28" width="10" height="26" rx="5"/>
        <rect x="8" y="-23" width="10" height="23" rx="5" transform="rotate(14 13 -12)"/>
        <ellipse cx="-20" cy="2" rx="11" ry="6.5" transform="rotate(-25 -20 2)"/>
      </g>
    `;
  }
  if (style === "palm_flat") {
    return `<ellipse cx="0" cy="0" rx="22" ry="16" transform="rotate(-14)" fill="#FAF7F2" stroke="#1E1E24" stroke-width="6.5"/>`;
  }
  // relaxed_hand (soft curved mitten/hand silhouette)
  return `
    <g stroke="#1E1E24" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round" fill="#FAF7F2">
      <ellipse cx="0" cy="10" rx="14" ry="18"/>
      <ellipse cx="11" cy="5" rx="7" ry="10" transform="rotate(-25 11 5)"/>
    </g>
  `;
}

function renderEyesBrowsAccents(role, emotion, blinking, gazeX = 0, gazeY = 0, t = 0) {
  const isDoc = role === "doc";
  const lx = isDoc ? 478 : 382, ly = isDoc ? 302 : 302;
  const rx = isDoc ? 598 : 512, ry = isDoc ? 295 : 305;
  const gx = Math.max(-7, Math.min(7, gazeX || 0));
  const gy = Math.max(-6, Math.min(6, gazeY || 0));

  let eyes = "", brows = "", accents = "";

  // Helper for clearly OPEN, expressive eyes with dynamic eye-gaze tracking
  const openEyes = (pupilDy = 0, rScale = 1.0) => `
    <ellipse cx="${lx}" cy="${ly}" rx="${18*rScale}" ry="${22*rScale}" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
    <ellipse cx="${lx+gx}" cy="${ly+gy+pupilDy}" rx="${8*rScale}" ry="${11*rScale}" fill="#1E1E24"/>
    <circle cx="${lx+gx+3}" cy="${ly+gy+pupilDy-4}" r="3.2" fill="#FFFFFF"/>
    <ellipse cx="${rx}" cy="${ry}" rx="${18*rScale}" ry="${22*rScale}" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
    <ellipse cx="${rx+gx}" cy="${ry+gy+pupilDy}" rx="${8*rScale}" ry="${11*rScale}" fill="#1E1E24"/>
    <circle cx="${rx+gx+3}" cy="${ry+gy+pupilDy-4}" r="3.2" fill="#FFFFFF"/>
  `;

  // 4-point star helper for cosmic awe/amazed eyes & sparkles
  const star4 = (cx, cy, r, fill = "#FFE66D", stroke = "#1E1E24", sw = 2.5) =>
    `<path d="M ${cx} ${cy-r} Q ${cx} ${cy} ${cx+r} ${cy} Q ${cx} ${cy} ${cx} ${cy+r} Q ${cx} ${cy} ${cx-r} ${cy} Q ${cx} ${cy} ${cx} ${cy-r} Z" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round"/>`;

  if (blinking) {
    // Brief ~120ms natural blink
    eyes = `
      <path d="M ${lx-16} ${ly+2} Q ${lx} ${ly+9} ${lx+16} ${ly+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
      <path d="M ${rx-16} ${ry+2} Q ${rx} ${ry+9} ${rx+16} ${ry+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
    `;
    brows = `
      <path d="M ${lx-18} ${ly-32} Q ${lx} ${ly-38} ${lx+18} ${ly-32}"/>
      <path d="M ${rx-18} ${ry-32} Q ${rx} ${ry-38} ${rx+18} ${ry-32}"/>
    `;
  } else if (emotion === "amazed") {
    // Oversized glistening starry eyes + floating twinkling wonder sparkles!
    const spPulse = 0.85 + 0.20 * Math.sin(t * 5.0);
    eyes = `
      <ellipse cx="${lx}" cy="${ly}" rx="22" ry="25" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
      <ellipse cx="${lx+gx*0.6}" cy="${ly+gy*0.6}" rx="11.5" ry="13.5" fill="#1E1E24"/>
      ${star4(lx+gx*0.6, ly+gy*0.6-1, 9.0, "#FFE66D", "none", 0)}
      <circle cx="${lx+gx*0.6+5.5}" cy="${ly+gy*0.6+5.5}" r="2.8" fill="#FFFFFF"/>
      <ellipse cx="${rx}" cy="${ry}" rx="22" ry="25" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
      <ellipse cx="${rx+gx*0.6}" cy="${ry+gy*0.6}" rx="11.5" ry="13.5" fill="#1E1E24"/>
      ${star4(rx+gx*0.6, ry+gy*0.6-1, 9.0, "#FFE66D", "none", 0)}
      <circle cx="${rx+gx*0.6+5.5}" cy="${ry+gy*0.6+5.5}" r="2.8" fill="#FFFFFF"/>
    `;
    brows = `
      <path d="M ${lx-20} ${ly-36} Q ${lx} ${ly-48} ${lx+20} ${ly-36}"/>
      <path d="M ${rx-20} ${ry-36} Q ${rx} ${ry-48} ${rx+20} ${ry-36}"/>
    `;
    const ax1 = isDoc ? 658 : 322;
    const ax2 = isDoc ? 335 : 655;
    accents = `
      ${star4(ax1, 188 + Math.sin(t*3.5)*4, 20*spPulse, "#FFE66D", "#1E1E24", 3.5)}
      ${star4(ax1 - (isDoc ? -24 : 24), 232 - Math.sin(t*3.5)*3, 12*spPulse, "#4CC9F0", "#1E1E24", 2.8)}
      ${star4(ax2, 198 - Math.sin(t*3.2)*4, 15*spPulse, "#FFE66D", "#1E1E24", 3.2)}
    `;
  } else if (emotion === "excited") {
    eyes = openEyes(-1, 1.08);
    brows = `
      <path d="M ${lx-20} ${ly-34} Q ${lx} ${ly-46} ${lx+20} ${ly-34}"/>
      <path d="M ${rx-20} ${ry-34} Q ${rx} ${ry-46} ${rx+20} ${ry-34}"/>
    `;
    const ex = isDoc ? 654 : 330;
    const dy = Math.sin(t * 5.0) * 3;
    accents = `<g stroke="#FFE66D" stroke-width="7" stroke-linecap="round">
      <line x1="${ex}" y1="${178+dy}" x2="${ex + (isDoc ? 20 : -20)}" y2="${158+dy}"/>
      <line x1="${ex + (isDoc ? 14 : -14)}" y1="${202+dy}" x2="${ex + (isDoc ? 36 : -36)}" y2="${196+dy}"/>
    </g>`;
  } else if (emotion === "laughing") {
    eyes = `
      <path d="M ${lx-19} ${ly+4} Q ${lx} ${ly-18} ${lx+19} ${ly+4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>
      <path d="M ${rx-19} ${ry+4} Q ${rx} ${ry-18} ${rx+19} ${ry+4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>
    `;
    brows = `
      <path d="M ${lx-19} ${ly-30} Q ${lx} ${ly-42} ${lx+19} ${ly-30}"/>
      <path d="M ${rx-19} ${ry-30} Q ${rx} ${ry-42} ${rx+19} ${ry-30}"/>
    `;
    const tBob = Math.sin(t * 6.0) * 2;
    accents = `
      <path d="M ${lx-30} ${ly+8+tBob} Q ${lx-42} ${ly+22+tBob} ${lx-33} ${ly+29+tBob} Q ${lx-22} ${ly+24+tBob} ${lx-30} ${ly+8+tBob} Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="3.2"/>
      <path d="M ${rx+30} ${ry+8-tBob} Q ${rx+42} ${ry+22-tBob} ${rx+33} ${ry+29-tBob} Q ${rx+22} ${ry+24-tBob} ${rx+30} ${ry+8-tBob} Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="3.2"/>
    `;
  } else if (emotion === "facepalm") {
    eyes = `
      <path d="M ${lx-16} ${ly+2} Q ${lx} ${ly+8} ${lx+16} ${ly+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
      <path d="M ${rx-16} ${ry+2} Q ${rx} ${ry+8} ${rx+16} ${ry+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
    `;
    brows = `<path d="M ${lx-18} ${ly-26} Q ${lx} ${ly-22} ${lx+18} ${ly-20}"/><path d="M ${rx-18} ${ry-20} Q ${rx} ${ry-22} ${rx+18} ${ry-26}"/>`;
    const sx = isDoc ? 348 : 652;
    accents = `<path d="M ${sx} 205 Q ${sx-13} 232 ${sx} 240 Q ${sx+13} 232 ${sx} 205 Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="4.5"/>`;
  } else if (emotion === "shocked") {
    eyes = `
      <circle cx="${lx}" cy="${ly}" r="24" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7.5"/>
      <circle cx="${lx+gx*0.4}" cy="${ly+gy*0.4}" r="6" fill="#1E1E24"/>
      <circle cx="${rx}" cy="${ry}" r="24" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7.5"/>
      <circle cx="${rx+gx*0.4}" cy="${ry+gy*0.4}" r="6" fill="#1E1E24"/>
    `;
    brows = `
      <path d="M ${lx-21} ${ly-38} Q ${lx} ${ly-52} ${lx+21} ${ly-38}"/>
      <path d="M ${rx-21} ${ry-38} Q ${rx} ${ry-52} ${rx+21} ${ry-38}"/>
    `;
    const sx = isDoc ? 345 : 655;
    const bx = isDoc ? 660 : 326;
    accents = `
      <path d="M ${sx} 195 Q ${sx-15} 226 ${sx} 236 Q ${sx+15} 226 ${sx} 195 Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="4.5"/>
      <g stroke="#E63946" stroke-width="7" stroke-linecap="round">
        <line x1="${bx}" y1="168" x2="${bx + (isDoc ? 24 : -24)}" y2="146"/>
        <line x1="${bx + (isDoc ? 10 : -10)}" y1="200" x2="${bx + (isDoc ? 38 : -38)}" y2="196"/>
      </g>
    `;
  } else if (emotion === "angry") {
    eyes = openEyes(2, 0.95);
    brows = `<path d="M ${lx-20} ${ly-32} L ${lx+20} ${ly-20}" stroke-width="9.5"/><path d="M ${rx-20} ${ry-20} L ${rx+20} ${ry-32}" stroke-width="9.5"/>`;
    const ax = isDoc ? 625 : 355;
    accents = `<g stroke="#E63946" stroke-width="7.5" stroke-linecap="round" fill="none">
      <path d="M ${ax-14} 175 Q ${ax-4} 185 ${ax-14} 195"/><path d="M ${ax+14} 175 Q ${ax+4} 185 ${ax+14} 195"/>
      <path d="M ${ax-10} 166 Q ${ax} 176 ${ax+10} 166"/><path d="M ${ax-10} 204 Q ${ax} 194 ${ax+10} 204"/>
    </g>`;
  } else if (emotion === "confused") {
    eyes = openEyes(-3, 1.0);
    // Clean, natural questioning brows (one gently arched higher, one relaxed — NEVER inverted!)
    brows = `
      <path d="M ${lx-18} ${ly-34} Q ${lx} ${ly-46} ${lx+18} ${ly-34}"/>
      <path d="M ${rx-18} ${ry-28} Q ${rx} ${ry-34} ${rx+18} ${ry-28}"/>
    `;
    const qx = isDoc ? 655 : 315;
    const qBob = Math.sin(t * 3.2) * 5;
    accents = `<text x="${qx}" y="${(200 + qBob).toFixed(1)}" font-family="Comic Sans MS, Arial" font-size="76" font-weight="900" fill="#4CC9F0" stroke="#1E1E24" stroke-width="3">?</text>`;
  } else if (emotion === "sarcastic" || emotion === "skeptical") {
    eyes = openEyes(2, 0.95);
    brows = `
      <path d="M ${lx-18} ${ly-36} Q ${lx} ${ly-48} ${lx+18} ${ly-36}"/>
      <path d="M ${rx-18} ${ry-28} Q ${rx} ${ry-32} ${rx+18} ${ry-28}"/>
    `;
  } else {
    // neutral, playful -> ALWAYS cleanly arched and well-proportioned above the eyes!
    eyes = openEyes(0, 1.0);
    if (emotion === "playful") {
      brows = `
        <path d="M ${lx-19} ${ly-33} Q ${lx} ${ly-44} ${lx+19} ${ly-33}"/>
        <path d="M ${rx-19} ${ry-33} Q ${rx} ${ry-44} ${rx+19} ${ry-33}"/>
      `;
    } else {
      brows = `
        <path d="M ${lx-18} ${ly-30} Q ${lx} ${ly-37} ${lx+18} ${ly-30}"/>
        <path d="M ${rx-18} ${ry-30} Q ${rx} ${ry-37} ${rx+18} ${ry-30}"/>
      `;
    }
  }
  return { eyes, brows, accents };
}

function renderMouth(role, shape, emotion) {
  const isDoc = role === "doc";
  const mx = isDoc ? 528 : 474;
  const my = isDoc ? 378 : 376;
  const happy = (emotion === "laughing" || emotion === "playful" || emotion === "excited");

  if (shape === "closed") {
    if (emotion === "shocked") return `<ellipse cx="${mx}" cy="${my+4}" rx="20" ry="24" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>`;
    if (emotion === "amazed") return `<ellipse cx="${mx}" cy="${my+4}" rx="18" ry="18" fill="#28282E" stroke="#1E1E24" stroke-width="9"/><path d="M ${mx-10} ${my+14} Q ${mx} ${my+6} ${mx+10} ${my+14} Z" fill="#C97A7A"/>`;
    if (emotion === "laughing") return `<path d="M ${mx-38} ${my-10} Q ${mx} ${my+34} ${mx+38} ${my-10} Z" fill="#28282E" stroke="#1E1E24" stroke-width="9" stroke-linejoin="round"/><path d="M ${mx-22} ${my+14} Q ${mx} ${my+2} ${mx+22} ${my+14} Z" fill="#E07A7A"/>`;
    if (emotion === "angry") return `<path d="M ${mx-28} ${my+10} Q ${mx} ${my-12} ${mx+28} ${my+10}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
    if (happy) return `<path d="M ${mx-36} ${my-6} Q ${mx} ${my+28} ${mx+36} ${my-6}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
    if (emotion === "sarcastic" || !isDoc) {
      return `<path d="M ${mx-38} ${my+6} Q ${mx+10} ${my+12} ${mx+36} ${my-12}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>
              <path d="M ${mx+30} ${my-16} Q ${mx+40} ${my-12} ${mx+42} ${my-4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>`;
    }
    return `<path d="M ${mx-30} ${my-4} Q ${mx} ${my+16} ${mx+32} ${my-2}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
  }
  if (shape === "small_open") {
    return `<rect x="${mx-24}" y="${my-10}" width="48" height="24" rx="12" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <path d="M ${mx-14} ${my+11} Q ${mx} ${my+3} ${mx+14} ${my+11} Z" fill="#D97777"/>`;
  }
  if (shape === "wide_e") {
    const h = happy ? 34 : 26;
    return `<rect x="${mx-36}" y="${my-12}" width="72" height="${h}" rx="12" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <rect x="${mx-26}" y="${my-7}" width="52" height="8" rx="3" fill="#FAF7F2"/>
            <path d="M ${mx-18} ${my+h-15} Q ${mx} ${my+h-24} ${mx+18} ${my+h-15} Z" fill="#D97777"/>`;
  }
  if (shape === "wide_open" || shape === "open") {
    const ry = (emotion === "shocked" || emotion === "angry" || emotion === "laughing" || emotion === "excited") ? 30 : 24;
    return `<ellipse cx="${mx}" cy="${my+4}" rx="30" ry="${ry}" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <rect x="${mx-18}" y="${my-ry+7}" width="36" height="7" rx="3.5" fill="#FAF7F2"/>
            <path d="M ${mx-18} ${my+ry-4} Q ${mx} ${my+6} ${mx+18} ${my+ry-4} Z" fill="#E07A7A"/>`;
  }
  if (shape === "round_o") {
    return `<ellipse cx="${mx}" cy="${my+2}" rx="19" ry="22" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <path d="M ${mx-11} ${my+18} Q ${mx} ${my+10} ${mx+11} ${my+18} Z" fill="#D97777"/>`;
  }
  if (shape === "fv") {
    return `<rect x="${mx-26}" y="${my-10}" width="52" height="20" rx="9" fill="#FAF7F2" stroke="#1E1E24" stroke-width="9"/>
            <line x1="${mx-22}" y1="${my+3}" x2="${mx+22}" y2="${my+3}" stroke="#1E1E24" stroke-width="7" stroke-linecap="round"/>`;
  }
  return `<path d="M ${mx-30} ${my-4} Q ${mx} ${my+18} ${mx+32} ${my-2}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
}

function renderGuestHandProp(guestId) {
  if (guestId === "dr_nightshift") {
    return `
      <g transform="translate(10, -18)" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 46 14 C 66 14 66 44 46 44" fill="none" stroke-width="6.5"/>
        <rect x="0" y="2" width="48" height="54" rx="8" fill="#FAF7F2" stroke-width="6.5"/>
        <ellipse cx="24" cy="7" rx="20" ry="5.5" fill="#4A2E20" stroke-width="4"/>
        <path d="M 15 -9 Q 9 -22 17 -33 M 31 -11 Q 37 -24 29 -35" fill="none" stroke="#CBD5E1" stroke-width="4" opacity="0.85"/>
      </g>
    `;
  }
  if (guestId === "leo_viz") {
    return `
      <g transform="translate(8, -22) rotate(16)" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <path d="M -5 54 L -7 -26 L 7 -26 L 5 54 Z" fill="#C9A26B" stroke-width="5"/>
        <rect x="-7" y="-42" width="14" height="17" rx="2" fill="#CBD5E1" stroke-width="4.5"/>
        <path d="M -7 -42 C -9 -64 0 -80 4 -88 C 11 -68 10 -54 7 -42 Z" fill="#E9C46A" stroke-width="5"/>
      </g>
    `;
  }
  return "";
}

function setCharacterState(role, state) {
  const {
    headAngle = 0, breathScale = 1.0, emotion = "neutral", mouth = "closed", blinking = false,
    lArm, rArm, lStyle = "relaxed", rStyle = "relaxed", frontArm = false, showShadow = true,
    legSwing = 0, walkBob = 0,
    bodyY = 0, scaleX = 1.0, scaleY = 1.0, bodyLean = 0, gazeX = 0, gazeY = 0, t = 0, guestId = ""
  } = state;
  const pivotX = role === "doc" ? 490 : 492;
  const pivotY = role === "doc" ? 444 : 454;

  const sh = el(`${role}_shadow`);
  if (sh) sh.style.display = showShadow ? "inline" : "none";

  // Articulated walking legs
  const legL = el(`${role}_leg_l`);
  const legR = el(`${role}_leg_r`);
  const hipL = role === "doc" ? "424 714" : "428 724";
  const hipR = role === "doc" ? "558 714" : "568 724";
  if (legL) legL.setAttribute("transform", `rotate(${legSwing.toFixed(2)} ${hipL})`);
  if (legR) legR.setAttribute("transform", `rotate(${(-legSwing).toFixed(2)} ${hipR})`);

  // Grounded Whole-Body Squash & Stretch + Bounce + Lean (anchored at feet 495, 895)
  const root = el(`${role}_root`);
  if (root) {
    const totalY = walkBob + bodyY;
    root.setAttribute(
      "transform",
      `translate(495, ${(895 + totalY).toFixed(2)}) rotate(${bodyLean.toFixed(2)}) scale(${scaleX.toFixed(4)}, ${scaleY.toFixed(4)}) translate(-495, -895)`
    );
  }

  // Subtle chest breathing on torso (feet stay 100% planted)
  const torso = el(`${role}_torso`);
  if (torso) {
    torso.setAttribute("transform", `translate(0, ${((1 - breathScale) * 700).toFixed(2)}) scale(1, ${breathScale.toFixed(4)})`);
  }

  el(`${role}_head_group`).setAttribute("transform", `rotate(${headAngle.toFixed(2)} ${pivotX} ${pivotY})`);

  const eba = renderEyesBrowsAccents(role, emotion, blinking, gazeX, gazeY, t);
  setHTML(el(`${role}_eyes`), role + "_eyes", eba.eyes);
  setHTML(el(`${role}_brows`), role + "_brows", eba.brows);
  setHTML(el(`${role}_accents`), role + "_accents", eba.accents);
  setHTML(el(`${role}_mouth`), role + "_mouth", renderMouth(role, mouth, emotion));

  const lPath = `M ${lArm[0]} ${lArm[1]} Q ${lArm[2]} ${lArm[3]} ${lArm[4]} ${lArm[5]}`;
  const rPath = `M ${rArm[0]} ${rArm[1]} Q ${rArm[2]} ${rArm[3]} ${rArm[4]} ${rArm[5]}`;

  const overlay = el(`${role}_arm_front_overlay`);
  const lGroup = el(`${role}_arm_left_g`);
  const rGroup = el(`${role}_arm_right_g`);

  const rProp = role === "friend" ? renderGuestHandProp(guestId) : "";
  if (frontArm) {
    lGroup.style.display = "none";
    rGroup.style.display = "none";
    setHTML(overlay, role + "_overlay", `
      <path d="${lPath}" fill="none"/>
      <g transform="translate(${lArm[4].toFixed(1)}, ${lArm[5].toFixed(1)})">${renderHandSVG(lStyle)}</g>
      <path d="${rPath}" fill="none"/>
      <g transform="translate(${rArm[4].toFixed(1)}, ${rArm[5].toFixed(1)})">${rProp}${renderHandSVG(rStyle)}</g>
    `);
  } else {
    lGroup.style.display = "inline";
    rGroup.style.display = "inline";
    setHTML(overlay, role + "_overlay", "");
    el(`${role}_arm_left`).setAttribute("d", lPath);
    const hl = el(`${role}_hand_left`);
    hl.setAttribute("transform", `translate(${lArm[4].toFixed(1)}, ${lArm[5].toFixed(1)})`);
    setHTML(hl, role + "_hand_l", renderHandSVG(lStyle));

    el(`${role}_arm_right`).setAttribute("d", rPath);
    const hr = el(`${role}_hand_right`);
    hr.setAttribute("transform", `translate(${rArm[4].toFixed(1)}, ${rArm[5].toFixed(1)})`);
    setHTML(hr, role + "_hand_r", rProp + renderHandSVG(rStyle));
  }
}
"""


def build_stage_html(
    tea_bg_uri: str = "",
    wb_bg_uri: str = "",
    background: str | None = None,
    mode: str | None = None,
    theme: str = "cosmic",
) -> str:
    """Build the 1920x1080 AstroLab Studio HTML5 SVG stage with 5 astrophysics/astronomy backgrounds.

    When `background` (or `mode`, for its default) names a scene background,
    that scene's photo for `theme` ("cosmic" dark cinematic or "paper" warm
    hand-drawn; assets/backgrounds/<theme>_<name>.jpg) is embedded as a
    base64 data URI — only that one image, never all five. Callers that reuse
    one stage page across clips with different backgrounds
    (engine/renderer.py) instead inject each clip's photo at runtime via
    window.setBackgroundImage(uri, name, theme); the hand-drawn SVG rooms
    remain as the fallback whenever no matching photo is present.
    """
    # custom_sim_code is arbitrary JS from the storyboard: only execute it when
    # the operator explicitly opts in via ASTROLAB_ALLOW_CUSTOM_SIM=1.
    allow_custom_sim_js = "true" if os.environ.get("ASTROLAB_ALLOW_CUSTOM_SIM") == "1" else "false"
    photo_bg_theme = normalize_theme(theme)
    photo_bg_name = normalize_background(background, mode) if (background or mode) else ""
    photo_bg_uri = background_image_uri(photo_bg_name, photo_bg_theme) if photo_bg_name else ""
    if not photo_bg_uri:
        photo_bg_name = ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #F6F1E5; position: relative; }}
  #viewport {{
    width: 1920px; height: 1080px; position: relative; overflow: hidden;
    background: #F6F1E5; transform-origin: center center;
  }}
  /* Fixed screen-space HUD layer (never cropped or shifted by camera zoom!) */
  #hud_layer {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    pointer-events: none; z-index: 50;
  }}
  .room-bg {{ position: absolute; inset: 0; width: 1920px; height: 1080px; display: none; }}
  /* Cinematic photographic background (one scene image, injected/embedded).
     Slightly overscaled so the parallax/Ken Burns drift never reveals edges. */
  #photo_bg {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    object-fit: cover; display: none; transform: scale(1.04);
    transform-origin: center center;
  }}
  /* Cinematic grade over the photo: soft vignette + bottom falloff so the
     caption band stays readable. Sits above the photo, below the puppets. */
  #photo_grade {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    pointer-events: none; display: none;
    background:
      linear-gradient(180deg, rgba(4,7,18,0.20) 0%, rgba(4,7,18,0) 18%, rgba(4,7,18,0) 62%, rgba(3,5,14,0.55) 88%, rgba(2,4,10,0.78) 100%),
      radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 58%, rgba(2,4,12,0.42) 100%);
  }}
  /* Soft contact shadows grounding the puppets on the photographic floor.
     Positioned by applyFrame under each visible character. */
  .char-floor-shadow {{
    position: absolute; width: 460px; height: 74px; border-radius: 50%;
    background: radial-gradient(ellipse at center, rgba(0,0,0,0.52) 0%, rgba(0,0,0,0.28) 55%, rgba(0,0,0,0) 78%);
    pointer-events: none; display: none;
  }}
  #paper_overlay {{
    position: absolute; inset: 0; width: 1920px; height: 1080px; pointer-events: none;
    background: radial-gradient(circle at 50% 44%, rgba(255,255,255,0) 56%, rgba(55,42,26,0.12) 100%);
  }}
  /* LARGE 16:9 Board Media & Typography Container */
  #wb_box {{
    position: absolute; left: 416px; top: 104px; width: 1088px; height: 604px;
    display: none; flex-direction: column; align-items: center; justify-content: center;
    padding: 28px 40px; text-align: center; overflow: hidden; border-radius: 8px;
  }}
  #wb_card {{
    width: 100%; height: 100%; display: flex; flex-direction: column;
    align-items: center; justify-content: center; position: relative;
  }}
  /* Cork board pinned paper card styling */
  #wb_box.cork-mode #wb_card {{
    background: #FCFBF7; border: 4px solid #1E1E24; border-radius: 6px;
    box-shadow: 0 12px 26px rgba(35,25,15,0.24); padding: 34px 44px;
    transform: rotate(-1.2deg); width: 92%; height: 88%;
  }}
  #cork_pin {{
    display: none; position: absolute; top: -14px; left: 50%; transform: translateX(-50%);
    width: 30px; height: 30px; border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #FF6B6B, #D62828);
    border: 3.5px solid #1E1E24; box-shadow: 0 4px 8px rgba(0,0,0,0.3);
  }}
  #wb_box.cork-mode #cork_pin {{ display: block; }}
  /* Board box fitted INTO the photographic set pieces (no double frame):
     holo glass panel / chalkboard / star-map wall from the cosmic photos. */
  #wb_box.photo-holo {{
    left: 540px; top: 238px; width: 840px; height: 508px;
    padding: 26px 38px; border-radius: 18px;
    background: linear-gradient(160deg, rgba(10,24,48,0.52), rgba(5,11,26,0.68));
    border: 1.5px solid rgba(125,211,252,0.32);
    box-shadow: inset 0 0 60px rgba(56,189,248,0.10), 0 18px 50px rgba(0,0,0,0.45);
  }}
  #wb_box.photo-holo .wb-title {{ font-size: 46px; }}
  #wb_box.photo-holo .wb-bullet {{ font-size: 33px; }}
  #wb_box.photo-slate {{
    left: 445px; top: 212px; width: 1030px; height: 462px;
    padding: 26px 44px; border-radius: 6px;
    background: radial-gradient(ellipse at center, rgba(4,10,12,0.34) 0%, rgba(4,10,12,0.10) 78%, rgba(4,10,12,0) 100%);
  }}
  #wb_box.photo-slate .wb-title {{ font-size: 48px; }}
  #wb_box.photo-slate .wb-bullet {{ font-size: 34px; }}
  #wb_box.photo-cork {{
    left: 560px; top: 196px; width: 800px; height: 536px;
  }}
  #wb_box.photo-cork.cork-mode #wb_card {{ transform: rotate(-0.8deg); }}
  /* Readability over the rich photo: dark glass caption band + callout */
  body.photo-mode #caption_bar:not(.cap-neon):not(.cap-minimal) {{
    background: rgba(3,6,16,0.55); border-radius: 16px;
    padding: 10px 26px; box-shadow: 0 10px 30px rgba(0,0,0,0.40);
  }}
  body.photo-mode #fact_callout {{
    background: rgba(8,14,30,0.82); border-color: rgba(233,196,106,0.65);
    color: #FAF7F2; box-shadow: 0 14px 36px rgba(0,0,0,0.50);
  }}
  /* Paper theme: warm light grade instead of the cinematic dark one, cream
     caption/callout cards with ink text, softer warm floor shadows, and a
     paper/wood board card fitted into the drawn set (no double frame). */
  body.theme-paper #photo_grade {{
    background:
      linear-gradient(180deg, rgba(120,84,40,0.10) 0%, rgba(120,84,40,0) 20%, rgba(120,84,40,0) 70%, rgba(96,64,30,0.20) 100%),
      radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 62%, rgba(96,64,30,0.20) 100%);
  }}
  body.theme-paper .char-floor-shadow {{
    background: radial-gradient(ellipse at center, rgba(84,56,28,0.34) 0%, rgba(84,56,28,0.16) 55%, rgba(84,56,28,0) 78%);
  }}
  body.photo-mode.theme-paper #caption_bar:not(.cap-neon):not(.cap-minimal) {{
    background: rgba(252,246,232,0.88); border: 2.5px solid rgba(62,44,26,0.55);
    box-shadow: 0 10px 26px rgba(84,56,28,0.28);
  }}
  body.photo-mode.theme-paper #caption_bar:not(.cap-neon):not(.cap-minimal) .cap-word {{
    color: #2A2018; -webkit-text-stroke: 0px transparent;
    text-shadow: none;
  }}
  body.photo-mode.theme-paper #caption_bar:not(.cap-neon):not(.cap-minimal) .cap-word.active {{
    color: #B45309; -webkit-text-stroke: 0px transparent;
    text-shadow: none;
  }}
  body.photo-mode.theme-paper #fact_callout {{
    background: rgba(252,246,232,0.94); border-color: rgba(62,44,26,0.65);
    color: #2A2018; box-shadow: 0 12px 28px rgba(84,56,28,0.30);
  }}
  body.theme-paper #wb_box.photo-holo {{
    background: linear-gradient(160deg, rgba(252,246,232,0.88), rgba(246,236,214,0.92));
    border: 3px solid rgba(120,84,48,0.55); border-radius: 14px;
    box-shadow: inset 0 0 44px rgba(180,130,70,0.14), 0 14px 36px rgba(84,56,28,0.30);
  }}
  body.theme-paper #wb_box.photo-holo #wb_text,
  body.theme-paper #wb_box.photo-holo #wb_chart {{ color: #2A2018; }}
  body.theme-paper #wb_box.photo-slate {{
    background: radial-gradient(ellipse at center, rgba(252,246,232,0.20) 0%, rgba(252,246,232,0.06) 78%, rgba(252,246,232,0) 100%);
  }}
  #wb_img {{
    width: 100%; height: 100%; object-fit: contain; display: none;
    border-radius: 6px; box-shadow: 0 8px 24px rgba(0,0,0,0.14);
  }}
  #wb_text {{
    font-family: "Comic Sans MS", "Segoe UI", Arial, sans-serif;
    font-weight: 700; color: #1E1E24; width: 100%;
  }}
  #wb_box.slate-mode #wb_text, #wb_box.holo-mode #wb_text {{ color: #F6F1E5; }}
  #wb_box.slate-mode #wb_chart, #wb_box.holo-mode #wb_chart {{ color: #F6F1E5; }}
  #wb_sim {{
    display: none; width: 100%; align-items: center; justify-content: center;
    margin-top: 8px;
  }}
  .wb-title {{
    font-size: 54px; line-height: 1.22; margin-bottom: 18px; letter-spacing: -0.5px;
  }}
  .wb-bullet {{
    font-size: 38px; line-height: 1.38; margin: 8px 0; font-weight: 600;
  }}
  .wb-hl {{
    background: linear-gradient(90deg, #FFE66D 0%, #FFE66D 100%);
    color: #1E1E24 !important; padding: 2px 12px; border-radius: 7px;
    display: inline-block;
  }}
  /* Floating Key Fact Callout Card for non-board scenes */
  #fact_callout {{
    position: absolute; top: 90px; right: 110px; max-width: 560px;
    background: #FCFBF7; border: 5px solid #1E1E24; border-radius: 14px;
    padding: 20px 26px; box-shadow: 0 10px 24px rgba(35,28,20,0.16);
    font-family: "Comic Sans MS", "Segoe UI", Arial, sans-serif;
    font-weight: 700; font-size: 32px; line-height: 1.3; color: #1E1E24;
    display: none;
  }}
  /* Broadcast Documentary Lower-Third Nameplate (screen-space safe area) */
  #doc_nameplate {{
    position: absolute; bottom: 52px; left: 56px;
    display: none; align-items: stretch; gap: 0;
    background: rgba(16, 23, 39, 0.82);
    border: 2.5px solid rgba(250, 247, 242, 0.24);
    border-radius: 10px; overflow: hidden;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.30);
    font-family: "Segoe UI", Arial, sans-serif;
    z-index: 52;
  }}
  #doc_nameplate.right-side {{
    left: auto; right: 56px;
  }}
  #np_bar {{
    width: 9px; background: #E9C46A; flex-shrink: 0;
  }}
  #np_body {{
    padding: 10px 22px 11px 18px; display: flex; flex-direction: column; justify-content: center;
  }}
  #np_name {{
    font-size: 27px; font-weight: 800; letter-spacing: 1.3px; color: #FAF7F2; line-height: 1.1;
  }}
  #np_role {{
    font-size: 18px; font-weight: 500; color: #CBD5E1; margin-top: 3px; letter-spacing: 0.3px;
  }}
  /* Transparent Modern YouTube-Style Animated Captions (Screen-Space Safe Area) */
  #caption_bar {{
    position: absolute; bottom: 54px; left: 50%; transform: translateX(-50%);
    max-width: 1080px; padding: 6px 18px;
    background: transparent;
    font-family: "Segoe UI", "Arial Black", Arial, sans-serif;
    font-size: 48px; font-weight: 900; line-height: 1.2;
    color: #FFFFFF; text-align: center; letter-spacing: 0.3px;
    display: none; z-index: 55; white-space: nowrap;
  }}
  .cap-word {{
    display: inline-block; margin: 0 7px;
    color: #FFFFFF;
    -webkit-text-stroke: 8px #121722;
    paint-order: stroke fill;
    text-shadow: 0 5px 14px rgba(0, 0, 0, 0.65);
  }}
  .cap-word.active {{
    color: #FFD43B;
    -webkit-text-stroke: 9px #121722;
    paint-order: stroke fill;
    transform: scale(1.12);
    text-shadow: 0 5px 20px rgba(255, 212, 59, 0.55), 0 4px 12px rgba(0, 0, 0, 0.8);
  }}
  /* Caption Style Variants (MoneyPrinterTurbo / CapCut Inspired) */
  #caption_bar.cap-capcut .cap-word.active {{
    color: #0B1120; -webkit-text-stroke: 0px transparent; text-shadow: none;
    background: linear-gradient(90deg, #FBBF24, #F59E0B);
    padding: 2px 16px; border-radius: 14px; transform: scale(1.14);
    box-shadow: 0 6px 22px rgba(251, 191, 36, 0.55);
  }}
  #caption_bar.cap-neon {{
    background: rgba(5, 10, 24, 0.62); border: 2px solid rgba(56, 189, 248, 0.45);
    border-radius: 18px; padding: 10px 26px;
  }}
  #caption_bar.cap-neon .cap-word.active {{
    color: #38BDF8; -webkit-text-stroke: 6px #071226;
    text-shadow: 0 0 22px rgba(56, 189, 248, 0.85);
  }}
  #caption_bar.cap-minimal {{
    background: rgba(8, 12, 22, 0.72); border-radius: 12px; padding: 8px 24px;
    font-weight: 700;
  }}
  #caption_bar.cap-minimal .cap-word {{ -webkit-text-stroke: 0px transparent; text-shadow: none; color: #E2E8F0; }}
  #caption_bar.cap-minimal .cap-word.active {{ color: #FFFFFF; transform: scale(1.06); -webkit-text-stroke: 0px transparent; text-shadow: 0 0 12px rgba(255,255,255,0.45); }}
  /* Optional Transparent Doodle Accent (off by default, no clunky white circle) */
  #prop_popup {{
    position: absolute; width: 120px; height: 120px;
    display: none; align-items: center; justify-content: center;
    background: transparent; border: none;
    filter: drop-shadow(0 6px 10px rgba(0,0,0,0.22));
    z-index: 26; transform-origin: center bottom;
  }}
  /* Cosmic Documentary Episode Title Card */
  #title_card_layer {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    display: none; flex-direction: column; align-items: center; justify-content: center;
    background: radial-gradient(circle at 50% 42%, #24365C 0%, #121B31 58%, #080C17 100%);
    z-index: 40; font-family: "Segoe UI", Arial, sans-serif; text-align: center;
    padding: 80px;
  }}
  #tc_badge {{
    font-size: 24px; font-weight: 800; letter-spacing: 5px; color: #E9C46A;
    border: 2px solid rgba(233, 196, 106, 0.55); border-radius: 999px;
    padding: 8px 26px; margin-bottom: 28px; text-transform: uppercase;
    background: rgba(233, 196, 106, 0.10);
  }}
  #tc_title {{
    font-size: 84px; font-weight: 900; color: #FAF7F2; letter-spacing: -1px;
    line-height: 1.1; max-width: 1440px;
    text-shadow: 0 8px 34px rgba(0, 0, 0, 0.45);
  }}
  #tc_rule {{
    width: 180px; height: 6px; border-radius: 99px; background: #E9C46A;
    margin: 28px auto;
  }}
  #tc_sub {{
    font-size: 34px; font-weight: 500; color: #CBD5E1; max-width: 1180px; line-height: 1.35;
  }}
  /* University Documentary: Top Chapter Progress Bar (screen-space safe) */
  #chapter_bar {{
    position: absolute; top: 20px; left: 50%; transform: translateX(-50%);
    display: none; align-items: center; gap: 10px;
    background: rgba(12, 18, 34, 0.78);
    border: 1.5px solid rgba(250, 247, 242, 0.18);
    border-radius: 999px; padding: 8px 20px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
    font-family: "Segoe UI", Arial, sans-serif;
    z-index: 54;
  }}
  .chap-pill {{
    font-size: 18px; font-weight: 600; color: rgba(226, 232, 240, 0.60);
    padding: 4px 12px; border-radius: 999px; letter-spacing: 0.3px;
  }}
  .chap-pill.active {{
    background: rgba(233, 196, 106, 0.22);
    color: #FFE66D; font-weight: 800;
    border: 1.5px solid rgba(233, 196, 106, 0.65);
  }}
  .chap-sep {{ color: rgba(203, 213, 225, 0.35); font-size: 16px; }}
  /* Academic Citation / Reference Footnote (upper-left safe area) */
  #citation_badge {{
    position: absolute; top: 82px; left: 48px;
    display: none; align-items: center; gap: 8px;
    background: rgba(12, 18, 34, 0.78);
    border-left: 4px solid #60A5FA;
    border-radius: 6px; padding: 7px 16px;
    font-family: "Georgia", "Segoe UI", serif;
    font-size: 20px; font-style: italic; color: #E2E8F0;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
    z-index: 53; max-width: 720px;
  }}
  /* Offline Academic Math Styling (LaTeX-style fractions, Greek, scripts) */
  .math-block {{
    display: inline-flex; align-items: center; justify-content: center;
    font-family: "Cambria Math", "Times New Roman", Georgia, serif;
    font-size: 56px; font-weight: 700; letter-spacing: 1px;
    margin: 12px 0; padding: 10px 24px;
    border-radius: 10px; background: rgba(233, 196, 106, 0.14);
    border: 2px solid rgba(233, 196, 106, 0.45);
  }}
  .math-inline {{
    font-family: "Cambria Math", "Times New Roman", Georgia, serif;
    font-style: italic; font-weight: 700; color: #FFE66D;
  }}
  #wb_box:not(.slate-mode):not(.holo-mode) .math-inline {{ color: #264653; }}
  .math-frac {{
    display: inline-flex; flex-direction: column; align-items: center;
    vertical-align: middle; margin: 0 8px; font-size: 0.82em; line-height: 1.08;
  }}
  .math-num {{ border-bottom: 3.5px solid currentColor; padding: 0 8px 3px; }}
  .math-den {{ padding: 3px 8px 0; }}
  .math-sqrt {{ display: inline-flex; align-items: center; margin: 0 4px; }}
  .math-sqrt-rad {{ font-size: 1.15em; margin-right: 1px; }}
  .math-sqrt-body {{ border-top: 3px solid currentColor; padding: 2px 5px 0; }}
  /* Quantitative Comparison Bar Chart inside Board */
  #wb_chart {{
    display: none; width: 92%; margin-top: 18px;
    flex-direction: column; gap: 14px; text-align: left;
    font-family: "Segoe UI", Arial, sans-serif;
  }}
  .chart-row {{ display: flex; flex-direction: column; gap: 5px; }}
  .chart-head {{
    display: flex; justify-content: space-between; font-size: 26px; font-weight: 700;
  }}
  .chart-track {{
    width: 100%; height: 24px; border-radius: 999px;
    background: rgba(148, 163, 184, 0.25); overflow: hidden;
    border: 2px solid rgba(30, 30, 36, 0.35);
  }}
  .chart-fill {{
    height: 100%; border-radius: 999px;
    background: linear-gradient(90deg, #3B82F6 0%, #E9C46A 100%);
  }}
  /* Closing University Concept Recap Card */
  #summary_card_layer {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    display: none; flex-direction: column; align-items: center; justify-content: center;
    background: radial-gradient(circle at 50% 35%, #1E2E52 0%, #0E162B 60%, #070B16 100%);
    z-index: 42; font-family: "Segoe UI", Arial, sans-serif; padding: 70px 120px;
    color: #FAF7F2;
  }}
  #sum_badge {{
    font-size: 22px; font-weight: 800; letter-spacing: 4px; color: #E9C46A;
    text-transform: uppercase; margin-bottom: 14px;
  }}
  #sum_title {{
    font-size: 62px; font-weight: 900; margin-bottom: 34px; text-align: center;
  }}
  #sum_items {{
    width: 100%; max-width: 1360px; display: flex; flex-direction: column; gap: 20px;
  }}
  .sum-item {{
    background: rgba(255, 255, 255, 0.06);
    border: 2px solid rgba(233, 196, 106, 0.30);
    border-left: 8px solid #E9C46A;
    border-radius: 12px; padding: 20px 30px;
    font-size: 32px; font-weight: 600; line-height: 1.35;
  }}
  .puppet {{ position: absolute; width: 740px; height: 740px; }}
  #fg_tea_table {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    pointer-events: none; display: none;
  }}
  /* Interactive Myth vs. Reality / Quick Quiz Retention Pop-up Card */
  #quiz_card_overlay {{
    position: absolute; top: 26px; left: 50%; transform: translateX(-50%);
    width: 1060px; padding: 18px 28px; border-radius: 22px;
    background: linear-gradient(135deg, rgba(11, 18, 36, 0.94), rgba(22, 32, 62, 0.92));
    border: 3px solid rgba(56, 189, 248, 0.72);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.65), 0 0 36px rgba(56, 189, 248, 0.25);
    display: none; flex-direction: column; gap: 16px;
    z-index: 36; font-family: "Segoe UI", Arial, sans-serif; color: #F8FAFC;
  }}
  .quiz-head {{ display: flex; align-items: center; justify-content: space-between; gap: 14px; }}
  .quiz-badge {{
    padding: 6px 16px; border-radius: 999px; font-size: 18px; font-weight: 900;
    letter-spacing: 2px; text-transform: uppercase;
    background: linear-gradient(90deg, #F59E0B, #FBBF24); color: #0B1120;
  }}
  .quiz-timer-txt {{ font-size: 20px; font-weight: 800; color: #38BDF8; letter-spacing: 1px; }}
  .quiz-q {{ font-size: 34px; font-weight: 800; line-height: 1.25; color: #FFFFFF; }}
  .quiz-opts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .quiz-opt {{
    padding: 16px 22px; border-radius: 14px; font-size: 26px; font-weight: 700;
    background: rgba(255, 255, 255, 0.07); border: 2.5px solid rgba(148, 163, 184, 0.4);
    display: flex; align-items: center; gap: 14px; color: #F1F5F9;
  }}
  .quiz-opt-key {{
    width: 40px; height: 40px; border-radius: 10px; background: rgba(56, 189, 248, 0.22);
    border: 2px solid #38BDF8; display: flex; align-items: center; justify-content: center;
    font-weight: 900; font-size: 22px; color: #38BDF8; flex-shrink: 0;
  }}
  .quiz-opt.correct {{
    background: rgba(16, 185, 129, 0.28); border-color: #34D399;
    box-shadow: 0 0 26px rgba(52, 211, 153, 0.45); color: #ECFDF5;
  }}
  .quiz-opt.correct .quiz-opt-key {{ background: #10B981; border-color: #34D399; color: #052E16; }}
  .quiz-opt.dim {{ opacity: 0.42; }}
  .quiz-bar-wrap {{ height: 10px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden; }}
  .quiz-bar-fill {{ height: 100%; background: linear-gradient(90deg, #38BDF8, #FBBF24); border-radius: 999px; }}

  /* YouTube End Screen Outro Layer (16:9 YouTube Studio End Screen Grid) */
  #end_screen_layer {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    display: none; flex-direction: column; align-items: center; justify-content: flex-start;
    background: radial-gradient(circle at 50% 25%, #1A2852 0%, #0B1228 58%, #040712 100%);
    z-index: 44; font-family: "Segoe UI", Arial, sans-serif; color: #FAF7F2;
    padding: 58px 80px;
  }}
  .es-badge {{
    font-size: 22px; font-weight: 900; letter-spacing: 4px; color: #38BDF8;
    text-transform: uppercase; margin-bottom: 10px;
  }}
  .es-hook {{
    font-size: 56px; font-weight: 900; text-align: center; max-width: 1500px;
    color: #FBBF24; text-shadow: 0 6px 24px rgba(0,0,0,0.6); margin-bottom: 44px;
  }}
  .es-grid {{
    width: 100%; display: flex; align-items: center; justify-content: space-between;
    gap: 44px; margin-top: 10px;
  }}
  .es-card {{
    width: 560px; height: 315px; border-radius: 22px;
    border: 4px dashed rgba(56, 189, 248, 0.72);
    background: rgba(15, 23, 42, 0.55);
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px;
    box-shadow: 0 18px 50px rgba(0,0,0,0.45);
  }}
  .es-card-lbl {{ font-size: 26px; font-weight: 900; letter-spacing: 2px; color: #E2E8F0; text-transform: uppercase; }}
  .es-card-sub {{ font-size: 18px; color: #94A3B8; font-weight: 600; }}
  .es-sub-ring {{
    width: 240px; height: 240px; border-radius: 50%;
    border: 5px solid #FBBF24; background: rgba(251, 191, 36, 0.12);
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px;
    box-shadow: 0 0 40px rgba(251, 191, 36, 0.25);
  }}
  .es-sub-txt {{ font-size: 26px; font-weight: 900; letter-spacing: 2px; color: #FBBF24; }}
  .es-footer {{
    margin-top: auto; font-size: 24px; font-weight: 700; color: #CBD5E1; letter-spacing: 1px;
  }}

  /* High-CTR YouTube Thumbnail Overlay */
  #ctr_thumb_bg {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    display: none; z-index: 1; background-size: cover; background-position: center;
  }}
  #ctr_thumb_hud {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    display: none; z-index: 38; pointer-events: none;
    font-family: "Impact", "Arial Black", "Segoe UI", sans-serif;
  }}
  .ctr-pill {{
    position: absolute; top: 64px; left: 74px;
    padding: 12px 28px; border-radius: 14px;
    background: linear-gradient(90deg, #EF4444, #DC2626);
    color: #FFFFFF; font-family: "Segoe UI", Arial, sans-serif;
    font-size: 32px; font-weight: 900; letter-spacing: 3px; text-transform: uppercase;
    box-shadow: 0 10px 30px rgba(239, 68, 68, 0.5);
  }}
  .ctr-headline {{
    position: absolute; left: 74px; top: 190px; width: 1040px;
    font-size: 162px; font-weight: 900; line-height: 0.96; text-transform: uppercase;
    color: #FFE600; letter-spacing: 2px;
    -webkit-text-stroke: 8px #050816;
    text-shadow: 0 14px 0 #050816, 0 22px 45px rgba(0, 0, 0, 0.85);
  }}
  .ctr-sub {{
    position: absolute; left: 78px; bottom: 86px;
    padding: 14px 30px; border-radius: 16px;
    background: rgba(5, 8, 22, 0.82); border: 3px solid rgba(56, 189, 248, 0.8);
    color: #F8FAFC; font-family: "Segoe UI", Arial, sans-serif;
    font-size: 38px; font-weight: 800; letter-spacing: 1px;
  }}
</style>
</head>
<body>
  <svg width="0" height="0" style="position:absolute">
    <defs>
      <filter id="line_boil">
        <feTurbulence id="boil_turb" type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="1" result="noise"/>
        <feDisplacementMap in="SourceGraphic" in2="noise" scale="1.5" xChannelSelector="R" yChannelSelector="G"/>
      </filter>
    </defs>
  </svg>

  <div id="viewport">
    <!-- Cinematic photographic background for this scene (src embedded by
         build_stage_html or injected via window.setBackgroundImage). When it
         does not match the frame's background, the SVG rooms below show. -->
    <img id="photo_bg" src="{photo_bg_uri}" data-bg-name="{photo_bg_name}" data-bg-theme="{photo_bg_theme}" alt=""/>
    <div id="photo_grade"></div>
    <!-- BACKGROUND 1: observatory_lounge (Outer-Space Planet Surface + Space Chairs + Cosmic Sky) -->
    <svg id="bg_observatory_lounge" class="room-bg" viewBox="0 0 1920 1080">
      <defs>
        <linearGradient id="outer_space_sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#050816"/>
          <stop offset="55%" stop-color="#0D1633"/>
          <stop offset="100%" stop-color="#1B2A52"/>
        </linearGradient>
        <radialGradient id="nebula_purple" cx="24%" cy="32%" r="38%">
          <stop offset="0%" stop-color="rgba(138, 92, 246, 0.28)"/>
          <stop offset="60%" stop-color="rgba(76, 201, 240, 0.08)"/>
          <stop offset="100%" stop-color="rgba(138, 92, 246, 0)"/>
        </radialGradient>
        <radialGradient id="nebula_teal" cx="78%" cy="28%" r="36%">
          <stop offset="0%" stop-color="rgba(56, 189, 248, 0.24)"/>
          <stop offset="65%" stop-color="rgba(99, 102, 241, 0.09)"/>
          <stop offset="100%" stop-color="rgba(56, 189, 248, 0)"/>
        </radialGradient>
        <linearGradient id="planet_surface_grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4B587C"/>
          <stop offset="35%" stop-color="#35405E"/>
          <stop offset="100%" stop-color="#20273B"/>
        </linearGradient>
        <linearGradient id="earth_grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#60A5FA"/>
          <stop offset="65%" stop-color="#2563EB"/>
          <stop offset="100%" stop-color="#1E3A8A"/>
        </linearGradient>
      </defs>

      <!-- Full Outer Space Sky + Nebula Clouds -->
      <rect width="1920" height="1080" fill="url(#outer_space_sky)"/>
      <rect width="1920" height="1080" fill="url(#nebula_purple)"/>
      <rect width="1920" height="1080" fill="url(#nebula_teal)"/>

      <!-- Twinkling Starfield (animated in JS) -->
      <g id="lounge_stars" fill="#FAF7F2">
        <circle cx="95" cy="90" r="2.8" opacity="0.85"/>
        <circle cx="185" cy="210" r="2.0" opacity="0.65"/>
        <circle cx="290" cy="125" r="3.4" opacity="0.9" fill="#FFE66D"/>
        <circle cx="430" cy="78" r="2.2" opacity="0.7"/>
        <circle cx="545" cy="195" r="2.6" opacity="0.8"/>
        <circle cx="670" cy="110" r="3.2" opacity="0.9"/>
        <circle cx="810" cy="165" r="2.0" opacity="0.6"/>
        <circle cx="955" cy="82" r="3.6" opacity="0.95" fill="#FFE66D"/>
        <circle cx="1095" cy="145" r="2.4" opacity="0.75"/>
        <circle cx="1230" cy="95" r="3.0" opacity="0.85"/>
        <circle cx="1370" cy="175" r="2.2" opacity="0.65"/>
        <circle cx="1510" cy="105" r="3.5" opacity="0.9" fill="#93C5FD"/>
        <circle cx="1690" cy="155" r="2.8" opacity="0.8"/>
        <circle cx="1825" cy="110" r="3.2" opacity="0.9"/>
        <circle cx="130" cy="410" r="2.4" opacity="0.6"/>
        <circle cx="380" cy="365" r="2.8" opacity="0.75"/>
        <circle cx="610" cy="340" r="2.2" opacity="0.6"/>
        <circle cx="965" cy="295" r="2.6" opacity="0.7"/>
        <circle cx="1310" cy="330" r="2.5" opacity="0.7"/>
        <circle cx="1590" cy="420" r="3.0" opacity="0.8" fill="#FFE66D"/>
        <circle cx="1810" cy="385" r="2.4" opacity="0.65"/>
        <circle cx="175" cy="610" r="2.2" opacity="0.55"/>
        <circle cx="1765" cy="595" r="2.6" opacity="0.65"/>
      </g>

      <!-- Subtle shooting star -->
      <line x1="990" y1="150" x2="1085" y2="192" stroke="rgba(255,230,109,0.55)" stroke-width="3" stroke-linecap="round"/>
      <circle cx="990" cy="150" r="3.5" fill="#FFFDF7"/>

      <!-- Distant Glowing Ringed Gas Giant (upper-left sky) -->
      <g id="lounge_saturn" transform="translate(335, 225)">
        <ellipse cx="0" cy="0" rx="145" ry="34" transform="rotate(-18)" fill="none" stroke="#E9C46A" stroke-width="11" opacity="0.85"/>
        <circle cx="0" cy="0" r="68" fill="#D48C56" stroke="#1E1E24" stroke-width="6"/>
        <path d="M -60 -18 Q 0 -30 62 -10" fill="none" stroke="rgba(255,240,210,0.32)" stroke-width="10" stroke-linecap="round"/>
        <path d="M -64 14 Q 0 2 64 20" fill="none" stroke="rgba(120,60,30,0.28)" stroke-width="9" stroke-linecap="round"/>
        <path d="M -132 42 A 145 34 -18 0 0 132 -42" fill="none" stroke="#E9C46A" stroke-width="11" stroke-linecap="round"/>
      </g>

      <!-- Distant Blue Exoplanet / Earth Crescent (upper-right sky) -->
      <g transform="translate(1585, 235)">
        <circle cx="0" cy="0" r="78" fill="rgba(96,165,250,0.16)"/>
        <circle cx="0" cy="0" r="62" fill="url(#earth_grad)" stroke="#1E1E24" stroke-width="6"/>
        <path d="M -28 -30 Q -8 -14 -24 6 Q -6 22 16 14 Q 30 34 12 46" fill="none" stroke="#34D399" stroke-width="14" stroke-linecap="round" opacity="0.72"/>
        <path d="M 18 -36 Q 38 -20 34 2" fill="none" stroke="#FAF7F2" stroke-width="7" stroke-linecap="round" opacity="0.45"/>
      </g>

      <!-- Curved Planet Horizon Surface (Characters sit on top of this planet!) -->
      <path d="M -120 848 Q 960 718 2040 848 L 2040 1120 L -120 1120 Z"
            fill="url(#planet_surface_grad)" stroke="#1E1E24" stroke-width="9"/>
      <!-- Soft cosmic atmosphere rim glow along planet horizon -->
      <path d="M -120 848 Q 960 718 2040 848" fill="none" stroke="rgba(147,197,253,0.45)" stroke-width="7"/>

      <!-- Hand-Drawn Lunar/Planet Craters -->
      <g fill="#29324A" stroke="#1E1E24" stroke-width="5">
        <ellipse cx="290" cy="915" rx="76" ry="22"/>
        <ellipse cx="520" cy="975" rx="44" ry="13"/>
        <ellipse cx="1460" cy="950" rx="68" ry="20"/>
        <ellipse cx="1685" cy="895" rx="52" ry="15"/>
        <ellipse cx="965" cy="995" rx="58" ry="15"/>
      </g>

      <!-- Brass Telescope planted on the planet surface (far left) -->
      <g stroke="#1E1E24" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
        <line x1="185" y1="670" x2="122" y2="856"/>
        <line x1="185" y1="670" x2="248" y2="856"/>
        <line x1="185" y1="670" x2="185" y2="862"/>
        <circle cx="185" cy="670" r="12" fill="#6B5A4B"/>
        <g transform="rotate(-28 185 658)">
          <rect x="108" y="640" width="162" height="32" rx="6" fill="#D4A373"/>
          <rect x="260" y="634" width="22" height="44" rx="4" fill="#3B5B92"/>
          <rect x="86" y="648" width="24" height="16" rx="3" fill="#6B5A4B"/>
        </g>
      </g>

      <!-- TWO COZY SPACE LOUNGE CHAIRS (aligned directly underneath Host & Guest hips!) -->
      <!-- Left Chair (directly under Astro at x≈738, hips y≈748) -->
      <g id="chair_left" stroke="#1E1E24" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">
        <!-- Ground shadow beneath chair -->
        <ellipse cx="734" cy="902" rx="108" ry="16" fill="rgba(5,8,22,0.45)" stroke="none"/>
        <!-- Chair legs planted firmly on planet surface -->
        <line x1="658" y1="766" x2="636" y2="900"/>
        <line x1="808" y1="766" x2="824" y2="896"/>
        <line x1="684" y1="766" x2="676" y2="880"/>
        <line x1="782" y1="766" x2="790" y2="880"/>
        <!-- Padded curved backrest directly behind Astro's back -->
        <rect x="632" y="544" width="166" height="196" rx="28" transform="rotate(-5 715 642)" fill="#2E3F66"/>
        <rect x="648" y="562" width="134" height="158" rx="20" transform="rotate(-5 715 642)" fill="#3B5284" stroke-width="4.5"/>
        <!-- Thick cushioned seat directly under Astro's hips -->
        <rect x="644" y="732" width="194" height="38" rx="15" fill="#E9C46A"/>
        <line x1="664" y1="744" x2="818" y2="744" stroke="#F6DF9C" stroke-width="4" opacity="0.7"/>
        <!-- Outer left armrest -->
        <path d="M 632 674 L 692 674 L 692 736" fill="none" stroke="#1E1E24" stroke-width="10"/>
      </g>

      <!-- Right Chair (directly under Guest at x≈1169, hips y≈748) -->
      <g id="chair_right" stroke="#1E1E24" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">
        <!-- Ground shadow beneath chair -->
        <ellipse cx="1174" cy="902" rx="108" ry="16" fill="rgba(5,8,22,0.45)" stroke="none"/>
        <!-- Chair legs planted firmly on planet surface -->
        <line x1="1100" y1="766" x2="1084" y2="896"/>
        <line x1="1250" y1="766" x2="1272" y2="900"/>
        <line x1="1126" y1="766" x2="1118" y2="880"/>
        <line x1="1224" y1="766" x2="1232" y2="880"/>
        <!-- Padded curved backrest directly behind Guest's back -->
        <rect x="1110" y="544" width="166" height="196" rx="28" transform="rotate(5 1193 642)" fill="#2E3F66"/>
        <rect x="1126" y="562" width="134" height="158" rx="20" transform="rotate(5 1193 642)" fill="#3B5284" stroke-width="4.5"/>
        <!-- Thick cushioned seat directly under Guest's hips -->
        <rect x="1070" y="732" width="194" height="38" rx="15" fill="#E9C46A"/>
        <line x1="1090" y1="744" x2="1244" y2="744" stroke="#F6DF9C" stroke-width="4" opacity="0.7"/>
        <!-- Outer right armrest -->
        <path d="M 1276 674 L 1216 674 L 1216 736" fill="none" stroke="#1E1E24" stroke-width="10"/>
      </g>
    </svg>

    <!-- BACKGROUND 2: astro_whiteboard (Cosmic Observatory Deck + Hologram Glass Star Board) -->
    <svg id="bg_astro_whiteboard" class="room-bg" viewBox="0 0 1920 1080">
      <defs>
        <linearGradient id="obs_wall_grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#091024"/>
          <stop offset="65%" stop-color="#132042"/>
          <stop offset="100%" stop-color="#1D2D56"/>
        </linearGradient>
        <radialGradient id="holo_glow" cx="50%" cy="40%" r="48%">
          <stop offset="0%" stop-color="rgba(76, 201, 240, 0.20)"/>
          <stop offset="100%" stop-color="rgba(76, 201, 240, 0)"/>
        </radialGradient>
        <linearGradient id="em_spectrum" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#EF4444"/>
          <stop offset="22%" stop-color="#F59E0B"/>
          <stop offset="42%" stop-color="#EAB308"/>
          <stop offset="60%" stop-color="#22C55E"/>
          <stop offset="78%" stop-color="#3B82F6"/>
          <stop offset="100%" stop-color="#8B5CF6"/>
        </linearGradient>
      </defs>
      <!-- Deep Space Observatory Deck Wall & Floor -->
      <rect width="1920" height="845" fill="url(#obs_wall_grad)"/>
      <rect width="1920" height="845" fill="url(#holo_glow)"/>
      <rect y="845" width="1920" height="235" fill="#18223A"/>
      <line x1="0" y1="845" x2="1920" y2="845" stroke="#3B5284" stroke-width="5"/>
      <!-- Panoramic Observatory Dome Stars behind deck -->
      <g fill="#FAF7F2" opacity="0.78">
        <circle cx="110" cy="115" r="2.6"/><circle cx="245" cy="185" r="2.2"/><circle cx="315" cy="82" r="3.2" fill="#FFE66D"/>
        <circle cx="1615" cy="95" r="3.0" fill="#FFE66D"/><circle cx="1745" cy="165" r="2.5"/><circle cx="1835" cy="115" r="2.8"/>
        <circle cx="155" cy="310" r="2.0"/><circle cx="1780" cy="295" r="2.2"/>
      </g>
      <!-- Left: Mini Solar-System Orrery Lamp on Stand -->
      <g stroke="#1E1E24" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
        <line x1="150" y1="530" x2="150" y2="845" stroke="#64748B" stroke-width="8"/>
        <ellipse cx="150" cy="845" rx="52" ry="13" fill="#334155"/>
        <g transform="translate(150, 480)">
          <ellipse cx="0" cy="0" rx="86" ry="24" transform="rotate(-14)" fill="none" stroke="#4CC9F0" stroke-width="3.5" stroke-dasharray="6 5"/>
          <ellipse cx="0" cy="0" rx="54" ry="15" transform="rotate(12)" fill="none" stroke="#E9C46A" stroke-width="3"/>
          <circle cx="0" cy="0" r="20" fill="#FFE66D" stroke="#E76F51" stroke-width="4"/>
          <circle cx="74" cy="-16" r="9" fill="#60A5FA"/>
          <circle cx="-48" cy="12" r="7" fill="#E76F51"/>
        </g>
      </g>
      <!-- Right: Dark Space-Station Console + Mini Ringed Globe -->
      <g stroke="#1E1E24" stroke-width="5">
        <rect x="1690" y="545" width="175" height="300" rx="8" fill="#1E293B"/>
        <rect x="1712" y="575" width="131" height="72" rx="6" fill="#0F172A" stroke="#4CC9F0" stroke-width="3"/>
        <polyline points="1724,625 1748,605 1772,618 1798,592 1830,612" fill="none" stroke="#4CC9F0" stroke-width="3.5"/>
        <circle cx="1736" cy="676" r="8" fill="#E9C46A"/><circle cx="1768" cy="676" r="8" fill="#22C55E"/><circle cx="1800" cy="676" r="8" fill="#4CC9F0"/>
        <g transform="translate(1778, 495)">
          <line x1="0" y1="26" x2="0" y2="50" stroke="#94A3B8"/>
          <ellipse cx="0" cy="0" rx="44" ry="12" transform="rotate(-18)" fill="none" stroke="#E9C46A" stroke-width="5"/>
          <circle cx="0" cy="0" r="24" fill="#3B5B92"/>
        </g>
      </g>
      <!-- Cosmic Glass / Hologram Board (404, 92 -> 1112x628) -->
      <rect x="404" y="92" width="1112" height="628" rx="14" fill="rgba(12, 22, 44, 0.90)" stroke="#4CC9F0" stroke-width="7"/>
      <rect x="414" y="102" width="1092" height="608" rx="10" fill="none" stroke="rgba(233, 196, 106, 0.35)" stroke-width="2.5"/>
      <!-- Subtle Celestial RA/Dec Coordinate Grid inside glass board -->
      <g stroke="rgba(76, 201, 240, 0.09)" stroke-width="1.5">
        <line x1="416" y1="254" x2="1504" y2="254"/><line x1="416" y1="406" x2="1504" y2="406"/><line x1="416" y1="558" x2="1504" y2="558"/>
        <line x1="688" y1="104" x2="688" y2="708"/><line x1="960" y1="104" x2="960" y2="708"/><line x1="1232" y1="104" x2="1232" y2="708"/>
      </g>
      <!-- Corner HUD brackets -->
      <g stroke="#E9C46A" stroke-width="4.5" fill="none" stroke-linecap="round">
        <path d="M 424 138 L 424 112 L 456 112"/><path d="M 1496 138 L 1496 112 L 1464 112"/>
        <path d="M 424 674 L 424 700 L 456 700"/><path d="M 1496 674 L 1496 700 L 1464 700"/>
      </g>
      <!-- Electromagnetic Spectrum Bar along bottom bezel -->
      <rect x="740" y="704" width="440" height="8" rx="4" fill="url(#em_spectrum)" opacity="0.88"/>
      <text x="444" y="694" fill="rgba(76,201,240,0.48)" font-family="Consolas, monospace" font-size="16">RA 12h 30m • DEC +12° 23′</text>
      <text x="1296" y="694" fill="rgba(233,196,106,0.52)" font-family="Consolas, monospace" font-size="16">ASTROLAB HUD v2</text>
    </svg>

    <!-- BACKGROUND 3: star_map_board (cork astrophysics research & star-map pin-board) -->
    <svg id="bg_star_map_board" class="room-bg" viewBox="0 0 1920 1080">
      <rect width="1920" height="845" fill="#F6F1E5"/>
      <rect y="845" width="1920" height="235" fill="#E4D9C7"/>
      <line x1="0" y1="845" x2="1920" y2="845" stroke="#C6B9A4" stroke-width="5"/>
      <!-- Framed cork pin-board -->
      <rect x="406" y="96" width="1108" height="626" rx="10" fill="rgba(40,30,18,0.14)" transform="translate(10, 12)"/>
      <rect x="394" y="84" width="1132" height="644" rx="12" fill="#8C6239" stroke="#1E1E24" stroke-width="9"/>
      <rect x="414" y="104" width="1092" height="604" rx="4" fill="#CCA377" stroke="#5C3D1E" stroke-width="4"/>
      <!-- Subtle decorative corner star-chart & orbit sticky notes -->
      <g transform="rotate(-6 474 162)">
        <rect x="436" y="128" width="84" height="74" fill="#1E2840" stroke="#1E1E24" stroke-width="3"/>
        <polyline points="452,182 470,154 492,166 506,144" fill="none" stroke="#FFE66D" stroke-width="2.5"/>
        <circle cx="452" cy="182" r="3" fill="#FAF7F2"/>
        <circle cx="470" cy="154" r="3" fill="#FAF7F2"/>
        <circle cx="492" cy="166" r="3" fill="#FAF7F2"/>
        <circle cx="506" cy="144" r="3" fill="#FFE66D"/>
      </g>
      <circle cx="474" cy="134" r="7" fill="#E63946" stroke="#1E1E24" stroke-width="2.5"/>
      <g transform="rotate(5 1444 648)">
        <rect x="1404" y="612" width="82" height="70" fill="#FFE66D" stroke="#1E1E24" stroke-width="3"/>
        <ellipse cx="1445" cy="647" rx="26" ry="12" fill="none" stroke="#1E1E24" stroke-width="2.5"/>
        <circle cx="1445" cy="647" r="6" fill="#3B5B92"/>
      </g>
      <circle cx="1444" cy="622" r="7" fill="#3B5B92" stroke="#1E1E24" stroke-width="2.5"/>
    </svg>

    <!-- BACKGROUND 4: physics_chalkboard (University Observatory Chalkboard with Spotlight & Astrophysics Doodles) -->
    <svg id="bg_physics_chalkboard" class="room-bg" viewBox="0 0 1920 1080">
      <defs>
        <linearGradient id="chalk_room_wall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#0E1529"/>
          <stop offset="100%" stop-color="#192442"/>
        </linearGradient>
        <radialGradient id="board_lamp_glow" cx="50%" cy="14%" r="48%">
          <stop offset="0%" stop-color="rgba(255, 224, 140, 0.22)"/>
          <stop offset="100%" stop-color="rgba(255, 224, 140, 0)"/>
        </radialGradient>
      </defs>
      <!-- Deep Observatory Study Walls + Wood Floor -->
      <rect width="1920" height="845" fill="url(#chalk_room_wall)"/>
      <rect width="1920" height="845" fill="url(#board_lamp_glow)"/>
      <rect y="845" width="1920" height="235" fill="#232B40"/>
      <line x1="0" y1="845" x2="1920" y2="845" stroke="#475569" stroke-width="5"/>
      <!-- Starry Arched Observatory Skylight Windows (left & right) -->
      <g stroke="#6B523B" stroke-width="7">
        <path d="M 75 470 L 75 210 A 110 110 0 0 1 295 210 L 295 470 Z" fill="#070C1B"/>
        <path d="M 1625 470 L 1625 210 A 110 110 0 0 1 1845 210 L 1845 470 Z" fill="#070C1B"/>
      </g>
      <g fill="#FAF7F2" opacity="0.82">
        <circle cx="140" cy="185" r="2.8" fill="#FFE66D"/><circle cx="220" cy="230" r="2.2"/><circle cx="170" cy="310" r="2.5"/>
        <circle cx="250" cy="375" r="2.2"/><circle cx="1690" cy="200" r="2.8"/><circle cx="1775" cy="175" r="3.2" fill="#FFE66D"/>
        <circle cx="1740" cy="295" r="2.4"/><circle cx="1800" cy="365" r="2.2"/>
      </g>
      <!-- Overhead Brass Gallery Spotlight Bar -->
      <g stroke="#1E1E24" stroke-width="4.5">
        <line x1="760" y1="68" x2="1160" y2="68" stroke="#D4A373" stroke-width="8" stroke-linecap="round"/>
        <rect x="750" y="56" width="54" height="22" rx="6" fill="#E9C46A"/>
        <rect x="1116" y="56" width="54" height="22" rx="6" fill="#E9C46A"/>
      </g>
      <!-- Matte cosmic-slate physics chalkboard -->
      <rect x="408" y="96" width="1104" height="622" rx="12" fill="rgba(5,8,18,0.42)" transform="translate(10, 12)"/>
      <rect x="404" y="92" width="1112" height="628" rx="12" fill="#172030" stroke="#7A5B3E" stroke-width="13"/>
      <!-- Authentic faint chalk astrophysics notes & Light Cone in far corners -->
      <text x="434" y="138" fill="rgba(246,241,229,0.22)" font-family="Georgia, serif" font-size="24" font-style="italic">Gμν = (8πG/c⁴) Tμν</text>
      <text x="1335" y="138" fill="rgba(246,241,229,0.22)" font-family="Georgia, serif" font-size="22" font-style="italic">rₛ = 2GM / c²</text>
      <!-- Faint Light Cone diagram (bottom-left corner) -->
      <g transform="translate(474, 650)" stroke="rgba(246,241,229,0.18)" stroke-width="2" fill="none">
        <polygon points="-32,-34 32,-34 0,0" fill="rgba(76,201,240,0.06)"/>
        <polygon points="-32,34 32,34 0,0"/>
        <line x1="0" y1="-40" x2="0" y2="40" stroke-dasharray="4 3"/>
      </g>
      <!-- Cosmic Constants Legend (bottom-right corner) -->
      <text x="1165" y="696" fill="rgba(233,196,106,0.34)" font-family="Consolas, monospace" font-size="16">c = 3×10⁸ m/s • G = 6.67×10⁻¹¹ • M☉</text>
      <!-- Chalk tray -->
      <rect x="820" y="720" width="280" height="20" rx="6" fill="#7A5B3E" stroke="#1E1E24" stroke-width="5"/>
      <rect x="865" y="709" width="46" height="11" rx="3" fill="#FAF7F2" stroke="#1E1E24" stroke-width="2"/>
      <rect x="935" y="706" width="60" height="14" rx="3" fill="#E9C46A" stroke="#1E1E24" stroke-width="2"/>
    </svg>

    <!-- BACKGROUND 5: deep_space_stage (dramatic cosmic midnight-navy stage with stars & spotlight) -->
    <svg id="bg_deep_space_stage" class="room-bg" viewBox="0 0 1920 1080">
      <defs>
        <radialGradient id="cosmic_spot" cx="50%" cy="44%" r="62%">
          <stop offset="0%" stop-color="#27385C"/>
          <stop offset="55%" stop-color="#152038"/>
          <stop offset="100%" stop-color="#0B101D"/>
        </radialGradient>
        <radialGradient id="nebula_glow" cx="78%" cy="22%" r="34%">
          <stop offset="0%" stop-color="rgba(106,142,225,0.22)"/>
          <stop offset="100%" stop-color="rgba(106,142,225,0)"/>
        </radialGradient>
      </defs>
      <rect width="1920" height="1080" fill="url(#cosmic_spot)"/>
      <rect width="1920" height="1080" fill="url(#nebula_glow)"/>
      <!-- Twinkling starfield -->
      <g id="space_stars" fill="#FAF7F2">
        <circle cx="165" cy="140" r="3" opacity="0.85"/>
        <circle cx="320" cy="210" r="2.2" opacity="0.65"/>
        <circle cx="490" cy="115" r="3.5" opacity="0.9"/>
        <circle cx="710" cy="165" r="2" opacity="0.55"/>
        <circle cx="1180" cy="135" r="3" opacity="0.8"/>
        <circle cx="1420" cy="195" r="3.8" opacity="0.9" fill="#E9C46A"/>
        <circle cx="1660" cy="125" r="2.8" opacity="0.75"/>
        <circle cx="1790" cy="260" r="3.2" opacity="0.8"/>
        <circle cx="240" cy="430" r="2.4" opacity="0.55"/>
        <circle cx="1710" cy="480" r="2.6" opacity="0.65"/>
        <circle cx="155" cy="690" r="2.2" opacity="0.5"/>
        <circle cx="1765" cy="720" r="2.5" opacity="0.6"/>
      </g>
      <!-- Faint distant ringed planet silhouette -->
      <g id="space_planet" transform="translate(1590, 240)" opacity="0.24">
        <ellipse cx="0" cy="0" rx="115" ry="28" transform="rotate(-16)" fill="none" stroke="#E9C46A" stroke-width="6"/>
        <circle cx="0" cy="0" r="54" fill="#3B5B92"/>
      </g>
      <ellipse cx="960" cy="915" rx="480" ry="44" fill="rgba(233,196,106,0.10)"/>
    </svg>

    <!-- Large Board Dynamic Content (Whiteboard / Cork Pin-Card / Slate Board) -->
    <div id="wb_box">
      <div id="wb_card">
        <div id="cork_pin"></div>
        <img id="wb_img" src=""/>
        <div id="wb_text"></div>
        <div id="wb_sim"></div>
        <div id="wb_chart"></div>
      </div>
    </div>

    <!-- Floating Key Fact Callout for non-board scenes -->
    <div id="fact_callout"></div>

    <!-- Soft floor contact shadows (photo backgrounds only) -->
    <div id="doc_floor_shadow" class="char-floor-shadow"></div>
    <div id="friend_floor_shadow" class="char-floor-shadow"></div>

    <!-- Characters -->
    <svg id="svg_doc" class="puppet" viewBox="0 0 1000 1000">{DOC_SVG_INNER}</svg>
    <svg id="svg_friend" class="puppet" viewBox="0 0 1000 1000">{FRIEND_SVG_INNER}</svg>

    <!-- Interactive Held Props & Laser Pointer Layer (toggled via fx.held_props) -->
    <svg id="char_props_layer" viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:1920px;height:1080px;pointer-events:none;z-index:21;display:none;"></svg>

    <!-- Studio Podcast Microphones Layer (toggled via fx.podcast_mics) -->
    <svg id="podcast_mics_layer" viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:1920px;height:1080px;pointer-events:none;z-index:22;display:none;">
      <defs>
        <filter id="mic_glow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="4.5" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
      </defs>
      <!-- Left Tabletop Studio Condenser Mic (Astro) -->
      <g stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <ellipse cx="755" cy="662" rx="28" ry="8" fill="#334155" stroke-width="4"/>
        <line x1="755" y1="660" x2="764" y2="616" stroke="#475569" stroke-width="8"/>
        <g transform="translate(768, 592) rotate(-14)">
          <rect x="-15" y="-26" width="30" height="52" rx="14" fill="#1E293B" stroke-width="4.5"/>
          <line x1="-10" y1="-10" x2="10" y2="-10" stroke="#64748B" stroke-width="2.5"/>
          <line x1="-10" y1="0" x2="10" y2="0" stroke="#64748B" stroke-width="2.5"/>
          <rect id="mic_led_doc" x="-11" y="12" width="22" height="5.5" rx="2.8" fill="#38BDF8" stroke="none" filter="url(#mic_glow)"/>
        </g>
      </g>
      <!-- Right Tabletop Studio Condenser Mic (Guest) -->
      <g stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
        <ellipse cx="1165" cy="662" rx="28" ry="8" fill="#334155" stroke-width="4"/>
        <line x1="1165" y1="660" x2="1156" y2="616" stroke="#475569" stroke-width="8"/>
        <g transform="translate(1152, 592) rotate(14)">
          <rect x="-15" y="-26" width="30" height="52" rx="14" fill="#1E293B" stroke-width="4.5"/>
          <line x1="-10" y1="-10" x2="10" y2="-10" stroke="#64748B" stroke-width="2.5"/>
          <line x1="-10" y1="0" x2="10" y2="0" stroke="#64748B" stroke-width="2.5"/>
          <rect id="mic_led_friend" x="-11" y="12" width="22" height="5.5" rx="2.8" fill="#FBBF24" stroke="none" filter="url(#mic_glow)"/>
        </g>
      </g>
    </svg>

    <!-- Foreground Cozy Wood Tea Table + Ceramic Mugs + Animated Steam -->
    <svg id="fg_tea_table" viewBox="0 0 1920 1080">
      <ellipse cx="965" cy="952" rx="330" ry="26" fill="rgba(40,30,18,0.16)"/>
      <g stroke="#1E1E24" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 738 712 L 740 946 Q 752 952 764 946 L 764 712 Z" fill="#A97E54"/>
        <path d="M 804 712 L 806 846 Q 815 851 824 846 L 824 712 Z" fill="#9A7048"/>
        <path d="M 1114 712 L 1116 846 Q 1125 851 1134 846 L 1134 712 Z" fill="#9A7048"/>
        <path d="M 1168 712 L 1170 946 Q 1182 952 1194 946 L 1194 712 Z" fill="#A97E54"/>
        <polygon points="764,612 1168,612 1244,686 694,686" fill="#C89F74"/>
        <rect x="694" y="686" width="550" height="28" rx="4" fill="#B5895D"/>
      </g>
      <g stroke="#1E1E24" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 792 606 C 764 606 764 644 794 644" fill="none" stroke-width="7"/>
        <path d="M 792 592 L 800 656 Q 828 666 854 656 L 862 592 Z" fill="#D4A373"/>
        <ellipse cx="827" cy="592" rx="35" ry="10" fill="#FAF7F2"/>
        <ellipse cx="827" cy="593" rx="26" ry="5" fill="#3D2B1F" stroke="none"/>
      </g>
      <g stroke="#1E1E24" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 1132 604 C 1160 604 1160 642 1130 642" fill="none" stroke-width="7"/>
        <path d="M 1062 590 L 1070 654 Q 1098 664 1124 654 L 1132 590 Z" fill="#3A7CA5"/>
        <ellipse cx="1097" cy="590" rx="35" ry="10" fill="#FAF7F2"/>
        <ellipse cx="1097" cy="591" rx="26" ry="5" fill="#3D2B1F" stroke="none"/>
      </g>
      <g id="tea_steam" fill="none" stroke="rgba(90,80,70,0.45)" stroke-width="4.5" stroke-linecap="round"></g>
    </svg>

    <div id="paper_overlay"></div>

    <!-- Optional Pop-up Doodle Accent -->
    <div id="prop_popup"></div>
    <!-- High-CTR Thumbnail Background Layer (behind puppets) -->
    <div id="ctr_thumb_bg"></div>
  </div>

  <!-- Fixed Screen-Space HUD Layer (stays 100% inside frame even during camera zooms!) -->
  <div id="hud_layer">
    <!-- Interactive Myth vs. Reality / Quick Quiz Retention Card -->
    <div id="quiz_card_overlay"></div>

    <!-- High-CTR YouTube Thumbnail Typography Layer -->
    <div id="ctr_thumb_hud">
      <div id="ctr_pill" class="ctr-pill">ASTROLAB</div>
      <div id="ctr_headline" class="ctr-headline">TIME STOPS?</div>
      <div id="ctr_sub" class="ctr-sub">The Physics Nobody Explains</div>
    </div>
    <!-- Top University Chapter Progress Bar -->
    <div id="chapter_bar"></div>

    <!-- Academic Citation Reference Footnote -->
    <div id="citation_badge"></div>

    <!-- Documentary Lower-Third Nameplate -->
    <div id="doc_nameplate">
      <div id="np_bar"></div>
      <div id="np_body">
        <div id="np_name">ASTRO</div>
        <div id="np_role">Space Documentary Host</div>
      </div>
    </div>

    <!-- Transparent Animated Captions -->
    <div id="caption_bar"></div>

    <!-- Documentary Episode Title / Chapter Divider Card -->
    <div id="title_card_layer">
      <svg style="position:absolute;inset:0;width:1920px;height:1080px;pointer-events:none" viewBox="0 0 1920 1080">
        <g id="tc_stars" fill="#FAF7F2">
          <circle cx="210" cy="180" r="3.5" opacity="0.85"/>
          <circle cx="430" cy="120" r="2.5" opacity="0.65"/>
          <circle cx="720" cy="160" r="3" opacity="0.75"/>
          <circle cx="1290" cy="140" r="3.5" opacity="0.85" fill="#E9C46A"/>
          <circle cx="1540" cy="210" r="2.8" opacity="0.7"/>
          <circle cx="1720" cy="340" r="3.2" opacity="0.8"/>
          <circle cx="280" cy="820" r="3" opacity="0.65"/>
          <circle cx="1630" cy="850" r="3.5" opacity="0.75" fill="#E9C46A"/>
        </g>
        <g id="tc_planet" transform="translate(1540, 250)" opacity="0.34">
          <ellipse cx="0" cy="0" rx="150" ry="36" transform="rotate(-18)" fill="none" stroke="#E9C46A" stroke-width="7"/>
          <circle cx="0" cy="0" r="70" fill="#3B5B92"/>
        </g>
      </svg>
      <div id="tc_badge">ASTROLAB DOCUMENTARIES</div>
      <div id="tc_title">EXPLORING THE COSMOS</div>
      <div id="tc_rule"></div>
      <div id="tc_sub">Astrophysics &amp; Astronomy Explained</div>
    </div>

    <!-- Closing University Concept Recap Card -->
    <div id="summary_card_layer">
      <div id="sum_badge">KEY CONCEPTS &amp; EQUATIONS RECAP</div>
      <div id="sum_title">EPISODE SUMMARY</div>
      <div id="sum_items"></div>
    </div>

    <!-- YouTube End Screen Outro Layer -->
    <div id="end_screen_layer">
      <div class="es-badge">NEXT ON ASTROLAB</div>
      <div id="es_hook" class="es-hook">WAIT... WHAT HAPPENS WHEN TWO BLACK HOLES COLLIDE?</div>
      <div class="es-grid">
        <div class="es-card">
          <div class="es-card-lbl">WATCH NEXT</div>
          <div class="es-card-sub">Place YouTube Video Element Here</div>
        </div>
        <div class="es-sub-ring">
          <div style="font-size:48px">🚀</div>
          <div class="es-sub-txt">SUBSCRIBE</div>
        </div>
        <div class="es-card">
          <div class="es-card-lbl">BEST FOR YOU</div>
          <div class="es-card-sub">Place YouTube Playlist / Video Here</div>
        </div>
      </div>
      <div class="es-footer">AstroLab Studio • Astrophysics &amp; Space Documentaries</div>
    </div>
  </div>
<script>
{PUPPET_JS_ENGINE}

const ASTROLAB_ALLOW_CUSTOM_SIM = {allow_custom_sim_js};
function escapeHtml(value) {{
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({{"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}}[ch]));
}}

function renderLatexExpr(expr) {{
  let s = expr.trim();
  const sym = [
    ["\\\\gamma", "γ"], ["\\\\alpha", "α"], ["\\\\beta", "β"], ["\\\\delta", "δ"], ["\\\\Delta", "Δ"],
    ["\\\\lambda", "λ"], ["\\\\pi", "π"], ["\\\\mu", "μ"], ["\\\\nu", "ν"], ["\\\\omega", "ω"],
    ["\\\\Omega", "Ω"], ["\\\\Sigma", "Σ"], ["\\\\theta", "θ"], ["\\\\phi", "φ"], ["\\\\rho", "ρ"],
    ["\\\\infty", "∞"], ["\\\\approx", "≈"], ["\\\\propto", "∝"], ["\\\\le", "≤"], ["\\\\ge", "≥"],
    ["\\\\times", "×"], ["\\\\cdot", "·"], ["\\\\pm", "±"], ["\\\\to", "→"], ["\\\\neq", "≠"],
    ["\\\\odot", "☉"], ["\\\\,", " "]
  ];
  for (const [k, v] of sym) {{
    s = s.split(k).join(v);
  }}
  // Nested/simple \\frac{{a}}{{b}} and \\sqrt{{x}}
  for (let pass = 0; pass < 3; pass++) {{
    s = s.replace(/\\\\frac\\{{([^{{}}]+)\\}}\\{{([^{{}}]+)\\}}/g, '<span class="math-frac"><span class="math-num">$1</span><span class="math-den">$2</span></span>');
    s = s.replace(/\\\\sqrt\\{{([^{{}}]+)\\}}/g, '<span class="math-sqrt"><span class="math-sqrt-rad">√</span><span class="math-sqrt-body">$1</span></span>');
  }}
  s = s.replace(/\\^\\{{([^{{}}]+)\\}}/g, '<sup>$1</sup>').replace(/\\^([A-Za-z0-9\\-\\+])/g, '<sup>$1</sup>');
  s = s.replace(/_\\{{([^{{}}]+)\\}}/g, '<sub>$1</sub>').replace(/_([A-Za-z0-9]+)/g, '<sub>$1</sub>');
  return s;
}}

function formatHighlights(text) {{
  let out = escapeHtml(text).replace(/\\$\\$([^$]+)\\$\\$/g, (_, eq) => `<div class="math-block">${{renderLatexExpr(eq)}}</div>`);
  out = out.replace(/\\$([^$]+)\\$/g, (_, eq) => `<span class="math-inline">${{renderLatexExpr(eq)}}</span>`);
  out = out.replace(/\\[\\[([^\\]]+)\\]\\]/g, '<span class="wb-hl">$1</span>');
  return out;
}}

function renderBoardSimSVG(kind, t) {{
  if (kind === "black_hole_sim") {{
    const rot = (t * 48) % 360;
    const pulse = 1 + 0.04 * Math.sin(t * 4);
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <defs>
        <radialGradient id="bh_glow" cx="50%" cy="50%" r="50%">
          <stop offset="28%" stop-color="#000000"/>
          <stop offset="52%" stop-color="rgba(244,162,97,0.85)"/>
          <stop offset="76%" stop-color="rgba(233,196,106,0.28)"/>
          <stop offset="100%" stop-color="rgba(233,196,106,0)"/>
        </radialGradient>
      </defs>
      <circle cx="320" cy="126" r="${{(108 * pulse).toFixed(1)}}" fill="url(#bh_glow)"/>
      <ellipse cx="320" cy="126" rx="190" ry="44" transform="rotate(-10 320 126)" fill="none" stroke="#F4A261" stroke-width="14" opacity="0.82"/>
      <ellipse cx="320" cy="126" rx="154" ry="34" transform="rotate(-10 320 126)" fill="none" stroke="#FFE66D" stroke-width="5" stroke-dasharray="28 16" stroke-dashoffset="${{(-rot * 1.4).toFixed(1)}}"/>
      <circle cx="320" cy="126" r="70" fill="none" stroke="#4CC9F0" stroke-width="3" stroke-dasharray="7 6" opacity="0.85"/>
      <circle cx="320" cy="126" r="48" fill="#05070D" stroke="#FFE66D" stroke-width="3.5"/>
      <path d="M 134 148 Q 320 184 506 106" fill="none" stroke="#FFE66D" stroke-width="6" stroke-linecap="round"/>
      <text x="415" y="64" fill="#4CC9F0" font-family="Segoe UI, Arial" font-size="18" font-weight="700">Photon Sphere (1.5 rₛ)</text>
      <line x1="382" y1="88" x2="410" y2="66" stroke="#4CC9F0" stroke-width="2.5"/>
      <text x="48" y="218" fill="#FFE66D" font-family="Segoe UI, Arial" font-size="18" font-weight="700">Accretion Disk</text>
      <line x1="176" y1="208" x2="215" y2="164" stroke="#FFE66D" stroke-width="2.5"/>
      <text x="430" y="216" fill="#FAF7F2" font-family="Segoe UI, Arial" font-size="18" font-weight="700">Event Horizon (rₛ)</text>
      <line x1="362" y1="154" x2="424" y2="206" stroke="#FAF7F2" stroke-width="2.5"/>
    </svg>`;
  }}
  if (kind === "spacetime_well") {{
    const ang = t * 1.8;
    const ox = 320 + Math.cos(ang) * 145;
    const oy = 96 + Math.sin(ang) * 34;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <g stroke="#4CC9F0" stroke-width="2.2" fill="none" opacity="0.72">
        <path d="M 60 72 Q 200 74 260 118 Q 320 226 380 118 Q 440 74 580 72"/>
        <path d="M 90 108 Q 210 110 272 152 Q 320 232 368 152 Q 430 110 550 108"/>
        <path d="M 130 144 Q 230 146 286 184 Q 320 236 354 184 Q 410 146 510 144"/>
        <ellipse cx="320" cy="86" rx="225" ry="38" opacity="0.45"/>
        <ellipse cx="320" cy="116" rx="150" ry="26" opacity="0.62"/>
        <ellipse cx="320" cy="154" rx="82" ry="16" opacity="0.80"/>
        <ellipse cx="320" cy="196" rx="34" ry="8" opacity="0.92"/>
      </g>
      <circle cx="320" cy="116" r="28" fill="#E9C46A" stroke="#1E1E24" stroke-width="4"/>
      <circle cx="${{ox.toFixed(1)}}" cy="${{oy.toFixed(1)}}" r="10" fill="#60A5FA" stroke="#FAF7F2" stroke-width="2.5"/>
      <text x="64" y="226" fill="#4CC9F0" font-family="Segoe UI, Arial" font-size="18" font-weight="700">Spacetime Curvature Grid (General Relativity)</text>
    </svg>`;
  }}
  if (kind === "kepler_orbit") {{
    const M = t * 1.65;
    const e = 0.55;
    const E = M + e * Math.sin(M);
    const px = 320 + 185 * (Math.cos(E) - e) + 75;
    const py = 124 + 86 * Math.sin(E);
    const vx = -Math.sin(E) * 44;
    const vy = Math.cos(E) * 28;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <ellipse cx="395" cy="124" rx="185" ry="86" fill="none" stroke="rgba(250,247,242,0.55)" stroke-width="3" stroke-dasharray="8 6"/>
      <line x1="293" y1="124" x2="${{px.toFixed(1)}}" y2="${{py.toFixed(1)}}" stroke="#4CC9F0" stroke-width="2.5" stroke-dasharray="5 4"/>
      <circle cx="293" cy="124" r="24" fill="#FFE66D" stroke="#F4A261" stroke-width="5"/>
      <circle cx="${{px.toFixed(1)}}" cy="${{py.toFixed(1)}}" r="12" fill="#60A5FA" stroke="#FAF7F2" stroke-width="3"/>
      <line x1="${{px.toFixed(1)}}" y1="${{py.toFixed(1)}}" x2="${{(px + vx).toFixed(1)}}" y2="${{(py + vy).toFixed(1)}}" stroke="#E76F51" stroke-width="4.5" stroke-linecap="round"/>
      <text x="58" y="44" fill="#FFE66D" font-family="Segoe UI, Arial" font-size="18" font-weight="700">Kepler's 2nd Law: Faster at Perihelion</text>
      <text x="275" y="172" fill="#FFE66D" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Focus</text>
    </svg>`;
  }}
  if (kind === "doppler_wave") {{
    const phase = (t * 2.2) % 1.0;
    let rings = "";
    for (let i = 0; i < 6; i++) {{
      const age = (i + phase) / 6;
      const cx = 220 + (1 - age) * 180;
      const r = 18 + age * 150;
      const col = age < 0.5 ? "#60A5FA" : "#F87171";
      rings += `<circle cx="${{cx.toFixed(1)}}" cy="126" r="${{r.toFixed(1)}}" fill="none" stroke="${{col}}" stroke-width="3" opacity="${{(1 - age * 0.72).toFixed(2)}}"/>`;
    }}
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      ${{rings}}
      <circle cx="400" cy="126" r="16" fill="#FFE66D" stroke="#FAF7F2" stroke-width="3"/>
      <text x="48" y="44" fill="#F87171" font-family="Segoe UI, Arial" font-size="20" font-weight="800">← REDSHIFT (λ stretched)</text>
      <text x="385" y="44" fill="#60A5FA" font-family="Segoe UI, Arial" font-size="20" font-weight="800">BLUESHIFT (λ compressed) →</text>
    </svg>`;
  }}
  if (kind === "cosmic_scale") {{
    const p = 1 + 0.04 * Math.sin(t * 3.5);
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <circle cx="95" cy="128" r="14" fill="#60A5FA" stroke="#FAF7F2" stroke-width="2.5"/>
      <text x="95" y="176" text-anchor="middle" fill="#FAF7F2" font-family="Segoe UI, Arial" font-size="17" font-weight="700">Earth</text>
      <circle cx="245" cy="128" r="36" fill="#FFE66D" stroke="#F4A261" stroke-width="4"/>
      <text x="245" y="196" text-anchor="middle" fill="#FFE66D" font-family="Segoe UI, Arial" font-size="17" font-weight="700">Sun (1 M☉)</text>
      <circle cx="420" cy="128" r="${{(18 * p).toFixed(1)}}" fill="#4CC9F0" stroke="#FAF7F2" stroke-width="3"/>
      <ellipse cx="420" cy="128" rx="46" ry="12" transform="rotate(-24 420 128)" fill="none" stroke="#4CC9F0" stroke-width="2.5"/>
      <text x="420" y="196" text-anchor="middle" fill="#4CC9F0" font-family="Segoe UI, Arial" font-size="17" font-weight="700">Neutron Star (20 km)</text>
      <circle cx="565" cy="128" r="28" fill="#05070D" stroke="#F4A261" stroke-width="4.5"/>
      <text x="565" y="196" text-anchor="middle" fill="#F4A261" font-family="Segoe UI, Arial" font-size="17" font-weight="700">Black Hole</text>
    </svg>`;
  }}
  if (kind === "wormhole_bridge") {{
    const pulseX = 110 + ((t * 145) % 420);
    const rot = (t * 60) % 360;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <g stroke="#4CC9F0" stroke-width="2.4" fill="none" opacity="0.78">
        <path d="M 70 50 Q 220 55 270 105 L 370 105 Q 420 55 570 50"/>
        <path d="M 70 200 Q 220 195 270 145 L 370 145 Q 420 195 570 200"/>
        <ellipse cx="110" cy="125" rx="28" ry="74"/>
        <ellipse cx="530" cy="125" rx="28" ry="74"/>
        <ellipse cx="265" cy="125" rx="14" ry="24" stroke="#E9C46A" stroke-dasharray="6 4" stroke-dashoffset="${{(-rot).toFixed(1)}}"/>
        <ellipse cx="375" cy="125" rx="14" ry="24" stroke="#E9C46A" stroke-dasharray="6 4" stroke-dashoffset="${{(rot).toFixed(1)}}"/>
      </g>
      <line x1="110" y1="125" x2="530" y2="125" stroke="rgba(233,196,106,0.35)" stroke-width="4" stroke-dasharray="8 6"/>
      <circle cx="${{pulseX.toFixed(1)}}" cy="125" r="9" fill="#FFE66D" stroke="#FFFFFF" stroke-width="3"/>
      <text x="320" y="34" text-anchor="middle" fill="#E9C46A" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Einstein-Rosen Bridge (Wormhole Throat)</text>
      <text x="110" y="230" text-anchor="middle" fill="#60A5FA" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Region A</text>
      <text x="530" y="230" text-anchor="middle" fill="#60A5FA" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Region B (Light-Years Away)</text>
    </svg>`;
  }}
  if (kind === "gravitational_waves") {{
    const ang = t * 3.4;
    const x1 = 320 + Math.cos(ang) * 38, y1 = 122 + Math.sin(ang) * 20;
    const x2 = 320 - Math.cos(ang) * 38, y2 = 122 - Math.sin(ang) * 20;
    const ph = (t * 1.4) % 1.0;
    let waves = "";
    for (let i = 0; i < 5; i++) {{
      const a = (i + ph) / 5;
      waves += `<ellipse cx="320" cy="122" rx="${{(58 + a * 225).toFixed(1)}}" ry="${{(28 + a * 92).toFixed(1)}}" fill="none" stroke="#38BDF8" stroke-width="3" opacity="${{(1 - a * 0.82).toFixed(2)}}"/>`;
    }}
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      ${{waves}}
      <circle cx="${{x1.toFixed(1)}}" cy="${{y1.toFixed(1)}}" r="16" fill="#05070D" stroke="#F4A261" stroke-width="3.5"/>
      <circle cx="${{x2.toFixed(1)}}" cy="${{y2.toFixed(1)}}" r="14" fill="#05070D" stroke="#FFE66D" stroke-width="3.5"/>
      <text x="320" y="234" text-anchor="middle" fill="#38BDF8" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Binary Black Hole Merger • LIGO Spacetime Ripples</text>
    </svg>`;
  }}
  if (kind === "time_dilation_clocks") {{
    const fastA = (t * 180) % 360;
    const slowA = (t * 28) % 360;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <g transform="translate(175, 112)">
        <circle cx="0" cy="0" r="66" fill="#0F172A" stroke="#38BDF8" stroke-width="5"/>
        <line x1="0" y1="0" x2="0" y2="-46" stroke="#FAF7F2" stroke-width="5" stroke-linecap="round" transform="rotate(${{fastA.toFixed(1)}})"/>
        <circle cx="0" cy="0" r="6" fill="#38BDF8"/>
        <text x="0" y="96" text-anchor="middle" fill="#38BDF8" font-family="Segoe UI, Arial" font-size="17" font-weight="800">EARTH CLOCK (Fast: 1.00s)</text>
      </g>
      <text x="320" y="120" text-anchor="middle" fill="#E9C46A" font-family="Segoe UI, Arial" font-size="28" font-weight="900">vs.</text>
      <g transform="translate(465, 112)">
        <circle cx="0" cy="0" r="66" fill="#0F172A" stroke="#F4A261" stroke-width="5"/>
        <line x1="0" y1="0" x2="0" y2="-46" stroke="#FFE66D" stroke-width="5" stroke-linecap="round" transform="rotate(${{slowA.toFixed(1)}})"/>
        <circle cx="0" cy="0" r="6" fill="#F4A261"/>
        <text x="0" y="96" text-anchor="middle" fill="#F4A261" font-family="Segoe UI, Arial" font-size="17" font-weight="800">NEAR BLACK HOLE (Slow: 0.15s)</text>
      </g>
    </svg>`;
  }}
  if (kind === "quantum_entanglement") {{
    const spin = Math.sin(t * 3.0) >= 0 ? 1 : -1;
    const waveOffset = (t * 110) % 40;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <path d="M 150 118 Q 235 76 320 118 T 490 118" fill="none" stroke="#A78BFA" stroke-width="4" stroke-dasharray="12 8" stroke-dashoffset="${{(-waveOffset).toFixed(1)}}"/>
      <circle cx="150" cy="118" r="40" fill="rgba(56,189,248,0.2)" stroke="#38BDF8" stroke-width="4"/>
      <line x1="150" y1="${{spin > 0 ? 142 : 94}}" x2="150" y2="${{spin > 0 ? 94 : 142}}" stroke="#FFE66D" stroke-width="6" stroke-linecap="round"/>
      <polygon points="150,${{spin > 0 ? 84 : 152}} 140,${{spin > 0 ? 102 : 134}} 160,${{spin > 0 ? 102 : 134}}" fill="#FFE66D"/>
      <circle cx="490" cy="118" r="40" fill="rgba(244,114,182,0.2)" stroke="#F472B6" stroke-width="4"/>
      <line x1="490" y1="${{spin > 0 ? 94 : 142}}" x2="490" y2="${{spin > 0 ? 142 : 94}}" stroke="#34D399" stroke-width="6" stroke-linecap="round"/>
      <polygon points="490,${{spin > 0 ? 152 : 84}} 480,${{spin > 0 ? 134 : 102}} 500,${{spin > 0 ? 134 : 102}}" fill="#34D399"/>
      <text x="320" y="42" text-anchor="middle" fill="#C4B5FD" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Quantum Entanglement (Instant Spin Correlation)</text>
      <text x="150" y="192" text-anchor="middle" fill="#38BDF8" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Particle A (${{spin > 0 ? "SPIN UP ↑" : "SPIN DOWN ↓"}})</text>
      <text x="490" y="192" text-anchor="middle" fill="#F472B6" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Particle B (${{spin > 0 ? "SPIN DOWN ↓" : "SPIN UP ↑"}})</text>
    </svg>`;
  }}
  if (kind === "double_slit") {{
    const ph = (t * 1.8) % 1.0;
    let arcs = "";
    for (let i = 0; i < 5; i++) {{
      const r = 18 + ((i + ph) / 5) * 195;
      const op = (1 - r / 230).toFixed(2);
      arcs += `<circle cx="240" cy="92" r="${{r.toFixed(1)}}" fill="none" stroke="#38BDF8" stroke-width="2.5" opacity="${{op}}"/>`;
      arcs += `<circle cx="240" cy="158" r="${{r.toFixed(1)}}" fill="none" stroke="#38BDF8" stroke-width="2.5" opacity="${{op}}"/>`;
    }}
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <line x1="70" y1="125" x2="225" y2="125" stroke="#FFE66D" stroke-width="4" stroke-dasharray="10 6"/>
      <rect x="234" y="25" width="12" height="52" fill="#94A3B8"/>
      <rect x="234" y="106" width="12" height="38" fill="#94A3B8"/>
      <rect x="234" y="172" width="12" height="52" fill="#94A3B8"/>
      <g clip-path="inset(0 0 0 244px)">${{arcs}}</g>
      <rect x="520" y="25" width="14" height="200" rx="4" fill="#1E293B" stroke="#4CC9F0" stroke-width="2.5"/>
      <rect x="522" y="54" width="10" height="18" fill="#FFE66D" opacity="0.65"/>
      <rect x="522" y="92" width="10" height="22" fill="#FFE66D" opacity="0.9"/>
      <rect x="522" y="116" width="10" height="26" fill="#FFE66D"/>
      <rect x="522" y="148" width="10" height="22" fill="#FFE66D" opacity="0.9"/>
      <rect x="522" y="184" width="10" height="18" fill="#FFE66D" opacity="0.65"/>
      <text x="320" y="242" text-anchor="middle" fill="#FAF7F2" font-family="Segoe UI, Arial" font-size="16" font-weight="700">Double-Slit Wave Interference Pattern</text>
    </svg>`;
  }}
  if (kind === "pulsar_beam") {{
    const rot = (t * 95) % 360;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <g transform="translate(320, 122) rotate(${{rot.toFixed(1)}})">
        <polygon points="0,-16 -26,-165 26,-165" fill="rgba(56,189,248,0.45)"/>
        <polygon points="0,16 -26,165 26,165" fill="rgba(56,189,248,0.45)"/>
        <ellipse cx="-52" cy="0" rx="48" ry="68" fill="none" stroke="#A78BFA" stroke-width="2.5" stroke-dasharray="6 5"/>
        <ellipse cx="52" cy="0" rx="48" ry="68" fill="none" stroke="#A78BFA" stroke-width="2.5" stroke-dasharray="6 5"/>
        <circle cx="0" cy="0" r="22" fill="#E0F2FE" stroke="#38BDF8" stroke-width="5"/>
      </g>
      <text x="320" y="236" text-anchor="middle" fill="#38BDF8" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Spinning Neutron Star Pulsar (Relativistic Jets)</text>
    </svg>`;
  }}
  if (kind === "supernova_collapse") {{
    const cyc = (t * 0.55) % 1.0;
    const r = cyc < 0.3 ? (62 - cyc * 140) : (20 + (cyc - 0.3) * 260);
    const op = cyc < 0.3 ? 0.95 : Math.max(0.15, 1.0 - (cyc - 0.3) * 1.1);
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <circle cx="320" cy="120" r="${{r.toFixed(1)}}" fill="rgba(244,162,97,0.28)" stroke="#F97316" stroke-width="6" opacity="${{op.toFixed(2)}}"/>
      <circle cx="320" cy="120" r="${{(r * 0.62).toFixed(1)}}" fill="none" stroke="#FFE66D" stroke-width="3.5" opacity="${{op.toFixed(2)}}"/>
      <circle cx="320" cy="120" r="14" fill="#FFFFFF" stroke="#38BDF8" stroke-width="4"/>
      <text x="320" y="234" text-anchor="middle" fill="#FBBF24" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Core-Collapse Supernova Shockwave</text>
    </svg>`;
  }}
  if (kind === "big_bang_inflation") {{
    const sc = 0.25 + ((t * 0.45) % 1.0) * 1.45;
    const pts = [[-110,-48],[-40,56],[52,-60],[120,38],[-140,22],[95,-14],[14,72],[-75,-64]];
    const gals = pts.map(([x,y]) => `<circle cx="${{(320+x*sc).toFixed(1)}}" cy="${{(118+y*sc).toFixed(1)}}" r="6" fill="#FFE66D" stroke="#38BDF8" stroke-width="2"/>`).join("");
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <circle cx="320" cy="118" r="${{(22 * sc).toFixed(1)}}" fill="rgba(255,230,109,0.22)" stroke="#F4A261" stroke-width="2"/>
      ${{gals}}
      <text x="320" y="234" text-anchor="middle" fill="#FFE66D" font-family="Segoe UI, Arial" font-size="18" font-weight="800">Cosmic Inflation &amp; Expanding Space</text>
    </svg>`;
  }}
  if (kind === "dark_matter_halo") {{
    const rot = (t * 36) % 360;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <circle cx="230" cy="122" r="98" fill="rgba(167,139,250,0.18)" stroke="#A78BFA" stroke-width="3" stroke-dasharray="10 6"/>
      <g transform="translate(230, 122) rotate(${{rot.toFixed(1)}})">
        <ellipse cx="0" cy="0" rx="70" ry="22" fill="none" stroke="#38BDF8" stroke-width="5"/>
        <ellipse cx="0" cy="0" rx="52" ry="16" transform="rotate(60)" fill="none" stroke="#FFE66D" stroke-width="4"/>
        <circle cx="0" cy="0" r="14" fill="#FFFFFF"/>
      </g>
      <path d="M 380 184 L 380 62 L 600 62" fill="none" stroke="#94A3B8" stroke-width="2.5" transform="scale(1,1)"/>
      <line x1="380" y1="184" x2="600" y2="184" stroke="#94A3B8" stroke-width="2.5"/>
      <path d="M 380 184 Q 425 88 595 92" fill="none" stroke="#A78BFA" stroke-width="4.5"/>
      <path d="M 380 184 Q 425 96 595 162" fill="none" stroke="#F87171" stroke-width="3" stroke-dasharray="7 5"/>
      <text x="490" y="82" text-anchor="middle" fill="#A78BFA" font-family="Segoe UI, Arial" font-size="14" font-weight="800">Observed (Dark Matter)</text>
      <text x="515" y="152" text-anchor="middle" fill="#F87171" font-family="Segoe UI, Arial" font-size="14" font-weight="700">Expected</text>
      <text x="230" y="236" text-anchor="middle" fill="#C4B5FD" font-family="Segoe UI, Arial" font-size="16" font-weight="800">Dark Matter Halo</text>
    </svg>`;
  }}
  if (kind === "hawking_radiation") {{
    const p = (t * 0.75) % 1.0;
    const escX = 372 + p * 185, escY = 122 - p * 54;
    const fallX = 362 - p * 48, fallY = 122 + p * 12;
    return `<svg width="640" height="250" viewBox="0 0 640 250">
      <circle cx="290" cy="122" r="82" fill="none" stroke="#4CC9F0" stroke-width="3" stroke-dasharray="8 6"/>
      <circle cx="290" cy="122" r="64" fill="#05070D" stroke="#F4A261" stroke-width="4.5"/>
      <circle cx="${{escX.toFixed(1)}}" cy="${{escY.toFixed(1)}}" r="9" fill="#34D399" stroke="#FFFFFF" stroke-width="2.5"/>
      <circle cx="${{fallX.toFixed(1)}}" cy="${{fallY.toFixed(1)}}" r="8" fill="#F87171" opacity="${{(1 - p * 0.8).toFixed(2)}}"/>
      <text x="485" y="54" text-anchor="middle" fill="#34D399" font-family="Segoe UI, Arial" font-size="16" font-weight="800">Escaping Photon (+E)</text>
      <text x="290" y="230" text-anchor="middle" fill="#F4A261" font-family="Segoe UI, Arial" font-size="17" font-weight="800">Hawking Radiation at the Event Horizon</text>
    </svg>`;
  }}
  return "";
}}

let _trustedSimCacheSrc = "";
let _trustedSimCacheFn = null;
function renderTrustedBoardSim(code, t) {{
  if (!code || !code.trim()) return "";
  try {{
    if (code !== _trustedSimCacheSrc) {{
      _trustedSimCacheSrc = code;
      _trustedSimCacheFn = new Function("t", code);
    }}
    const out = _trustedSimCacheFn ? _trustedSimCacheFn(t) : "";
    if (typeof out === "string" && out.includes("<svg")) return out;
  }} catch (e) {{}}
  return "";
}}

let _customSimCacheSrc = "";
let _customSimCacheFn = null;
let _customSimWarned = false;
function renderCustomBoardSim(code, t) {{
  if (!code || !code.trim()) return "";
  if (!ASTROLAB_ALLOW_CUSTOM_SIM) {{
    if (!_customSimWarned) {{
      _customSimWarned = true;
      console.warn("[AstroLab] custom_sim_code ignored: set ASTROLAB_ALLOW_CUSTOM_SIM=1 to allow executing storyboard JavaScript.");
    }}
    return "";
  }}
  try {{
    if (code !== _customSimCacheSrc) {{
      _customSimCacheSrc = code;
      _customSimCacheFn = new Function("t", code);
    }}
    const out = _customSimCacheFn ? _customSimCacheFn(t) : "";
    if (typeof out === "string" && out.includes("<svg")) return out;
  }} catch (e) {{}}
  return "";
}}

function renderPropIconSVG(kind) {{
  if (kind === "idea") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <g stroke="#1E1E24" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round">
        <line x1="50" y1="8" x2="50" y2="17" stroke="#E9C46A"/>
        <line x1="18" y1="22" x2="25" y2="29" stroke="#E9C46A"/>
        <line x1="82" y1="22" x2="75" y2="29" stroke="#E9C46A"/>
        <path d="M 32 52 C 28 36 38 22 50 22 C 62 22 72 36 68 52 C 64 60 60 64 59 72 L 41 72 C 40 64 36 60 32 52 Z" fill="#FFE66D"/>
        <rect x="41" y="72" width="18" height="10" rx="3" fill="#CBD5E1"/>
        <path d="M 44 82 L 56 82 L 53 89 L 47 89 Z" fill="#64748B"/>
      </g>
    </svg>`;
  }}
  if (kind === "alert") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <g stroke="#1E1E24" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
        <rect x="42" y="14" width="16" height="46" rx="8" fill="#E63946"/>
        <circle cx="50" cy="76" r="9.5" fill="#E63946"/>
      </g>
    </svg>`;
  }}
  if (kind === "black_hole") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <ellipse cx="50" cy="52" rx="42" ry="14" transform="rotate(-16 50 52)" fill="none" stroke="#F4A261" stroke-width="8"/>
      <circle cx="50" cy="50" r="22" fill="#0B101D" stroke="#E9C46A" stroke-width="5"/>
      <path d="M 14 60 Q 50 74 86 44" fill="none" stroke="#FFE66D" stroke-width="5" stroke-linecap="round"/>
    </svg>`;
  }}
  if (kind === "rocket") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <g transform="rotate(28 50 50)" stroke="#1E1E24" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
        <path d="M 50 12 C 64 26 66 52 62 70 L 38 70 C 34 52 36 26 50 12 Z" fill="#FAF7F2"/>
        <path d="M 38 56 L 24 72 L 38 70 Z" fill="#E76F51"/>
        <path d="M 62 56 L 76 72 L 62 70 Z" fill="#E76F51"/>
        <circle cx="50" cy="40" r="9" fill="#4CC9F0"/>
        <path d="M 42 72 Q 50 92 58 72 Z" fill="#F4A261"/>
      </g>
    </svg>`;
  }}
  if (kind === "clock") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <g stroke="#1E1E24" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="50" cy="52" r="34" fill="#E8EEF7"/>
        <line x1="50" y1="52" x2="50" y2="30"/>
        <line x1="50" y1="52" x2="68" y2="58" stroke="#E76F51"/>
        <circle cx="50" cy="52" r="4.5" fill="#1E1E24"/>
      </g>
    </svg>`;
  }}
  if (kind === "atom") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <ellipse cx="50" cy="50" rx="38" ry="15" transform="rotate(30 50 50)" fill="none" stroke="#3B5B92" stroke-width="5"/>
      <ellipse cx="50" cy="50" rx="38" ry="15" transform="rotate(-30 50 50)" fill="none" stroke="#3B5B92" stroke-width="5"/>
      <ellipse cx="50" cy="50" rx="38" ry="15" transform="rotate(90 50 50)" fill="none" stroke="#4CC9F0" stroke-width="5"/>
      <circle cx="50" cy="50" r="10" fill="#E9C46A" stroke="#1E1E24" stroke-width="4"/>
    </svg>`;
  }}
  if (kind === "mind_blown") {{
    return `<svg width="106" height="106" viewBox="0 0 100 100">
      <polygon points="50,8 61,32 88,24 72,48 92,66 64,66 60,92 44,70 18,78 30,52 12,34 38,34"
               fill="#FFE66D" stroke="#E76F51" stroke-width="5.5" stroke-linejoin="round"/>
      <circle cx="50" cy="50" r="10" fill="#E63946"/>
    </svg>`;
  }}
  return "";
}}

// ---- Cinematic photographic background (one scene image at a time) ----
// Embedded by build_stage_html(background=...) or injected per clip by the
// renderer via setBackgroundImage. applyFrame only shows the photo when its
// name matches the frame's normalized background; otherwise the SVG room
// for that background is the fallback.
window._photoBgName = "";
window._photoBgTheme = "cosmic";
(function initPhotoBg() {{
  const img = el("photo_bg");
  if (img && img.getAttribute("src") && img.dataset.bgName) {{
    window._photoBgName = img.dataset.bgName;
    window._photoBgTheme = img.dataset.bgTheme === "paper" ? "paper" : "cosmic";
  }}
}})();
window.setBackgroundImage = async function(uri, name, theme) {{
  const img = el("photo_bg");
  if (!img) return;
  window._photoBgName = uri ? (name || "") : "";
  window._photoBgTheme = theme === "paper" ? "paper" : "cosmic";
  if (img.getAttribute("src") !== (uri || "")) {{
    img.src = uri || "";
    if (uri) {{ try {{ await img.decode(); }} catch (e) {{ /* show as-is */ }} }}
  }}
}};

window.applyFrame = async function(frame) {{
  const mode = frame.mode || "two_shot";
  const tNow = frame.t || 0;

  // Documentary Title Card / Chapter Card / Summary Recap Card Modes
  const tcLayer = el("title_card_layer");
  const sumLayer = el("summary_card_layer");
  const chapBar = el("chapter_bar");
  const citBadge = el("citation_badge");
  const capBarEarly = el("caption_bar");
  const npEarly = el("doc_nameplate");
  if (mode === "title_card" || mode === "chapter_card") {{
    if (sumLayer) sumLayer.style.display = "none";
    if (chapBar) chapBar.style.display = "none";
    if (citBadge) citBadge.style.display = "none";
    if (capBarEarly) capBarEarly.style.display = "none";
    if (npEarly) npEarly.style.display = "none";
    if (tcLayer) {{
      tcLayer.style.display = "flex";
      const fadeIn = Math.max(0, Math.min(1, tNow / 0.40));
      const fadeOut = frame.duration ? Math.max(0, Math.min(1, (frame.duration - tNow) / 0.35)) : 1.0;
      const alpha = Math.min(fadeIn, fadeOut);
      tcLayer.style.opacity = alpha.toFixed(3);
      el("tc_badge").textContent = frame.title_badge || (mode === "chapter_card" ? "CHAPTER" : "ASTROLAB DOCUMENTARIES");
      el("tc_title").textContent = frame.title_text || "EXPLORING THE COSMOS";
      el("tc_sub").textContent = frame.title_subtitle || "";
      const tcPlanet = el("tc_planet");
      if (tcPlanet) {{
        tcPlanet.setAttribute("transform", `translate(${{(1540 - tNow * 14).toFixed(1)}}, ${{(250 + Math.sin(tNow * 1.4) * 10).toFixed(1)}})`);
      }}
    }}
    return;
  }} else if (mode === "summary_card") {{
    if (tcLayer) tcLayer.style.display = "none";
    if (chapBar) chapBar.style.display = "none";
    if (citBadge) citBadge.style.display = "none";
    if (capBarEarly) capBarEarly.style.display = "none";
    if (npEarly) npEarly.style.display = "none";
    if (sumLayer) {{
      sumLayer.style.display = "flex";
      const fadeIn = Math.max(0, Math.min(1, tNow / 0.45));
      const fadeOut = frame.duration ? Math.max(0, Math.min(1, (frame.duration - tNow) / 0.40)) : 1.0;
      sumLayer.style.opacity = Math.min(fadeIn, fadeOut).toFixed(3);
      el("sum_title").textContent = frame.title_text || "KEY TAKEAWAYS";
      const items = frame.summary_items || [];
      el("sum_items").innerHTML = items.map((it, idx) => {{
        const a = Math.max(0, Math.min(1, (tNow - (0.25 + idx * 0.35)) / 0.30));
        return `<div class="sum-item" style="opacity:${{a.toFixed(2)}}">${{formatHighlights(it)}}</div>`;
      }}).join("");
    }}
    return;
  }} else if (mode === "end_screen") {{
    if (tcLayer) tcLayer.style.display = "none";
    if (sumLayer) sumLayer.style.display = "none";
    if (chapBar) chapBar.style.display = "none";
    if (citBadge) citBadge.style.display = "none";
    if (capBarEarly) capBarEarly.style.display = "none";
    if (npEarly) npEarly.style.display = "none";
    const quizEarly = el("quiz_card_overlay");
    if (quizEarly) quizEarly.style.display = "none";
    const ctrBg = el("ctr_thumb_bg");
    const ctrHud = el("ctr_thumb_hud");
    if (ctrBg) ctrBg.style.display = "none";
    if (ctrHud) ctrHud.style.display = "none";
    const esLayer = el("end_screen_layer");
    if (esLayer) {{
      esLayer.style.display = "flex";
      const fadeIn = Math.max(0, Math.min(1, tNow / 0.45));
      esLayer.style.opacity = fadeIn.toFixed(3);
      const hookEl = el("es_hook");
      if (hookEl) hookEl.textContent = (frame.end_screen_hook || "WAIT... WHAT HAPPENS NEXT IN THE COSMOS?").toUpperCase();
    }}
    return;
  }} else {{
    if (tcLayer) tcLayer.style.display = "none";
    if (sumLayer) sumLayer.style.display = "none";
    const esLayer = el("end_screen_layer");
    if (esLayer) esLayer.style.display = "none";
  }}
  const isCtrThumb = (mode === "ctr_thumbnail");
  const ctrBgEl = el("ctr_thumb_bg");
  const ctrHudEl = el("ctr_thumb_hud");
  if (ctrBgEl && ctrHudEl) {{
    if (isCtrThumb) {{
      ctrBgEl.style.display = "block";
      ctrHudEl.style.display = "block";
      const bgImg = frame.thumb_bg_uri || "";
      ctrBgEl.style.backgroundImage = bgImg
        ? `linear-gradient(90deg, rgba(4,7,18,0.92) 0%, rgba(4,7,18,0.68) 54%, rgba(4,7,18,0.28) 100%), url("${{bgImg}}")`
        : `radial-gradient(circle at 72% 45%, #3B1D60 0%, #0E1A3D 48%, #040712 100%)`;
      const pill = el("ctr_pill");
      const head = el("ctr_headline");
      const sub = el("ctr_sub");
      if (pill) pill.textContent = (frame.thumb_badge || "ASTROLAB").toUpperCase();
      if (head) {{
        const words = (frame.thumb_hook || "TIME STOPS?").toUpperCase();
        head.textContent = words;
        head.style.fontSize = words.length > 18 ? "124px" : (words.length > 12 ? "144px" : "166px");
      }}
      if (sub) {{
        const sTxt = (frame.thumb_sub || "").trim();
        sub.textContent = sTxt;
        sub.style.display = sTxt ? "block" : "none";
      }}
    }} else {{
      ctrBgEl.style.display = "none";
      ctrHudEl.style.display = "none";
    }}
  }}
  const bgAliases = {{
    "vanilla_tea_room": "observatory_lounge",
    "cozy_tea_room": "observatory_lounge",
    "vanilla_whiteboard": "astro_whiteboard",
    "whiteboard_studio": "astro_whiteboard",
    "cork_evidence_board": "star_map_board",
    "doctor_office": "star_map_board",
    "slate_gray_board": "physics_chalkboard",
    "vanilla_minimal_stage": "deep_space_stage",
    "dramatic_stage": "deep_space_stage",
  }};
  const rawBg = frame.background || (mode === "whiteboard_ref" ? "astro_whiteboard" : "observatory_lounge");
  const bg = bgAliases[rawBg] || rawBg;
  const vp = el("viewport");
  const paper = el("paper_overlay");
  const isOverlay = mode === "floating_overlay";
  const isBoardBg = (bg === "astro_whiteboard" || bg === "star_map_board" || bg === "physics_chalkboard");
  const isWB = mode === "whiteboard_ref" || isBoardBg;
  // Cinematic photo for this scene? (embedded/injected image whose name
  // matches the normalized background). Overlay + thumbnail modes keep
  // their own backdrops, so the photo never shows there.
  const photoImg = el("photo_bg");
  const bgTheme = frame.bg_theme === "paper" ? "paper"
    : (frame.bg_theme === "cosmic" ? "cosmic" : (window._photoBgTheme || "cosmic"));
  const hasPhoto = !isOverlay && !isCtrThumb && !!photoImg
    && window._photoBgName === bg && window._photoBgTheme === bgTheme
    && !!photoImg.getAttribute("src");
  if (photoImg) photoImg.style.display = hasPhoto ? "block" : "none";
  const photoGrade = el("photo_grade");
  if (photoGrade) photoGrade.style.display = hasPhoto ? "block" : "none";
  document.body.classList.toggle("photo-mode", hasPhoto);
  document.body.classList.toggle("theme-paper", hasPhoto && bgTheme === "paper");
  document.body.classList.toggle("theme-cosmic", hasPhoto && bgTheme !== "paper");
  // The drawn tea table / seated pose belong to the SVG lounge only; the
  // photographic lounge already has its own chairs and table.
  const isTea = !hasPhoto && bg === "observatory_lounge" && !isOverlay && mode === "two_shot";

  for (const id of ["bg_observatory_lounge", "bg_astro_whiteboard", "bg_star_map_board", "bg_physics_chalkboard", "bg_deep_space_stage"]) {{
    el(id).style.display = (!isOverlay && !hasPhoto && id === "bg_" + bg) ? "block" : "none";
  }}
  el("fg_tea_table").style.display = isTea ? "block" : "none";
  // Switch between seated bent legs (on Observatory chairs) and standing legs
  ["doc_leg_l", "doc_leg_r", "friend_leg_l", "friend_leg_r", "doc_shadow", "friend_shadow"].forEach((id) => {{
    const node = el(id);
    if (node) node.style.display = isTea ? "none" : "inline";
  }});
  ["doc_legs_seated", "friend_legs_seated"].forEach((id) => {{
    const node = el(id);
    if (node) node.style.display = isTea ? "inline" : "none";
  }});

  if (isTea) {{
    const s = Math.sin((frame.t || 0) * 3.0) * 6;
    el("tea_steam").innerHTML = `
      <path d="M 814 568 Q ${{822+s}} 550 814 532"/>
      <path d="M 836 564 Q ${{844-s}} 544 834 524"/>
      <path d="M 1086 566 Q ${{1094+s}} 548 1086 530"/>
      <path d="M 1108 562 Q ${{1116-s}} 542 1106 522"/>
    `;
  }}

  if (isOverlay) {{
    const bgCol = frame.overlay_format === "transparent" ? "transparent" : "#00FF00";
    document.documentElement.style.background = bgCol;
    document.body.style.background = bgCol;
    vp.style.background = bgCol;
    paper.style.display = "none";
  }} else if (hasPhoto && bgTheme === "paper") {{
    document.documentElement.style.background = "#F6F1E5";
    document.body.style.background = "#F6F1E5";
    vp.style.background = "#F6F1E5";
    paper.style.display = "block";
  }} else if (hasPhoto || bg === "deep_space_stage" || bg === "observatory_lounge" || bg === "astro_whiteboard" || bg === "physics_chalkboard") {{
    const spaceCol = bg === "observatory_lounge" ? "#050816" : "#0B1120";
    document.documentElement.style.background = spaceCol;
    document.body.style.background = spaceCol;
    vp.style.background = spaceCol;
    paper.style.display = "none";
  }} else {{
    document.documentElement.style.background = "#F6F1E5";
    document.body.style.background = "#F6F1E5";
    vp.style.background = "#F6F1E5";
    paper.style.display = "block";
  }}

  const docEl = el("svg_doc");
  const friendEl = el("svg_friend");

  // Switch active Documentary Guest variant inside #svg_friend
  const activeGuest = frame.guest_id || "dr_nova";
  const isHolo = activeGuest === "aria_ai";
  if (!_guestLayers) _guestLayers = Array.from(document.querySelectorAll("#svg_friend .guest-layer"));
  _guestLayers.forEach((gel) => {{
    gel.style.display = (gel.getAttribute("data-guest") === activeGuest) ? "inline" : "none";
  }});
  const faceEl = el("friend_face_ellipse");
  const torsoBase = el("friend_torso_base");
  if (faceEl) {{
    faceEl.setAttribute("fill", isHolo ? "#E2FAFF" : "#FAF7F2");
    faceEl.setAttribute("stroke", isHolo ? "#0077B6" : "#1E1E24");
  }}
  const frEars = el("friend_ears");
  if (frEars) {{
    frEars.style.display = (activeGuest === "dj_pulse" || isHolo) ? "none" : "inline";
  }}
  if (torsoBase) {{
    torsoBase.style.display = (activeGuest === "friend") ? "inline" : "none";
  }}

  if (frame.line_boil) {{
    el("boil_turb").setAttribute("seed", String(frame.boil_seed || 1));
    docEl.style.filter = "url(#line_boil)";
    friendEl.style.filter = isHolo ? "url(#line_boil) drop-shadow(0 0 10px rgba(76,201,240,0.65))" : "url(#line_boil)";
  }} else {{
    docEl.style.filter = "none";
    friendEl.style.filter = isHolo ? "drop-shadow(0 0 10px rgba(76,201,240,0.65))" : "none";
  }}
  friendEl.style.opacity = isHolo ? "0.92" : "1.0";

  // Broadcast Documentary Lower-Third Nameplate
  const np = el("doc_nameplate");
  if (np) {{
    if (!isOverlay && frame.show_nameplate && frame.nameplate_name) {{
      np.style.display = "flex";
      np.classList.toggle("right-side", frame.speaker === "friend");
      const npFade = Math.max(0, Math.min(1, ((frame.t || 0) - 0.12) / 0.28));
      np.style.opacity = npFade.toFixed(2);
      const npEase = 1 - Math.pow(1 - npFade, 3);
      const npDir = frame.speaker === "friend" ? 1 : -1;
      np.style.transform = `translateX(${{((1 - npEase) * 52 * npDir).toFixed(1)}}px)`;
      el("np_name").textContent = frame.nameplate_name;
      el("np_role").textContent = frame.nameplate_role || "";
      el("np_bar").style.background = frame.nameplate_accent || "#E9C46A";
    }} else {{
      np.style.display = "none";
    }}
  }}

  // Top University Chapter Progress Bar & Academic Citation Badge
  if (chapBar) {{
    const chapters = frame.chapters || [];
    const activeChap = frame.active_chapter || "";
    if (!isOverlay && frame.show_chapter_bar && chapters.length > 0) {{
      chapBar.style.display = "flex";
      setHTML(chapBar, "chap_bar", chapters.map((ch, idx) => {{
        const cls = ch === activeChap ? "chap-pill active" : "chap-pill";
        return (idx > 0 ? '<span class="chap-sep">•</span>' : "") + `<span class="${{cls}}">${{escapeHtml(ch)}}</span>`;
      }}).join(""));
    }} else {{
      chapBar.style.display = "none";
    }}
  }}
  if (citBadge) {{
    const cit = (frame.citation || "").trim();
    if (!isOverlay && cit) {{
      citBadge.style.display = "flex";
      citBadge.textContent = cit;
      const cf = Math.max(0, Math.min(1, (tNow - 0.15) / 0.30));
      citBadge.style.opacity = cf.toFixed(2);
    }} else {{
      citBadge.style.display = "none";
    }}
  }}

  // Board content (whiteboard / star-map cork pin-card / physics chalkboard) with progressive reveal, LaTeX math & comparison charts
  const wbBox = el("wb_box");
  const wbImg = el("wb_img");
  const wbText = el("wb_text");
  const wbSim = el("wb_sim");
  const wbChart = el("wb_chart");
  const callout = el("fact_callout");

  wbBox.className = "";
  if (bg === "star_map_board") wbBox.classList.add("cork-mode");
  if (bg === "physics_chalkboard") wbBox.classList.add("slate-mode");
  if (bg === "astro_whiteboard") wbBox.classList.add("holo-mode");
  // Fit the board content into the photographic set piece (no double frame)
  if (hasPhoto && bg === "astro_whiteboard") wbBox.classList.add("photo-holo");
  if (hasPhoto && bg === "physics_chalkboard") wbBox.classList.add("photo-slate");
  if (hasPhoto && bg === "star_map_board") wbBox.classList.add("photo-cork");

  const chartItems = frame.chart_items || [];
  const simKind = (frame.board_sim || "").trim();
  const customSimCode = (frame.custom_sim_code || "").trim();
  const trustedSimCode = String(frame.trusted_sim_code || "").trim();
  const hasSim = (!!(simKind || customSimCode)) || Boolean(trustedSimCode);
  if (isWB && !isOverlay && frame.board_revealed) {{
    callout.style.display = "none";
    wbBox.style.display = "flex";
    if (frame.whiteboard_media_uri) {{
      if (window._wbImgUri !== frame.whiteboard_media_uri) {{
        window._wbImgUri = frame.whiteboard_media_uri;
        wbImg.src = frame.whiteboard_media_uri;
        try {{ await wbImg.decode(); }} catch (e) {{ /* broken media: show as-is */ }}
      }}
      wbImg.style.display = "block";
      wbText.style.display = "none";
      if (wbSim) wbSim.style.display = "none";
      if (wbChart) wbChart.style.display = "none";
    }} else if (frame.whiteboard_text || chartItems.length > 0 || hasSim) {{
      wbImg.style.display = "none";
      const prog = frame.reveal_progress ?? 1.0;
      if (frame.whiteboard_text) {{
        wbText.style.display = "block";
        const lines = frame.whiteboard_text.split("\\n").filter(Boolean);
        setHTML(wbText, "wb_text", lines.map((ln, idx) => {{
          const thresh = idx === 0 ? 0.0 : (0.14 + idx * 0.18);
          const alpha = Math.max(0, Math.min(1, (prog - thresh) / 0.16));
          const hasRich = ln.includes("[[") || ln.includes("$");
          const formatted = hasRich ? formatHighlights(ln) : (idx === 0 ? `<span class="wb-hl">${{escapeHtml(ln)}}</span>` : escapeHtml(ln));
          const cls = idx === 0 ? "wb-title" : "wb-bullet";
          return `<div class="${{cls}}" style="opacity:${{alpha.toFixed(2)}}">${{formatted}}</div>`;
        }}).join(""));
      }} else {{
        wbText.style.display = "none";
      }}
      if (wbSim && (hasSim || trustedSimCode)) {{
        wbSim.style.display = "flex";
        wbSim.innerHTML = trustedSimCode
          ? renderTrustedBoardSim(trustedSimCode, tNow)
          : (simKind === "custom_ai" || (!simKind && customSimCode))
            ? renderCustomBoardSim(customSimCode, tNow)
            : renderBoardSimSVG(simKind, tNow);
      }} else if (wbSim) {{
        wbSim.style.display = "none";
      }}
      if (wbChart && chartItems.length > 0) {{
        wbChart.style.display = "flex";
        const maxVal = Math.max(...chartItems.map(x => x.value ?? x.pct ?? 1), 1);
        const barProg = Math.max(0.05, Math.min(1.0, (prog - 0.10) / 0.55));
        setHTML(wbChart, "wb_chart", chartItems.map((it) => {{
          const rawPct = it.value != null ? (it.value / maxVal) * 100 : (it.pct || 0);
          const pct = Math.max(6, Math.min(100, rawPct * barProg));
          return `<div class="chart-row">
            <div class="chart-head"><span>${{escapeHtml(it.label)}}</span><span>${{escapeHtml(it.display)}}</span></div>
            <div class="chart-track"><div class="chart-fill" style="width:${{pct.toFixed(1)}}%"></div></div>
          </div>`;
        }}).join(""));
      }} else if (wbChart) {{
        wbChart.style.display = "none";
      }}
    }} else {{
      wbBox.style.display = "none";
    }}
  }} else {{
    wbBox.style.display = "none";
    if (wbSim) wbSim.style.display = "none";
    if (wbChart) wbChart.style.display = "none";
    // Floating Key Fact Callout on non-board scenes if text provided
    if (!isOverlay && frame.whiteboard_text && frame.board_revealed) {{
      callout.style.display = "block";
      setHTML(callout, "callout", formatHighlights(frame.whiteboard_text).replace(/\\n/g, "<br/>"));
    }} else {{
      callout.style.display = "none";
    }}
  }}

  // Living Ambient Motion: Twinkling stars & drifting planets in outer-space
  // scenes (SVG fallback only — the photo already has its own sky)
  if (!hasPhoto && (bg === "deep_space_stage" || bg === "observatory_lounge")) {{
    const starId = bg === "observatory_lounge" ? "lounge_stars" : "space_stars";
    const starGroup = el(starId);
    if (starGroup) {{
      const stars = _starCache[starId] || (_starCache[starId] = Array.from(starGroup.querySelectorAll("circle")));
      stars.forEach((st, i) => {{
        const tw = 0.42 + 0.54 * (0.5 + 0.5 * Math.sin(tNow * (2.2 + (i % 4) * 0.7) + i * 1.3));
        st.setAttribute("opacity", tw.toFixed(2));
      }});
    }}
    const pl = el(bg === "observatory_lounge" ? "lounge_saturn" : "space_planet");
    if (pl) {{
      const bx = bg === "observatory_lounge" ? 335 : 1590;
      const by = bg === "observatory_lounge" ? 225 : 240;
      const px = bx + Math.sin(tNow * 0.45) * 10;
      const py = by + Math.cos(tNow * 0.6) * 7;
      pl.setAttribute("transform", `translate(${{px.toFixed(1)}}, ${{py.toFixed(1)}})`);
    }}
  }}

  const docDx = frame.doc_dx || 0;
  const frDx = frame.friend_dx || 0;
  const holoBob = isHolo ? Math.sin(tNow * 2.8) * 11.0 : 0.0;
  if (isOverlay || mode === "solo_focus") {{
    const isDoc = frame.speaker === "doc";
    docEl.style.display = isDoc ? "block" : "none";
    friendEl.style.display = isDoc ? "none" : "block";
    docEl.style.left = `${{(590 + docDx).toFixed(1)}}px`; docEl.style.top = "190px";
    friendEl.style.left = `${{(590 + frDx).toFixed(1)}}px`; friendEl.style.top = `${{(190 + holoBob).toFixed(1)}}px`;
  }} else if (isWB) {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    // Paper board rooms have crates/tables at the floor edges; inset the
    // puppets so their feet clear the furniture.
    const wbInset = (hasPhoto && bgTheme === "paper") ? 110 : 0;
    // Paper whiteboard room: telescope crowds the left edge, so Astro
    // stands further right, clear of it and beside the easel.
    const docExtra = (hasPhoto && bgTheme === "paper" && bg === "astro_whiteboard") ? 190 : 0;
    docEl.style.left = `${{(-40 + wbInset + docExtra + docDx).toFixed(1)}}px`;  docEl.style.top = "315px";
    friendEl.style.left = `${{(1220 - wbInset + frDx).toFixed(1)}}px`; friendEl.style.top = `${{(315 + holoBob).toFixed(1)}}px`;
  }} else if (isTea) {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    docEl.style.left = "375px"; docEl.style.top = "220px";
    friendEl.style.left = "805px"; friendEl.style.top = `${{(220 + holoBob).toFixed(1)}}px`;
  }} else {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    // Paper lounge furniture sits right-of-center; stage both puppets on
    // the open floor left/center so nobody stands on the armchairs/table.
    const paperLounge = hasPhoto && bg === "observatory_lounge" && bgTheme === "paper";
    const paperStage = hasPhoto && bg === "deep_space_stage" && bgTheme === "paper";
    const docBaseX = paperLounge ? 60 : (paperStage ? 330 : 230);
    const frBaseX = paperLounge ? 620 : (paperStage ? 820 : 950);
    const baseTop = paperStage ? 165 : 270;
    docEl.style.left = `${{(docBaseX + docDx).toFixed(1)}}px`; docEl.style.top = `${{baseTop}}px`;
    friendEl.style.left = `${{(frBaseX + frDx).toFixed(1)}}px`; friendEl.style.top = `${{(baseTop + holoBob).toFixed(1)}}px`;
  }}

  // Ground the puppets on the photographic floor with soft contact shadows
  [["doc_floor_shadow", docEl, true], ["friend_floor_shadow", friendEl, !isHolo]].forEach(([id, puppet, grounded]) => {{
    const sh = el(id);
    if (!sh) return;
    if (hasPhoto && grounded && puppet.style.display !== "none") {{
      sh.style.display = "block";
      sh.style.left = `${{(parseFloat(puppet.style.left || "0") + 140).toFixed(1)}}px`;
      sh.style.top = `${{(parseFloat(puppet.style.top || "0") + 642).toFixed(1)}}px`;
    }} else {{
      sh.style.display = "none";
    }}
  }});
  ["doc_shadow", "friend_shadow"].forEach((id) => {{
    const s = el(id);
    if (s) s.setAttribute("fill", hasPhoto ? (bgTheme === "paper" ? "rgba(84,56,28,0.26)" : "rgba(0,0,0,0.38)") : "rgba(35,28,20,0.14)");
  }});

  // Pop-up Visual Cue Icon (spring bounce near active speaker)
  const popup = el("prop_popup");
  if (popup) {{
    const pk = frame.prop_icon || "";
    if (!isOverlay && pk && tNow >= 0.25) {{
      popup.style.display = "flex";
      setHTML(popup, "prop_popup", renderPropIconSVG(pk));
      const sp = Math.min(1.0, (tNow - 0.25) / 0.24);
      const bounce = sp < 0.7 ? (sp / 0.7) * 1.12 : (1.12 - ((sp - 0.7) / 0.3) * 0.12);
      const floatY = Math.sin(tNow * 3.4) * 5.0;
      const activeEl = frame.speaker === "doc" ? docEl : friendEl;
      const baseLeft = parseFloat(activeEl.style.left || "590");
      const baseTop = parseFloat(activeEl.style.top || "220");
      const px = frame.speaker === "doc" ? baseLeft + 520 : baseLeft + 65;
      const py = Math.max(52, baseTop - 36 + floatY);
      popup.style.left = `${{px.toFixed(1)}}px`;
      popup.style.top = `${{py.toFixed(1)}}px`;
      popup.style.transform = `scale(${{bounce.toFixed(3)}})`;
    }} else {{
      popup.style.display = "none";
    }}
  }}

  // Animated Broadcast Captions (word-by-word highlight + MoneyPrinterTurbo/CapCut Style Presets)
  const capBar = el("caption_bar");
  if (capBar) {{
    const capWords = frame.caption_words || [];
    const capIdx = frame.caption_active_idx ?? -1;
    if (!isOverlay && frame.show_captions && capWords.length > 0) {{
      capBar.style.display = "block";
      const cfx = frame.char_fx || {{}};
      const cStyle = cfx.caption_style || "cosmic_gold";
      const cPos = cfx.caption_pos || "bottom";
      const cSize = cfx.caption_size || "medium";
      capBar.className = cStyle === "capcut_pop" ? "cap-capcut" : (cStyle === "neon_cyan" ? "cap-neon" : (cStyle === "minimal_clean" ? "cap-minimal" : ""));
      capBar.style.fontSize = cSize === "large" ? "60px" : (cSize === "small" ? "38px" : "48px");
      capBar.style.top = cPos === "top" ? "96px" : (cPos === "center" ? "50%" : "auto");
      capBar.style.bottom = cPos === "bottom" ? "54px" : "auto";
      capBar.style.transform = cPos === "center" ? "translate(-50%, -50%)" : "translateX(-50%)";
      setHTML(capBar, "cap_bar", capWords.map((w, i) =>
        i === capIdx
          ? `<span class="cap-word active" style="transform:scale(1.16) translateY(-3px)">${{escapeHtml(w)}}</span>`
          : `<span class="cap-word">${{escapeHtml(w)}}</span>`
      ).join(" "));
    }} else {{
      capBar.style.display = "none";
    }}
  }}

  frame.doc.showShadow = !isOverlay && !isTea;
  frame.friend.showShadow = !isOverlay && !isTea;
  frame.doc.t = tNow;
  frame.friend.t = tNow;
  frame.friend.guestId = activeGuest;
  setCharacterState("doc", frame.doc);
  setCharacterState("friend", frame.friend);

  // ==================== 6 MODULAR CHARACTER FX & CUSTOMIZER ====================
  const fx = frame.char_fx || {{}};

  // 1. Cosmic Rim Lighting & Depth Shading
  const showRim = fx.rim_lighting !== false;
  ["doc_torso_rim", "doc_head_rim", "friend_head_rim"].forEach(id => {{
    const node = el(id);
    if (node) node.style.display = showRim ? "inline" : "none";
  }});

  // 2. Secondary Motion (subtle smooth sway on hair tuft, drawstrings, headphones, guest hair)
  const useSec = fx.secondary_motion !== false;
  const docSpeaking = frame.speaker === "doc";
  const swayA = useSec ? Math.sin(tNow * (docSpeaking ? 5.2 : 2.1)) * (docSpeaking ? 3.2 : 1.2) : 0;
  const swayB = useSec ? Math.cos(tNow * (docSpeaking ? 4.4 : 1.9)) * (docSpeaking ? 2.4 : 0.9) : 0;
  const cow = el("doc_cowlick");
  if (cow) cow.setAttribute("transform", `rotate(${{swayA.toFixed(2)}} 485 130)`);
  const ds = el("doc_drawstrings");
  if (ds) ds.setAttribute("transform", `rotate(${{(swayB * 0.85).toFixed(2)}} 493 470)`);
  const hp = el("doc_headphones");
  if (hp) hp.setAttribute("transform", `translate(0, ${{(Math.sin(tNow * 2.6) * (useSec ? 2.2 : 0)).toFixed(2)}})`);
  const fhBack = el("friend_hair_back");
  if (fhBack) fhBack.setAttribute("transform", `rotate(${{(-swayB * 0.7).toFixed(2)}} 492 220)`);

  // 3. Interactive Floating Hologram Prop (laser beam removed per user request)
  const propsLayer = el("char_props_layer");
  if (propsLayer) {{
    if (!isOverlay && !isWB && !hasPhoto && fx.held_props !== false && mode === "two_shot") {{
      propsLayer.style.display = "block";
      const spkDoc = frame.speaker === "doc";
      // Floating Mini Holographic Ringed Planet hovering cleanly in center-space above desk
      const px = 960;
      const py = 515 + Math.sin(tNow * 3.1) * 9;
      const ringRot = -18 + Math.sin(tNow * 1.6) * 8;
      const col = spkDoc ? "#38BDF8" : "#FBBF24";
      propsLayer.innerHTML = `
        <g transform="translate(${{px.toFixed(1)}}, ${{py.toFixed(1)}})">
          <circle cx="0" cy="0" r="38" fill="${{col}}" opacity="0.14"/>
          <ellipse cx="0" cy="0" rx="46" ry="13" transform="rotate(${{ringRot.toFixed(1)}})" fill="none" stroke="${{col}}" stroke-width="3.5" opacity="0.75"/>
          <circle cx="0" cy="0" r="20" fill="${{spkDoc ? '#2563EB' : '#D97706'}}" stroke="#FAF7F2" stroke-width="2.5" opacity="0.9"/>
          <path d="M -42 12 A 46 13 ${{ringRot.toFixed(1)}} 0 0 0 42 -12" fill="none" stroke="#FEF08A" stroke-width="3.5" stroke-linecap="round"/>
        </g>
      `;
    }} else {{
      propsLayer.style.display = "none";
    }}
  }}

  // 4. Studio Podcast Microphones (with active-speaker ON-AIR LED ring)
  const micLayer = el("podcast_mics_layer");
  if (micLayer) {{
    const showMics = !isOverlay && !hasPhoto && fx.podcast_mics !== false && !isWB && mode === "two_shot";
    micLayer.style.display = showMics ? "block" : "none";
    if (showMics) {{
      const ledDoc = el("mic_led_doc");
      const ledFr = el("mic_led_friend");
      if (ledDoc) {{
        ledDoc.setAttribute("fill", frame.speaker === "doc" ? "#38BDF8" : "#334155");
        ledDoc.setAttribute("opacity", frame.speaker === "doc" ? "1" : "0.45");
      }}
      if (ledFr) {{
        ledFr.setAttribute("fill", frame.speaker === "friend" ? "#FBBF24" : "#334155");
        ledFr.setAttribute("opacity", frame.speaker === "friend" ? "1" : "0.45");
      }}
    }}
  }}

  // 5. Character Customizer (Outfit colors, Hair colors, Optional Host Glasses)
  const useCustom = !!fx.custom_colors;
  const activeGuestId = frame.guest_id || "dr_nova";
  const hostGlasses = el("doc_custom_glasses");
  if (hostGlasses) hostGlasses.style.display = (useCustom && !!fx.host_glasses) ? "inline" : "none";
  const hoodieMain = el("doc_hoodie_main");
  if (hoodieMain) hoodieMain.setAttribute("fill", (useCustom && fx.host_outfit) ? fx.host_outfit : "#344B75");
  ["doc_hair_back", "doc_hair_front", "doc_cowlick"].forEach(id => {{
    const node = el(id);
    if (node) node.setAttribute("fill", (useCustom && fx.host_hair) ? fx.host_hair : "#2B2A33");
  }});
  if (useCustom && fx.guest_outfit) {{
    const gTorso = document.querySelector(`#friend_torso .guest-layer[data-guest="${{activeGuestId}}"] path`);
    if (gTorso) gTorso.setAttribute("fill", fx.guest_outfit);
  }}
  if (useCustom && fx.guest_hair) {{
    document.querySelectorAll(`#friend_hair_back .guest-layer[data-guest="${{activeGuestId}}"] path, #friend_hair_back .guest-layer[data-guest="${{activeGuestId}}"] circle, #friend_head_base .guest-layer[data-guest="${{activeGuestId}}"] path`).forEach(node => {{
      const curFill = node.getAttribute("fill") || "";
      if (curFill && curFill !== "none" && !curFill.includes("rgba")) node.setAttribute("fill", fx.guest_hair);
    }});
  }}

  // 6. Interactive Myth vs. Reality / Quick Quiz Retention Pop-up Card
  const quizEl = el("quiz_card_overlay");
  if (quizEl) {{
    let qObj = null;
    const rawQ = frame.quiz_card;
    if (rawQ && typeof rawQ === "string" && rawQ.trim()) {{
      const parts = rawQ.split("|").map(s => s.trim());
      if (parts.length >= 3) {{
        qObj = {{
          question: parts[0],
          option_a: parts[1],
          option_b: parts[2],
          answer: (parts[3] || "A").toUpperCase().startsWith("B") ? "B" : "A",
        }};
      }}
    }} else if (rawQ && typeof rawQ === "object" && rawQ.question) {{
      qObj = rawQ;
    }}
    if (!isOverlay && !isCtrThumb && qObj) {{
      quizEl.style.display = "flex";
      const dur = Math.max(2.0, frame.duration || 4.0);
      const prog = Math.max(0, Math.min(1, tNow / (dur * 0.62)));
      const revealed = tNow >= dur * 0.62;
      const ans = (qObj.answer || "A").toUpperCase();
      const clsA = revealed ? (ans === "A" ? "correct" : "dim") : "";
      const clsB = revealed ? (ans === "B" ? "correct" : "dim") : "";
      const timerTxt = revealed ? "✓ ANSWER REVEALED!" : `THINK FAST • ${{Math.max(1, Math.ceil(dur * 0.62 - tNow))}}s`;
      setHTML(quizEl, "quiz", `
        <div class="quiz-head">
          <div class="quiz-badge">⚡ MYTH vs. REALITY • QUICK QUIZ</div>
          <div class="quiz-timer-txt">${{timerTxt}}</div>
        </div>
        <div class="quiz-q">${{escapeHtml(qObj.question)}}</div>
        <div class="quiz-opts">
          <div class="quiz-opt ${{clsA}}"><span class="quiz-opt-key">A</span><span>${{escapeHtml(qObj.option_a)}}</span></div>
          <div class="quiz-opt ${{clsB}}"><span class="quiz-opt-key">B</span><span>${{escapeHtml(qObj.option_b)}}</span></div>
        </div>
        <div class="quiz-bar-wrap"><div class="quiz-bar-fill" style="width:${{(prog * 100).toFixed(1)}}%"></div></div>
      `);
    }} else {{
      quizEl.style.display = "none";
    }}
  }}

  // 7. High-CTR YouTube Thumbnail Framing Override
  if (isCtrThumb) {{
    for (const id of ["bg_observatory_lounge", "bg_astro_whiteboard", "bg_star_map_board", "bg_physics_chalkboard", "bg_deep_space_stage"]) {{
      const node = el(id);
      if (node) node.style.display = "none";
    }}
    const tableEl = el("fg_tea_table");
    if (tableEl) tableEl.style.display = "none";
    const capEl = el("caption_bar");
    if (capEl) capEl.style.display = "none";
    if (chapBar) chapBar.style.display = "none";
    if (citBadge) citBadge.style.display = "none";
    if (micLayer) micLayer.style.display = "none";
    if (propsLayer) propsLayer.style.display = "none";
    const showHost = (frame.speaker || "doc") === "doc";
    docEl.style.display = showHost ? "block" : "none";
    friendEl.style.display = showHost ? "none" : "block";
    const activeChar = showHost ? docEl : friendEl;
    activeChar.style.zIndex = "20";
    activeChar.style.left = "1080px";
    activeChar.style.top = "185px";
    activeChar.style.width = "820px";
    activeChar.style.height = "820px";
    activeChar.style.filter = "drop-shadow(0 18px 40px rgba(0,0,0,0.85))";
  }}

  // Light parallax: background layer drifts opposite the camera (scaled up to hide edges)
  if (!isOverlay) {{
    const parX = -((frame.cam_ox || 960) - 960) * 0.035 - (frame.cam_shake_x || 0) * 0.4;
    const parY = -((frame.cam_oy || 540) - 540) * 0.035 - (frame.cam_shake_y || 0) * 0.4;
    if (hasPhoto && photoImg) {{
      // Slow Ken Burns push-in layered on the parallax (base scale 1.04
      // keeps every edge covered at all times)
      const kb = Math.max(0, Math.min(1, tNow / Math.max(0.1, frame.duration || 4.0)));
      const driftX = (kb - 0.5) * -14;
      photoImg.style.transform = `translate(${{(parX + driftX).toFixed(1)}}px, ${{parY.toFixed(1)}}px) scale(${{(1.04 + 0.015 * kb).toFixed(4)}})`;
    }} else {{
      const bgEl = el("bg_" + bg);
      if (bgEl) {{
        bgEl.style.transform = `translate(${{parX.toFixed(1)}}px, ${{parY.toFixed(1)}}px) scale(1.05)`;
      }}
    }}
  }}
  const sx = frame.cam_shake_x || 0;
  const sy = frame.cam_shake_y || 0;
  vp.style.transformOrigin = `${{frame.cam_ox.toFixed(1)}}px ${{frame.cam_oy.toFixed(1)}}px`;
  vp.style.transform = `translate(${{sx.toFixed(1)}}px, ${{sy.toFixed(1)}}px) scale(${{frame.cam_zoom.toFixed(4)}})`;
}};
</script>
</body>
</html>"""
