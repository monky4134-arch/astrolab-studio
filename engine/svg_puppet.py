"""
Version 7 (AstroLab Studio): Rich Warm 2D Doodle + Cosmic Astrophysics Multi-Background System
- 5 selectable layered illustrated backgrounds:
    1. observatory_lounge: warm cream observatory study with starry night window, framed ringed-planet art, brass telescope, wood table & ceramic mugs
    2. astro_whiteboard: warm cream studio with floor lamp, physics bookshelf + mini globe, and LARGE 16:9 presentation whiteboard
    3. star_map_board: warm studio with framed cork research pin-board & pinned constellation/orbit sticky notes
    4. physics_chalkboard: deep cosmic-slate chalkboard with faint chalk physics equations (E=mc², r_s=2GM/c²)
    5. deep_space_stage: deep midnight-navy cosmic stage with twinkling stars, subtle nebula glow, and warm spotlight
- Harmonized character styling: dark charcoal ink (#1E1E24), warm off-white fill (#FAF7F2), astrophysicist lanyard & ringed-atom badge (#3B5B92 / #E9C46A)
"""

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
    </g>

    <g id="doc_arm_left_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="doc_arm_left" d="M 415 446 Q 362 535 346 648" fill="none"/>
      <g id="doc_hand_left" transform="translate(346, 648)"></g>
    </g>

    <g id="doc_torso">
      <path d="M 420 436 C 392 522 375 645 385 692 C 425 724 550 724 592 692 C 605 640 585 515 562 436 Z"
            fill="#FAF7F2" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Astrophysicist observatory lanyard + ringed-planet / atom badge -->
      <g stroke-linecap="round" stroke-linejoin="round">
        <path d="M 442 442 L 490 526 L 542 442" fill="none" stroke="#3B5B92" stroke-width="10"/>
        <rect x="466" y="524" width="48" height="32" rx="6" fill="#E8EEF7" stroke="#1E1E24" stroke-width="6"/>
        <line x1="477" y1="536" x2="503" y2="536" stroke="#3B5B92" stroke-width="4.5"/>
        <line x1="477" y1="546" x2="496" y2="546" stroke="#1E1E24" stroke-width="3.5"/>
        <!-- Ringed-planet / atom chest emblem -->
        <g transform="translate(544, 518)">
          <ellipse cx="0" cy="0" rx="28" ry="10" transform="rotate(-24)" fill="none" stroke="#3B5B92" stroke-width="5.5"/>
          <ellipse cx="0" cy="0" rx="28" ry="10" transform="rotate(24)" fill="none" stroke="#3B5B92" stroke-width="4" opacity="0.65"/>
          <circle cx="0" cy="0" r="11" fill="#E9C46A" stroke="#1E1E24" stroke-width="4.5"/>
          <circle cx="24" cy="-10" r="4" fill="#3B5B92" stroke="none"/>
        </g>
      </g>
    </g>

    <g id="doc_arm_right_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="doc_arm_right" d="M 562 446 Q 618 575 702 526" fill="none"/>
      <g id="doc_hand_right" transform="translate(702, 526)"></g>
    </g>

    <g id="doc_head_group" transform="rotate(0 490 444)">
      <g id="doc_head_base">
        <ellipse cx="490" cy="288" rx="154" ry="160" fill="#FAF7F2" stroke="#1E1E24" stroke-width="13"/>
        <!-- Subtle warm cheek tint -->
        <ellipse cx="426" cy="348" rx="22" ry="12" fill="rgba(235,130,120,0.22)"/>
        <ellipse cx="606" cy="342" rx="20" ry="11" fill="rgba(235,130,120,0.22)"/>
        <g fill="none" stroke="#1E1E24" stroke-linecap="round" stroke-linejoin="round">
          <path d="M 336 276 C 325 220 342 172 392 176" stroke-width="12"/>
          <path d="M 408 190 C 472 218 545 215 600 185" stroke-width="12"/>
          <path d="M 600 185 C 626 202 634 222 632 238" stroke-width="11"/>
          <path d="M 396 164 C 446 122 548 124 584 162 C 628 170 644 202 632 234" stroke-width="12"/>
          <path d="M 435 168 Q 495 154 556 156" stroke-width="8"/>
          <path d="M 442 192 Q 512 182 574 168" stroke-width="8"/>
          <path d="M 352 252 Q 368 212 392 196" stroke-width="7"/>
          <path d="M 362 272 Q 396 246 408 196" stroke-width="7"/>
        </g>
      </g>
      <g id="doc_eyes"></g>
      <g id="doc_brows" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"></g>
      <g id="doc_glasses" fill="none" stroke="#1E1E24" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="468" cy="300" r="52"/>
        <circle cx="612" cy="293" r="48"/>
        <path d="M 520 295 Q 542 282 564 291" stroke-width="11"/>
        <path d="M 416 296 L 325 289 Q 312 293 315 314" stroke-width="11"/>
        <path d="M 660 288 L 642 290" stroke-width="10"/>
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
    </g>

    <g id="friend_arm_left_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="friend_arm_left" d="M 418 450 Q 374 535 362 654" fill="none"/>
      <g id="friend_hand_left" transform="translate(362, 654)"></g>
    </g>

    <g id="friend_torso">
      <path d="M 424 446 C 398 528 384 648 394 700 C 435 734 558 734 598 700 C 612 645 592 522 572 446 Z"
            fill="#FAF7F2" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
    </g>

    <g id="friend_arm_right_g" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
      <path id="friend_arm_right" d="M 576 452 Q 674 535 612 624" fill="none"/>
      <g id="friend_hand_right" transform="translate(612, 624)"></g>
    </g>

    <g id="friend_head_group" transform="rotate(0 492 454)">
      <g id="friend_head_base">
        <ellipse cx="492" cy="300" rx="162" ry="156" fill="#FAF7F2" stroke="#1E1E24" stroke-width="13"/>
        <ellipse cx="378" cy="345" rx="20" ry="11" fill="rgba(235,130,120,0.22)"/>
        <ellipse cx="556" cy="348" rx="22" ry="12" fill="rgba(235,130,120,0.22)"/>
        <g fill="none" stroke="#1E1E24" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
          <path d="M 448 180 C 370 164 352 130 436 146"/>
          <path d="M 494 166 C 436 126 432 98 482 122 C 518 138 552 155 572 178"/>
          <path d="M 588 134 L 596 184"/>
          <path d="M 596 184 L 630 174"/>
        </g>
      </g>
      <g id="friend_eyes"></g>
      <g id="friend_brows" fill="none" stroke="#1E1E24" stroke-width="10" stroke-linecap="round"></g>
      <g id="friend_mouth"></g>
      <g id="friend_accents"></g>
    </g>

    <g id="friend_arm_front_overlay" stroke="#1E1E24" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"></g>
  </g>
