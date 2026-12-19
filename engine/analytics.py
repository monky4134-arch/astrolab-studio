"""YouTube retention analytics (engine/analytics.py).

Reads a YouTube Studio audience-retention CSV export (column names are
matched flexibly), finds the biggest drop-off points, optionally maps
them to episode chapters/clips, returns plain-language recommendations,
and persists recent retention lessons into channel_profile.json so
director.py can adapt future hooks and pacing automatically.
"""
from __future__ import annotations

import csv
import json
import os
import time
from pathlib import Path

_TIME_HINTS = ("elapsed", "timestamp", "time", "seconds", "position")
_RETENTION_HINTS = ("retention", "relative", "audience", "watch", "percent", "%")


def _parse_time(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    if ":" in value:
        parts = value.split(":")
        try:
            total = 0.0
            for part in parts:
                total = total * 60 + float(part)
            return total
        except ValueError:
            return None
    try:
        return float(value.rstrip("s"))
    except ValueError:
        return None


def _parse_raw_number(value: str) -> tuple[float | None, bool]:
    raw = (value or "").strip()
    has_pct = "%" in raw
    cleaned = raw.replace("%", "").strip()
    try:
        return float(cleaned), has_pct
    except ValueError:
        return None, has_pct


def _read_series(csv_path: Path) -> list[tuple[float, float]]:
    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        return []
    header = [c.strip().lower() for c in rows[0]]
    time_idx = next((i for i, h in enumerate(header)
                     if any(k in h for k in _TIME_HINTS)), 0)
    ret_idx = next((i for i, h in enumerate(header)
                    if i != time_idx and any(k in h for k in _RETENTION_HINTS)), 1)
    header_has_pct = "%" in (header[ret_idx] if ret_idx < len(header) else "")

    raw_points: list[tuple[float, float, bool]] = []
    for row in rows[1:]:
        if len(row) <= max(time_idx, ret_idx):
            continue
        t = _parse_time(row[time_idx])
        v, has_pct = _parse_raw_number(row[ret_idx])
        if t is not None and v is not None:
            raw_points.append((t, v, has_pct))

    if not raw_points:
        return []

    # Determine column scale once across the entire series so trailing values
    # <= 1.5% are never misread as 100%+ ratios.
    is_pct_scale = header_has_pct or any(p[2] for p in raw_points) or max(p[1] for p in raw_points) > 1.5
    series = [(t, (v / 100.0 if is_pct_scale else v)) for t, v, _ in raw_points]
    series.sort()
    return series


def _fmt(sec: float) -> str:
    sec = max(0, int(round(sec)))
    return f"{sec // 60}:{sec % 60:02d}"


def analyze_retention(csv_path: str | Path,
                      chapters: list[tuple[float, str]] | None = None) -> dict:
    """Analyze a retention CSV; ``chapters`` is [(start_sec, title), ...]."""
    series = _read_series(Path(csv_path))
    if len(series) < 3:
        return {"points": len(series), "drop_offs": [], "recommendations":
                ["Not enough retention data points to analyze."]}
    duration = series[-1][0]
    avg = sum(r for _, r in series) / len(series)

    def chapter_at(t: float) -> str:
        if not chapters:
            return ""
        current = ""
        for start, title in sorted(chapters):
            if start <= t:
                current = title
        return current

    window = max(15.0, duration * 0.02)
    drops = []
    for i, (t, r) in enumerate(series):
        j = next((k for k in range(i + 1, len(series))
                  if series[k][0] >= t + window), None)
        if j is None:
            break
        drops.append((r - series[j][1], t, series[j][0]))
    drops.sort(reverse=True)
    drop_offs = []
    used: list[float] = []
    for delta, t0, t1 in drops:
        if delta <= 0.01 or any(abs(t0 - u) < window for u in used):
            continue
        used.append(t0)
        drop_offs.append({
            "at_sec": round(t0, 1),
            "at": _fmt(t0),
            "drop": round(delta, 4),
            "chapter": chapter_at(t0),
        })
        if len(drop_offs) >= 5:
            break

    hook = [r for t, r in series if t <= 30]
    hook_retention = hook[-1] if hook else series[0][1]
    recommendations = []
    if hook_retention < 0.6:
        recommendations.append(
            f"Weak hook: only {hook_retention:.0%} still watching at 0:30 — "
            "open with the payoff/question before any intro.")
    elif hook_retention >= 0.8:
        recommendations.append(
            f"Strong hook: {hook_retention:.0%} retained at 0:30; reuse this opening pattern.")
    else:
        recommendations.append(f"Hook retention at 0:30 is {hook_retention:.0%}; "
                               "tightening the first 15 seconds should lift it.")
    for d in drop_offs[:3]:
        where = f" during '{d['chapter']}'" if d["chapter"] else ""
        recommendations.append(
            f"Boredom point at {d['at']}{where}: retention falls "
            f"{d['drop']:.0%} shortly after — shorten, add a visual change, "
            "or move the payoff earlier.")
    recommendations.append(
        f"Average retention {avg:.0%} over {_fmt(duration)}; "
        + ("healthy for science explainers." if avg >= 0.45
           else "below the ~45% healthy mark — consider shorter episodes."))
    return {
        "points": len(series),
        "duration_sec": round(duration, 1),
        "average_retention": round(avg, 4),
        "hook_retention_30s": round(hook_retention, 4),
        "drop_offs": drop_offs,
        "recommendations": recommendations,
    }


def save_retention_feedback(
    report: dict,
    channel_profile_path: str | Path,
    episode_title: str = "",
    max_history: int = 5,
) -> dict:
    """Persist a compact summary of a retention report into channel_profile.json."""
    path = Path(channel_profile_path)
    profile: dict = {}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                profile = loaded
        except Exception:
            profile = {}

    history = profile.get("retention_history")
    if not isinstance(history, list):
        history = []

    entry = {
        "episode": (episode_title or "Untitled Episode").strip(),
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "duration_sec": report.get("duration_sec", 0.0),
        "hook_retention_30s": report.get("hook_retention_30s", 0.0),
        "average_retention": report.get("average_retention", 0.0),
        "top_drop_offs": (report.get("drop_offs") or [])[:3],
        "recommendations": (report.get("recommendations") or [])[:4],
    }
    history.append(entry)
    history = history[-max(1, int(max_history)):]
    profile["retention_history"] = history

    # Aggregate high-level learned pacing directives for the AI director.
    avg_hook = sum(float(h.get("hook_retention_30s") or 0.0) for h in history) / len(history)
    avg_ret = sum(float(h.get("average_retention") or 0.0) for h in history) / len(history)
    rules: list[str] = []
    if avg_hook < 0.65:
        rules.append("Open immediately in the first 8 seconds with a paradox, bold number, or visual surprise before any channel intro.")
    if avg_ret < 0.45:
        rules.append("Keep dialogue clips punchy (6-12s max) and trigger a visual mode/camera/sim shift every 15-20 seconds.")
    else:
        rules.append("Maintain strong visual rhythm and payoff pacing that keeps average retention above 45%.")
    profile["learned_pacing_rules"] = rules

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return profile


def build_director_retention_prompt(channel_profile_path: str | Path) -> str:
    """Format recent retention lessons from channel_profile.json into a Director prompt snippet."""
    path = Path(channel_profile_path)
    if not path.is_file():
        return ""
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return ""
    if not isinstance(profile, dict):
        return ""
    history = profile.get("retention_history") or []
    rules = profile.get("learned_pacing_rules") or []
    if not history and not rules:
        return ""

    lines = ["AUDIENCE RETENTION FEEDBACK (from recent AstroLab episodes):"]
    for h in history[-3:]:
        ep = h.get("episode", "Episode")
        hk = float(h.get("hook_retention_30s") or 0.0)
        av = float(h.get("average_retention") or 0.0)
        drops = ", ".join(
            f"{d.get('at', '?')} ({d.get('chapter') or 'scene'})"
            for d in (h.get("top_drop_offs") or [])[:2]
        )
        drop_note = f" | drop-offs: {drops}" if drops else ""
        lines.append(f"- {ep}: 30s hook {hk:.0%}, avg {av:.0%}{drop_note}")
    for r in rules:
        lines.append(f"- DIRECTIVE: {r}")
    return "\n".join(lines)


def read_retention_series(csv_path: str | Path, max_points: int = 80) -> list[dict]:
    """Return downsampled [{"t": sec, "r": ratio}, ...] points for UI retention charts."""
    series = _read_series(Path(csv_path))
    if not series:
        return []
    step = max(1, len(series) // max(10, int(max_points)))
    sampled = series[::step]
    if sampled[-1] != series[-1]:
        sampled.append(series[-1])
    return [{"t": round(t, 1), "r": round(r, 4)} for t, r in sampled]
