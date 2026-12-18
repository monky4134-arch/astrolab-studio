"""Trusted parameterized board simulations (engine/sim_library.py).

A safe replacement for free-form AI ``custom_sim_code``: the director (or
the user) may only *configure* one of these vetted simulations with
numeric parameters, never author JavaScript.

Contract with the stage template (engine/svg_puppet.py): the returned
string is a JavaScript function body executed as ``new Function("t", code)``
where ``t`` is clip time in seconds; it must return an SVG string.  The
built-in board sims use a 640x250 viewBox, and so do these.

Note: the template currently gates ALL custom_sim_code behind
ASTROLAB_ALLOW_CUSTOM_SIM=1.  To use this library without that flag, the
renderer should pass library code through a trusted path (e.g. a
``trusted_sim_code`` frame field) instead of ``custom_sim_code``.
"""
from __future__ import annotations

import json
import math

SIM_NAMES = [
    "orbit",
    "gravitational_lensing",
    "redshift",
    "cosmic_expansion",
    "time_dilation",
    "wave_interference",
]

# name -> {param: (default, min, max)}
_PARAM_SPECS: dict[str, dict[str, tuple[float, float, float]]] = {
    "orbit": {"a": (210.0, 120.0, 260.0), "eccentricity": (0.45, 0.0, 0.8), "speed": (1.0, 0.2, 3.0)},
    "gravitational_lensing": {"mass": (1.0, 0.2, 3.0), "speed": (1.0, 0.2, 3.0)},
    "redshift": {"z": (1.0, 0.1, 3.0), "speed": (1.0, 0.2, 3.0)},
    "cosmic_expansion": {"rate": (1.0, 0.2, 3.0)},
    "time_dilation": {"beta": (0.8, 0.1, 0.95)},
    "wave_interference": {"separation": (150.0, 60.0, 260.0), "wavelength": (46.0, 20.0, 90.0), "speed": (1.0, 0.2, 3.0)},
}

_HEAD = 'const P = __PARAMS__; const F = n => n.toFixed(1); '
_FONT = 'font-family="Segoe UI, Arial"'