"""

PUPPET_JS_ENGINE = r"""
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

function renderEyesBrowsAccents(role, emotion, blinking) {
  const isDoc = role === "doc";
  const lx = isDoc ? 478 : 382, ly = isDoc ? 302 : 302;
  const rx = isDoc ? 598 : 512, ry = isDoc ? 295 : 305;

  let eyes = "", brows = "", accents = "";

  // Helper for clearly OPEN, expressive eyes (white sclera + dark pupil + catchlight)
  const openEyes = (pupilDy = 0, rScale = 1.0) => `
    <ellipse cx="${lx}" cy="${ly}" rx="${18*rScale}" ry="${22*rScale}" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
    <ellipse cx="${lx+2}" cy="${ly+pupilDy}" rx="${8*rScale}" ry="${11*rScale}" fill="#1E1E24"/>
    <circle cx="${lx+5}" cy="${ly+pupilDy-4}" r="3" fill="#FFFFFF"/>
    <ellipse cx="${rx}" cy="${ry}" rx="${18*rScale}" ry="${22*rScale}" fill="#FFFFFF" stroke="#1E1E24" stroke-width="7"/>
    <ellipse cx="${rx+2}" cy="${ry+pupilDy}" rx="${8*rScale}" ry="${11*rScale}" fill="#1E1E24"/>
    <circle cx="${rx+5}" cy="${ry+pupilDy-4}" r="3" fill="#FFFFFF"/>
  `;

  if (blinking) {
    // Brief ~120ms natural blink
    eyes = `
      <path d="M ${lx-16} ${ly+2} Q ${lx} ${ly+9} ${lx+16} ${ly+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
      <path d="M ${rx-16} ${ry+2} Q ${rx} ${ry+9} ${rx+16} ${ry+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
    `;
  } else if (emotion === "laughing") {
    eyes = `
      <path d="M ${lx-18} ${ly+4} Q ${lx} ${ly-18} ${lx+18} ${ly+4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>
      <path d="M ${rx-18} ${ry+4} Q ${rx} ${ry-18} ${rx+18} ${ry+4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>
    `;
    brows = `
      <path d="M ${lx-20} ${ly-30} Q ${lx} ${ly-46} ${lx+20} ${ly-30}"/>
      <path d="M ${rx-20} ${ry-30} Q ${rx} ${ry-46} ${rx+20} ${ry-30}"/>
    `;
  } else if (emotion === "facepalm") {
    eyes = `
      <path d="M ${lx-16} ${ly+2} Q ${lx} ${ly+8} ${lx+16} ${ly+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
      <path d="M ${rx-16} ${ry+2} Q ${rx} ${ry+8} ${rx+16} ${ry+2}" fill="none" stroke="#1E1E24" stroke-width="8" stroke-linecap="round"/>
    `;
    brows = `<path d="M ${lx-18} ${ly-24} L ${lx+18} ${ly-18}"/><path d="M ${rx-18} ${ry-18} L ${rx+18} ${ry-24}"/>`;
    const sx = isDoc ? 348 : 652;
    accents = `<path d="M ${sx} 205 Q ${sx-13} 232 ${sx} 240 Q ${sx+13} 232 ${sx} 205 Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="4.5"/>`;
  } else if (emotion === "shocked") {
    eyes = `
      <circle cx="${lx}" cy="${ly}" r="24" fill="#FFFFFF" stroke="#1E1E24" stroke-width="8"/>
      <circle cx="${lx}" cy="${ly}" r="5.5" fill="#1E1E24"/>
      <circle cx="${rx}" cy="${ry}" r="24" fill="#FFFFFF" stroke="#1E1E24" stroke-width="8"/>
      <circle cx="${rx}" cy="${ry}" r="5.5" fill="#1E1E24"/>
    `;
    brows = `
      <path d="M ${lx-24} ${ly-44} Q ${lx} ${ly-64} ${lx+24} ${ly-44}"/>
      <path d="M ${rx-24} ${ry-44} Q ${rx} ${ry-64} ${rx+24} ${ry-44}"/>
    `;
    const sx = isDoc ? 345 : 655;
    accents = `<path d="M ${sx} 195 Q ${sx-16} 230 ${sx} 240 Q ${sx+16} 230 ${sx} 195 Z" fill="#64B5F6" stroke="#1E1E24" stroke-width="5"/>`;
  } else if (emotion === "angry") {
    eyes = openEyes(2, 0.95);
    brows = `<path d="M ${lx-24} ${ly-32} L ${lx+24} ${ly-14}" stroke-width="11"/><path d="M ${rx-24} ${ry-14} L ${rx+24} ${ry-32}" stroke-width="11"/>`;
    const ax = isDoc ? 625 : 355;
    accents = `<g stroke="#E63946" stroke-width="8" stroke-linecap="round" fill="none">
      <path d="M ${ax-14} 175 Q ${ax-4} 185 ${ax-14} 195"/><path d="M ${ax+14} 175 Q ${ax+4} 185 ${ax+14} 195"/>
      <path d="M ${ax-10} 166 Q ${ax} 176 ${ax+10} 166"/><path d="M ${ax-10} 204 Q ${ax} 194 ${ax+10} 204"/>
    </g>`;
  } else if (emotion === "confused") {
    eyes = openEyes(0, 1.0);
    brows = `<path d="M ${lx-20} ${ly-38} Q ${lx} ${ly-56} ${lx+20} ${ly-36}"/><path d="M ${rx-20} ${ry-28} Q ${rx} ${ry-22} ${rx+20} ${ry-32}"/>`;
    const qx = isDoc ? 655 : 315;
    accents = `<text x="${qx}" y="200" font-family="Comic Sans MS, Arial" font-size="78" font-weight="900" fill="#3A7CA5" stroke="#1E1E24" stroke-width="3">?</text>`;
  } else if (emotion === "sarcastic") {
    eyes = openEyes(3, 0.92);
    brows = `<path d="M ${lx-22} ${ly-46} Q ${lx+4} ${ly-68} ${lx+28} ${ly-48}"/><path d="M ${rx-24} ${ry-28} L ${rx+36} ${ry-32}"/>`;
  } else {
    // neutral, playful, skeptical -> ALWAYS clearly OPEN!
    eyes = openEyes(0, 1.0);
    if (emotion === "playful") {
      brows = `<path d="M ${lx-20} ${ly-36} Q ${lx} ${ly-52} ${lx+20} ${ly-36}"/><path d="M ${rx-20} ${ry-36} Q ${rx} ${ry-52} ${rx+20} ${ry-36}"/>`;
    } else if (emotion === "skeptical" || (!isDoc && emotion === "neutral")) {
      brows = `<path d="M ${lx-22} ${ly-46} Q ${lx+4} ${ly-68} ${lx+28} ${ly-48}"/><path d="M ${rx-24} ${ry-32} L ${rx+44} ${ry-36}"/>`;
    }
  }
  return { eyes, brows, accents };
}

