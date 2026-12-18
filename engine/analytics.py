"""YouTube retention analytics (engine/analytics.py).

Reads a YouTube Studio audience-retention CSV export (column names are
matched flexibly), finds the biggest drop-off points, optionally maps
them to episode chapters/clips, and returns plain-language
recommendations the director can act on.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

_TIME_HINTS = ("elapsed", "timestamp", "time", "seconds", "position")
_RETENTION_HINTS = ("retention", "relative", "audience", "watch", "percent", "%")


def _parse_time(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    if ":" in value:  # mm:ss or hh:mm:ss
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


def _parse_percent(value: str) -> float | None:
    value = (value or "").strip().replace("%", "")
    try:
        v = float(value)
    except ValueError:
        return None
    return v / 100.0 if v > 1.5 else v  # accept 0-1 or 0-100 scales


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
    series = []
    for row in rows[1:]:
        if len(row) <= max(time_idx, ret_idx):
            continue
        t = _parse_time(row[time_idx])
        r = _parse_percent(row[ret_idx])
        if t is not None and r is not None:
            series.append((t, r))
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

    # Biggest drops over a ~15s window (or 2% of duration, whichever larger).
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