_BODIES: dict[str, str] = {
    "orbit": _HEAD + """
const cx = 320, cy = 128, a = P.a, e = P.eccentricity, b = a * Math.sqrt(1 - e * e);
const pos = tt => { const M = tt * 0.9 * P.speed; let E = M;
  for (let i = 0; i < 6; i++) E = E - (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  return [cx + a * (Math.cos(E) - e), cy + b * Math.sin(E)]; };
const [px, py] = pos(t);
let trail = "";
for (let i = 1; i <= 14; i++) { const [tx, ty] = pos(t - i * 0.09);
  trail += `<circle cx="${F(tx)}" cy="${F(ty)}" r="${F(5 - i * 0.3)}" fill="#4CC9F0" opacity="${F(0.55 - i * 0.035)}"/>`; }
const r = Math.hypot(px - cx, py - cy);
return `<svg width="640" height="250" viewBox="0 0 640 250">
<ellipse cx="${F(cx - a * e)}" cy="${cy}" rx="${F(a)}" ry="${F(b)}" fill="none" stroke="#64748B" stroke-width="2" stroke-dasharray="6 5"/>
<line x1="${cx}" y1="${cy}" x2="${F(px)}" y2="${F(py)}" stroke="#E9C46A" stroke-width="1.6" opacity="0.7"/>
${trail}
<circle cx="${cx}" cy="${cy}" r="17" fill="#F4A261" stroke="#FFE66D" stroke-width="3"/>
<circle cx="${F(px)}" cy="${F(py)}" r="10" fill="#4CC9F0" stroke="#FFFFFF" stroke-width="2.5"/>
<text x="320" y="26" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Kepler Orbit — faster near the star</text>
<text x="${F(px)}" y="${F(py - 18)}" text-anchor="middle" fill="#BAE6FD" FONT font-size="13" font-weight="700">r = ${F(r)}</text>
</svg>`;""",
    "gravitational_lensing": _HEAD + """
const cx = 320, cy = 128, ring = 34 + 26 * P.mass, bend = 26 + 30 * P.mass;
const p = ((t * 0.22 * P.speed) % 1 + 1) % 1;
let rays = "";
for (const off of [-64, -34, 34, 64]) {
  const s = Math.sign(off), d = Math.abs(off);
  const pull = bend * 46 / (d + 22);
  rays += `<path d="M 40 ${cy + off} Q ${cx} ${F(cy + off - s * pull)} 600 ${F(cy - off * 0.55)}" fill="none" stroke="#FFE66D" stroke-width="2.4" opacity="0.85"/>`;
}
const px = 40 + p * 560, py = cy - 64 + Math.sin(p * Math.PI) * (30 + bend * 0.55) + p * 28;
return `<svg width="640" height="250" viewBox="0 0 640 250">
${rays}
<circle cx="${cx}" cy="${cy}" r="${F(ring)}" fill="none" stroke="#4CC9F0" stroke-width="2.5" stroke-dasharray="7 6" opacity="0.9"/>
<circle cx="${cx}" cy="${cy}" r="${F(15 + 7 * P.mass)}" fill="#05070D" stroke="#F4A261" stroke-width="4"/>
<circle cx="${F(px)}" cy="${F(py)}" r="6" fill="#FFFFFF" stroke="#FFE66D" stroke-width="2"/>
<text x="320" y="26" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Gravitational Lensing — light bends around mass</text>
<text x="${cx}" y="${F(cy + ring + 24)}" text-anchor="middle" fill="#BAE6FD" FONT font-size="13" font-weight="700">Einstein ring</text>
</svg>`;""",
    "redshift": _HEAD + """
const stretch = 1 + P.z, lam0 = 34, phase = t * 3.2 * P.speed;
const wave = (x0, x1, lam, col, yBase) => { let d = "";
  for (let x = x0; x <= x1; x += 4) { const y = yBase + Math.sin((x - x0) / lam * 6.283 - phase) * 26;
    d += (x === x0 ? "M" : "L") + F(x) + " " + F(y) + " "; }
  return `<path d="${d}" fill="none" stroke="${col}" stroke-width="3.2"/>`; };
const gx = 92 + ((t * 26 * P.speed) % 60);
return `<svg width="640" height="250" viewBox="0 0 640 250">
${wave(150, 330, lam0, "#4CC9F0", 84)}
${wave(150, 600, lam0 * stretch, "#F87171", 178)}
<circle cx="${F(gx)}" cy="84" r="15" fill="#E9C46A" stroke="#FFFFFF" stroke-width="2.5"/>
<text x="400" y="52" text-anchor="middle" fill="#BAE6FD" FONT font-size="14" font-weight="700">emitted light</text>
<text x="400" y="228" text-anchor="middle" fill="#FCA5A5" FONT font-size="14" font-weight="700">observed: wavelength x ${F(stretch)} (z = ${F(P.z)})</text>
<text x="320" y="24" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Cosmological Redshift</text>
</svg>`;""",
    "cosmic_expansion": _HEAD + """
const cyc = ((t * 0.11 * P.rate) % 1 + 1) % 1;
const scale = 0.42 + 0.95 * cyc, fade = cyc > 0.92 ? (1 - cyc) / 0.08 : 1;
const cx = 320, cy = 130; let dots = "";
const seed = [[-190,-62],[-120,44],[-58,-84],[36,-66],[118,-40],[196,30],[84,72],[-34,82],[-168,66],[168,-78],[0,0],[-96,-8],[62,8]];
for (const [dx, dy] of seed) { const x = cx + dx * scale, y = cy + dy * scale;
  if (x < 14 || x > 626 || y < 34 || y > 222) continue;
  dots += `<circle cx="${F(x)}" cy="${F(y)}" r="7" fill="#C4B5FD" stroke="#FFFFFF" stroke-width="1.6" opacity="${F(fade)}"/>`;
  if (dx || dy) dots += `<line x1="${cx}" y1="${cy}" x2="${F(x)}" y2="${F(y)}" stroke="#475569" stroke-width="1" opacity="${F(0.5 * fade)}"/>`; }
return `<svg width="640" height="250" viewBox="0 0 640 250">
${dots}
<text x="320" y="24" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Cosmic Expansion — space itself stretches</text>
<text x="320" y="240" text-anchor="middle" fill="#BAE6FD" FONT font-size="13" font-weight="700">scale factor a = ${F(scale)} — farther galaxies recede faster</text>
</svg>`;""",
    "time_dilation": _HEAD + """
const gamma = 1 / Math.sqrt(1 - P.beta * P.beta);
const clock = (cx, tt, col, label) => { const a = tt * 1.15 - Math.PI / 2;
  const hx = cx + Math.cos(a) * 52, hy = 118 + Math.sin(a) * 52;
  let ticks = ""; for (let i = 0; i < 12; i++) { const ta = i * Math.PI / 6;
    ticks += `<line x1="${F(cx + Math.cos(ta) * 62)}" y1="${F(118 + Math.sin(ta) * 62)}" x2="${F(cx + Math.cos(ta) * 70)}" y2="${F(118 + Math.sin(ta) * 70)}" stroke="#94A3B8" stroke-width="2.4"/>`; }
  return `<circle cx="${cx}" cy="118" r="74" fill="#0B1220" stroke="${col}" stroke-width="4"/>${ticks}
  <line x1="${cx}" y1="118" x2="${F(hx)}" y2="${F(hy)}" stroke="${col}" stroke-width="5" stroke-linecap="round"/>
  <circle cx="${cx}" cy="118" r="6" fill="${col}"/>
  <text x="${cx}" y="222" text-anchor="middle" fill="${col}" FONT font-size="15" font-weight="800">${label}: ${F(tt)}s</text>`; };
return `<svg width="640" height="250" viewBox="0 0 640 250">
${clock(180, t, "#4CC9F0", "Earth")}
${clock(460, t / gamma, "#F87171", "Fast ship")}
<text x="320" y="24" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Time Dilation at ${F(P.beta)}c (gamma = ${F(gamma)})</text>
</svg>`;""",
    "wave_interference": _HEAD + """
const cx = 320, cy = 96, half = P.separation / 2, lam = P.wavelength;
let rings = "";
for (const sx of [cx - half, cx + half]) for (let i = 0; i < 5; i++) {
  const r = ((t * 42 * P.speed + i * lam) % (lam * 5));
  rings += `<circle cx="${F(sx)}" cy="${cy}" r="${F(r)}" fill="none" stroke="#4CC9F0" stroke-width="2" opacity="${F(Math.max(0, 0.75 - r / (lam * 6)))}"/>`; }
let d = ""; const ph = t * 5 * P.speed;
for (let x = 70; x <= 570; x += 4) {
  const y = 205 + (Math.sin((x - (cx - half)) / lam * 6.283 - ph) + Math.sin((x - (cx + half)) / lam * 6.283 - ph)) * 13;
  d += (x === 70 ? "M" : "L") + F(x) + " " + F(y) + " "; }
return `<svg width="640" height="250" viewBox="0 0 640 250">
${rings}
<circle cx="${F(cx - half)}" cy="${cy}" r="8" fill="#FFE66D" stroke="#FFFFFF" stroke-width="2"/>
<circle cx="${F(cx + half)}" cy="${cy}" r="8" fill="#FFE66D" stroke="#FFFFFF" stroke-width="2"/>
<path d="${d}" fill="none" stroke="#F4A261" stroke-width="3"/>
<text x="320" y="24" text-anchor="middle" fill="#E9C46A" FONT font-size="16" font-weight="800">Wave Interference — crests add, troughs cancel</text>
</svg>`;""",
}


def _clean_params(name: str, params: dict | None) -> dict[str, float]:
    spec = _PARAM_SPECS[name]
    given = params or {}
    clean: dict[str, float] = {}
    for key, (default, lo, hi) in spec.items():
        try:
            value = float(given.get(key, default))
        except (TypeError, ValueError):
            value = default
        if not math.isfinite(value):
            value = default
        clean[key] = min(hi, max(lo, value))
    return clean


def get_sim_code(name: str, params: dict | None = None) -> str:
    """Return trusted JS (function body over ``t``) for a named simulation.

    Only numeric parameters are accepted; each is clamped to a safe range
    and injected as JSON, so no text injection is possible.  Unknown
    simulation names raise ValueError.
    """
    if name not in _BODIES:
        raise ValueError(f"Unknown simulation {name!r}; choose from {SIM_NAMES}")
    clean = _clean_params(name, params)
    body = _BODIES[name].replace("__PARAMS__", json.dumps(clean))
    return body.replace(" FONT ", f" {_FONT} ")