function renderMouth(role, shape, emotion) {
  const isDoc = role === "doc";
  const mx = isDoc ? 528 : 474;
  const my = isDoc ? 378 : 376;
  const happy = (emotion === "laughing" || emotion === "playful");

  if (shape === "closed") {
    if (emotion === "shocked") return `<ellipse cx="${mx}" cy="${my+4}" rx="18" ry="22" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>`;
    if (emotion === "angry") return `<path d="M ${mx-28} ${my+10} Q ${mx} ${my-12} ${mx+28} ${my+10}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
    if (happy) return `<path d="M ${mx-34} ${my-6} Q ${mx} ${my+26} ${mx+34} ${my-6}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
    if (emotion === "sarcastic" || !isDoc) {
      return `<path d="M ${mx-38} ${my+6} Q ${mx+10} ${my+12} ${mx+36} ${my-12}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>
              <path d="M ${mx+30} ${my-16} Q ${mx+40} ${my-12} ${mx+42} ${my-4}" fill="none" stroke="#1E1E24" stroke-width="9" stroke-linecap="round"/>`;
    }
    return `<path d="M ${mx-30} ${my-4} Q ${mx} ${my+16} ${mx+32} ${my-2}" fill="none" stroke="#1E1E24" stroke-width="11" stroke-linecap="round"/>`;
  }
  if (shape === "small_open") return `<rect x="${mx-22}" y="${my-10}" width="44" height="22" rx="11" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>`;
  if (shape === "wide_e") {
    const h = happy ? 30 : 24;
    return `<rect x="${mx-36}" y="${my-12}" width="72" height="${h}" rx="12" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <rect x="${mx-26}" y="${my-7}" width="52" height="8" rx="3" fill="#FAF7F2"/>`;
  }
  if (shape === "wide_open") {
    const ry = (emotion === "shocked" || emotion === "angry") ? 28 : 24;
    return `<ellipse cx="${mx}" cy="${my+4}" rx="28" ry="${ry}" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>
            <path d="M ${mx-16} ${my+ry-4} Q ${mx} ${my+6} ${mx+16} ${my+ry-4} Z" fill="#C97A7A"/>`;
  }
  if (shape === "round_o") return `<ellipse cx="${mx}" cy="${my+2}" rx="17" ry="20" fill="#28282E" stroke="#1E1E24" stroke-width="9"/>`;
  if (shape === "fv") {
    return `<rect x="${mx-26}" y="${my-10}" width="52" height="20" rx="9" fill="#FAF7F2" stroke="#1E1E24" stroke-width="9"/>
            <line x1="${mx-22}" y1="${my+3}" x2="${mx+22}" y2="${my+3}" stroke="#1E1E24" stroke-width="7" stroke-linecap="round"/>`;
  }
  return "";
}

function setCharacterState(role, state) {
  const {
    headAngle = 0, breathScale = 1.0, emotion = "neutral", mouth = "closed", blinking = false,
    lArm, rArm, lStyle = "relaxed", rStyle = "relaxed", frontArm = false, showShadow = true,
    legSwing = 0, walkBob = 0
  } = state;
  const pivotX = role === "doc" ? 490 : 492;
  const pivotY = role === "doc" ? 444 : 454;

  const sh = document.getElementById(`${role}_shadow`);
  if (sh) sh.style.display = showShadow ? "inline" : "none";

  // Articulated walking legs
  const legL = document.getElementById(`${role}_leg_l`);
  const legR = document.getElementById(`${role}_leg_r`);
  const hipL = role === "doc" ? "424 714" : "428 724";
  const hipR = role === "doc" ? "558 714" : "568 724";
  if (legL) legL.setAttribute("transform", `rotate(${legSwing.toFixed(2)} ${hipL})`);
  if (legR) legR.setAttribute("transform", `rotate(${(-legSwing).toFixed(2)} ${hipR})`);

  // Subtle vertical body bob during walking
  const root = document.getElementById(`${role}_root`);
  if (root) root.setAttribute("transform", `translate(0, ${walkBob.toFixed(2)})`);

  // Subtle chest breathing on torso (feet stay 100% planted)
  const torso = document.getElementById(`${role}_torso`);
  if (torso) {
    torso.setAttribute("transform", `translate(0, ${((1 - breathScale) * 700).toFixed(2)}) scale(1, ${breathScale.toFixed(4)})`);
  }

  document.getElementById(`${role}_head_group`).setAttribute("transform", `rotate(${headAngle.toFixed(2)} ${pivotX} ${pivotY})`);

  const eba = renderEyesBrowsAccents(role, emotion, blinking);
  document.getElementById(`${role}_eyes`).innerHTML = eba.eyes;
  document.getElementById(`${role}_brows`).innerHTML = eba.brows;
  document.getElementById(`${role}_accents`).innerHTML = eba.accents;
  document.getElementById(`${role}_mouth`).innerHTML = renderMouth(role, mouth, emotion);

  const lPath = `M ${lArm[0]} ${lArm[1]} Q ${lArm[2]} ${lArm[3]} ${lArm[4]} ${lArm[5]}`;
  const rPath = `M ${rArm[0]} ${rArm[1]} Q ${rArm[2]} ${rArm[3]} ${rArm[4]} ${rArm[5]}`;

  const overlay = document.getElementById(`${role}_arm_front_overlay`);
  const lGroup = document.getElementById(`${role}_arm_left_g`);
  const rGroup = document.getElementById(`${role}_arm_right_g`);

  if (frontArm) {
    lGroup.style.display = "none";
    rGroup.style.display = "none";
    overlay.innerHTML = `
      <path d="${lPath}" fill="none"/>
      <g transform="translate(${lArm[4].toFixed(1)}, ${lArm[5].toFixed(1)})">${renderHandSVG(lStyle)}</g>
      <path d="${rPath}" fill="none"/>
      <g transform="translate(${rArm[4].toFixed(1)}, ${rArm[5].toFixed(1)})">${renderHandSVG(rStyle)}</g>
    `;
  } else {
    lGroup.style.display = "inline";
    rGroup.style.display = "inline";
    overlay.innerHTML = "";
    document.getElementById(`${role}_arm_left`).setAttribute("d", lPath);
    const hl = document.getElementById(`${role}_hand_left`);
    hl.setAttribute("transform", `translate(${lArm[4].toFixed(1)}, ${lArm[5].toFixed(1)})`);
    hl.innerHTML = renderHandSVG(lStyle);

    document.getElementById(`${role}_arm_right`).setAttribute("d", rPath);
    const hr = document.getElementById(`${role}_hand_right`);
    hr.setAttribute("transform", `translate(${rArm[4].toFixed(1)}, ${rArm[5].toFixed(1)})`);
    hr.innerHTML = renderHandSVG(rStyle);
  }
}
"""


def build_stage_html(tea_bg_uri: str = "", wb_bg_uri: str = "") -> str:
    """Build the 1920x1080 AstroLab Studio HTML5 SVG stage with 5 astrophysics/astronomy backgrounds."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #F6F1E5; }}
  #viewport {{
    width: 1920px; height: 1080px; position: relative; overflow: hidden;
    background: #F6F1E5; transform-origin: center center;
  }}
  .room-bg {{ position: absolute; inset: 0; width: 1920px; height: 1080px; display: none; }}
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
  #wb_img {{
    width: 100%; height: 100%; object-fit: contain; display: none;
    border-radius: 6px; box-shadow: 0 8px 24px rgba(0,0,0,0.14);
  }}
  #wb_text {{
    font-family: "Comic Sans MS", "Segoe UI", Arial, sans-serif;
    font-weight: 700; color: #1E1E24; width: 100%;
  }}
  #wb_box.slate-mode #wb_text {{ color: #F6F1E5; }}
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
  .puppet {{ position: absolute; width: 740px; height: 740px; }}
  #fg_tea_table {{
    position: absolute; inset: 0; width: 1920px; height: 1080px;
    pointer-events: none; display: none;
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
    <!-- BACKGROUND 1: observatory_lounge (warm doodle study + starry window + telescope) -->
    <svg id="bg_observatory_lounge" class="room-bg" viewBox="0 0 1920 1080">
      <rect width="1920" height="820" fill="#F6F1E5"/>
      <rect y="820" width="1920" height="260" fill="#E6DCCB"/>
      <line x1="0" y1="820" x2="1920" y2="820" stroke="#C8BBA6" stroke-width="5"/>
      <!-- Soft moonlight beam from observatory window -->
      <polygon points="1030,115 1380,115 1620,820 820,820" fill="rgba(180,205,245,0.22)"/>
      <!-- Starry Night Observatory Window -->
      <rect x="1030" y="115" width="340" height="390" rx="8" fill="#18243E" stroke="#6B5A4B" stroke-width="10"/>
      <!-- Crescent moon & stars inside window -->
      <circle cx="1115" cy="195" r="26" fill="#F4D35E"/>
      <circle cx="1126" cy="188" r="23" fill="#18243E"/>
      <circle cx="1265" cy="172" r="4" fill="#FAF7F2"/>
      <circle cx="1315" cy="215" r="3.2" fill="#FAF7F2"/>
      <circle cx="1235" cy="248" r="3.5" fill="#E9C46A"/>
      <circle cx="1090" cy="275" r="2.8" fill="#FAF7F2"/>
      <circle cx="1295" cy="365" r="3.5" fill="#FAF7F2"/>
      <circle cx="1140" cy="390" r="3" fill="#FAF7F2"/>
      <circle cx="1250" cy="430" r="2.5" fill="#E9C46A"/>
      <!-- Faint constellation lines -->
      <polyline points="1235,248 1265,172 1315,215" fill="none" stroke="rgba(250,247,242,0.35)" stroke-width="2" stroke-dasharray="4 4"/>
      <!-- Window panes -->
      <line x1="1200" y1="115" x2="1200" y2="505" stroke="#6B5A4B" stroke-width="8"/>
      <line x1="1030" y1="310" x2="1370" y2="310" stroke="#6B5A4B" stroke-width="8"/>
      <!-- Framed Ringed Planet Art on Wall -->
      <rect x="640" y="155" width="220" height="175" rx="6" fill="#1E2840" stroke="#6B5A4B" stroke-width="8"/>
      <circle cx="678" cy="192" r="3" fill="#FAF7F2"/>
      <circle cx="826" cy="200" r="2.5" fill="#FAF7F2"/>
      <circle cx="808" cy="295" r="2.5" fill="#E9C46A"/>
      <ellipse cx="750" cy="244" rx="68" ry="18" transform="rotate(-18 750 244)" fill="none" stroke="#E9C46A" stroke-width="7"/>
      <circle cx="750" cy="244" r="32" fill="#D4A373" stroke="#FAF7F2" stroke-width="3"/>
      <path d="M 688 264 A 68 18 -18 0 0 812 224" fill="none" stroke="#E9C46A" stroke-width="7"/>
      <!-- Classic Brass Telescope on Tripod (left corner) -->
      <g stroke="#1E1E24" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
        <line x1="215" y1="625" x2="145" y2="830"/>
        <line x1="215" y1="625" x2="285" y2="830"/>
        <line x1="215" y1="625" x2="215" y2="835"/>
        <circle cx="215" cy="625" r="13" fill="#6B5A4B"/>
        <g transform="rotate(-28 215 612)">
          <rect x="132" y="592" width="175" height="34" rx="6" fill="#D4A373"/>
          <rect x="295" y="586" width="24" height="46" rx="4" fill="#3B5B92"/>
          <rect x="108" y="600" width="26" height="18" rx="3" fill="#6B5A4B"/>
        </g>
      </g>
    </svg>

    <!-- BACKGROUND 2: astro_whiteboard (warm studio + physics bookshelf + mini globe + large whiteboard) -->
    <svg id="bg_astro_whiteboard" class="room-bg" viewBox="0 0 1920 1080">
      <rect width="1920" height="845" fill="#F6F1E5"/>
      <rect y="845" width="1920" height="235" fill="#E4D9C7"/>
      <line x1="0" y1="845" x2="1920" y2="845" stroke="#C6B9A4" stroke-width="5"/>
      <!-- Warm floor lamp -->
      <line x1="135" y1="310" x2="135" y2="845" stroke="#6B5E52" stroke-width="9"/>
      <ellipse cx="135" cy="845" rx="48" ry="12" fill="#6B5E52"/>
      <polygon points="85,315 185,315 165,225 105,225" fill="#F2D096" stroke="#1E1E24" stroke-width="5"/>
      <!-- Astrophysics bookshelf + mini ringed globe on top -->
      <rect x="1690" y="420" width="175" height="425" rx="6" fill="#C9A882" stroke="#1E1E24" stroke-width="6"/>
      <line x1="1690" y1="560" x2="1865" y2="560" stroke="#1E1E24" stroke-width="6"/>
      <line x1="1690" y1="700" x2="1865" y2="700" stroke="#1E1E24" stroke-width="6"/>
      <rect x="1712" y="470" width="26" height="86" fill="#3B5B92" stroke="#1E1E24" stroke-width="4"/>
      <rect x="1744" y="485" width="24" height="71" fill="#E9C46A" stroke="#1E1E24" stroke-width="4"/>
      <rect x="1774" y="465" width="28" height="91" fill="#2A4066" stroke="#1E1E24" stroke-width="4"/>
      <!-- Decorative planet globe on top of shelf -->
      <g transform="translate(1778, 372)" stroke="#1E1E24" stroke-width="4.5">
        <line x1="0" y1="28" x2="0" y2="48"/>
        <ellipse cx="0" cy="48" rx="22" ry="6" fill="#6B5A4B"/>
        <ellipse cx="0" cy="0" rx="42" ry="12" transform="rotate(-18)" fill="none" stroke="#E9C46A" stroke-width="5"/>
        <circle cx="0" cy="0" r="24" fill="#3B5B92"/>
      </g>
      <!-- Large framed whiteboard -->
      <rect x="408" y="96" width="1104" height="622" rx="12" fill="rgba(40,32,20,0.11)" transform="translate(10, 12)"/>
      <rect x="404" y="92" width="1112" height="628" rx="12" fill="#FFFFFF" stroke="#2D3138" stroke-width="11"/>
      <rect x="820" y="720" width="280" height="20" rx="6" fill="#D5D9DF" stroke="#2D3138" stroke-width="5"/>
      <rect x="860" y="708" width="54" height="12" rx="4" fill="#3B5B92" stroke="#1E1E24" stroke-width="3"/>
      <rect x="935" y="704" width="68" height="16" rx="4" fill="#E9C46A" stroke="#1E1E24" stroke-width="3"/>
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

    <!-- BACKGROUND 4: physics_chalkboard (deep cosmic slate chalkboard with faint equations) -->
    <svg id="bg_physics_chalkboard" class="room-bg" viewBox="0 0 1920 1080">
      <rect width="1920" height="845" fill="#F6F1E5"/>
      <rect y="845" width="1920" height="235" fill="#E4D9C7"/>
      <line x1="0" y1="845" x2="1920" y2="845" stroke="#C6B9A4" stroke-width="5"/>
      <!-- Matte cosmic-slate physics chalkboard -->
      <rect x="408" y="96" width="1104" height="622" rx="12" fill="rgba(22,28,42,0.18)" transform="translate(10, 12)"/>
      <rect x="404" y="92" width="1112" height="628" rx="12" fill="#1D2636" stroke="#6B523B" stroke-width="13"/>
      <!-- Subtle chalk astrophysics doodles in far corners (never blocking center text) -->
      <text x="436" y="142" fill="rgba(246,241,229,0.22)" font-family="Georgia, serif" font-size="26" font-style="italic">E = mc²</text>
      <text x="1335" y="142" fill="rgba(246,241,229,0.20)" font-family="Georgia, serif" font-size="22" font-style="italic">rₛ = 2GM / c²</text>
      <ellipse cx="478" cy="664" rx="46" ry="16" transform="rotate(-14 478 664)" fill="none" stroke="rgba(246,241,229,0.16)" stroke-width="2.5" stroke-dasharray="6 5"/>
      <circle cx="478" cy="664" r="7" fill="rgba(233,196,106,0.28)"/>
      <rect x="820" y="720" width="280" height="20" rx="6" fill="#6B523B" stroke="#1E1E24" stroke-width="5"/>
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
      <g fill="#FAF7F2">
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
      <g transform="translate(1590, 240)" opacity="0.24">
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
      </div>
    </div>

    <!-- Floating Key Fact Callout for non-board scenes -->
    <div id="fact_callout"></div>

    <!-- Characters -->
    <svg id="svg_doc" class="puppet" viewBox="0 0 1000 1000">{DOC_SVG_INNER}</svg>
    <svg id="svg_friend" class="puppet" viewBox="0 0 1000 1000">{FRIEND_SVG_INNER}</svg>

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
  </div>
<script>
{PUPPET_JS_ENGINE}

function formatHighlights(text) {{
  return text.replace(/\[\[([^\]]+)\]\]/g, '<span class="wb-hl">$1</span>');
}}

window.applyFrame = function(frame) {{
  const mode = frame.mode || "two_shot";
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
  const vp = document.getElementById("viewport");
  const paper = document.getElementById("paper_overlay");
  const isOverlay = mode === "floating_overlay";
  const isBoardBg = (bg === "astro_whiteboard" || bg === "star_map_board" || bg === "physics_chalkboard");
  const isWB = mode === "whiteboard_ref" || isBoardBg;
  const isTea = bg === "observatory_lounge" && !isOverlay && mode === "two_shot";

  for (const id of ["bg_observatory_lounge", "bg_astro_whiteboard", "bg_star_map_board", "bg_physics_chalkboard", "bg_deep_space_stage"]) {{
    document.getElementById(id).style.display = (!isOverlay && id === "bg_" + bg) ? "block" : "none";
  }}
  document.getElementById("fg_tea_table").style.display = isTea ? "block" : "none";

  if (isTea) {{
    const s = Math.sin((frame.t || 0) * 3.0) * 6;
    document.getElementById("tea_steam").innerHTML = `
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
  }} else if (bg === "deep_space_stage") {{
    document.documentElement.style.background = "#0B101D";
    document.body.style.background = "#0B101D";
    vp.style.background = "#0B101D";
    paper.style.display = "none";
  }} else {{
    document.documentElement.style.background = "#F6F1E5";
    document.body.style.background = "#F6F1E5";
    vp.style.background = "#F6F1E5";
    paper.style.display = "block";
  }}

  const docEl = document.getElementById("svg_doc");
  const friendEl = document.getElementById("svg_friend");
  if (frame.line_boil) {{
    document.getElementById("boil_turb").setAttribute("seed", String(frame.boil_seed || 1));
    docEl.style.filter = "url(#line_boil)";
    friendEl.style.filter = "url(#line_boil)";
  }} else {{
    docEl.style.filter = "none";
    friendEl.style.filter = "none";
  }}

  // Board content (whiteboard / star-map cork pin-card / physics chalkboard) with progressive reveal & [[highlights]]
  const wbBox = document.getElementById("wb_box");
  const wbImg = document.getElementById("wb_img");
  const wbText = document.getElementById("wb_text");
  const callout = document.getElementById("fact_callout");

  wbBox.className = "";
  if (bg === "star_map_board") wbBox.classList.add("cork-mode");
  if (bg === "physics_chalkboard") wbBox.classList.add("slate-mode");

  if (isWB && !isOverlay && frame.board_revealed) {{
    callout.style.display = "none";
    wbBox.style.display = "flex";
    if (frame.whiteboard_media_uri) {{
      wbImg.src = frame.whiteboard_media_uri;
      wbImg.style.display = "block";
      wbText.style.display = "none";
    }} else if (frame.whiteboard_text) {{
      wbImg.style.display = "none";
      wbText.style.display = "block";
      const lines = frame.whiteboard_text.split("\\n").filter(Boolean);
      const prog = frame.reveal_progress ?? 1.0;
      wbText.innerHTML = lines.map((ln, idx) => {{
        const thresh = idx === 0 ? 0.0 : (0.18 + idx * 0.22);
        const alpha = Math.max(0, Math.min(1, (prog - thresh) / 0.16));
        const hasExplicitHl = ln.includes("[[");
        const formatted = hasExplicitHl ? formatHighlights(ln) : (idx === 0 ? `<span class="wb-hl">${{ln}}</span>` : ln);
        const cls = idx === 0 ? "wb-title" : "wb-bullet";
        return `<div class="${{cls}}" style="opacity:${{alpha.toFixed(2)}}">${{formatted}}</div>`;
      }}).join("");
    }} else {{
      wbBox.style.display = "none";
    }}
  }} else {{
    wbBox.style.display = "none";
    // Floating Key Fact Callout on non-board scenes if text provided
    if (!isOverlay && frame.whiteboard_text && frame.board_revealed) {{
      callout.style.display = "block";
      callout.innerHTML = formatHighlights(frame.whiteboard_text.replace(/\\n/g, "<br/>"));
    }} else {{
      callout.style.display = "none";
    }}
  }}

  const docDx = frame.doc_dx || 0;
  const frDx = frame.friend_dx || 0;
  if (isOverlay || mode === "solo_focus") {{
    const isDoc = frame.speaker === "doc";
    docEl.style.display = isDoc ? "block" : "none";
    friendEl.style.display = isDoc ? "none" : "block";
    docEl.style.left = `${{(590 + docDx).toFixed(1)}}px`; docEl.style.top = "190px";
    friendEl.style.left = `${{(590 + frDx).toFixed(1)}}px`; friendEl.style.top = "190px";
  }} else if (isWB) {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    docEl.style.left = `${{(-40 + docDx).toFixed(1)}}px`;  docEl.style.top = "315px";
    friendEl.style.left = `${{(1220 + frDx).toFixed(1)}}px`; friendEl.style.top = "315px";
  }} else if (isTea) {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    docEl.style.left = "375px"; docEl.style.top = "220px";
    friendEl.style.left = "805px"; friendEl.style.top = "220px";
  }} else {{
    docEl.style.display = "block";
    friendEl.style.display = "block";
    docEl.style.left = `${{(230 + docDx).toFixed(1)}}px`; docEl.style.top = "270px";
    friendEl.style.left = `${{(950 + frDx).toFixed(1)}}px`; friendEl.style.top = "270px";
  }}

  frame.doc.showShadow = !isOverlay && !isTea;
  frame.friend.showShadow = !isOverlay && !isTea;
  setCharacterState("doc", frame.doc);
  setCharacterState("friend", frame.friend);

  vp.style.transformOrigin = `${{frame.cam_ox.toFixed(1)}}px ${{frame.cam_oy.toFixed(1)}}px`;
  vp.style.transform = `scale(${{frame.cam_zoom.toFixed(4)}})`;
}};
</script>
</body>
</html>"""
