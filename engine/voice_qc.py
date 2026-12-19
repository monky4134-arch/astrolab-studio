"""Voice quality control (engine/voice_qc.py).

Per-clip loudness/silence metrics, outlier detection across a batch of
clips (the ones worth re-recording), and loudness normalization.
Pure stdlib (wave + array/math); numpy is used opportunistically when
available.  ffmpeg loudnorm is used for normalization when present.
"""
from __future__ import annotations

import array
import math
import shutil
import statistics
import subprocess
import wave
from pathlib import Path

_SILENCE_DBFS = -50.0


def _read_samples(path: Path) -> tuple[list[float], int, int]:
    """Return (mono float samples in [-1,1], sample_rate, channels)."""
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
    if width == 2:
        raw = array.array("h")
        raw.frombytes(frames)
        scale = 32768.0
    elif width == 4:
        raw = array.array("i")
        raw.frombytes(frames)
        scale = 2147483648.0
    elif width == 1:
        raw = array.array("b", bytes(b - 128 for b in frames))
        scale = 128.0
    else:
        raise ValueError(f"Unsupported sample width {width} in {path}")
    if channels > 1:
        mono = [sum(raw[i:i + channels]) / (channels * scale)
                for i in range(0, len(raw) - channels + 1, channels)]
    else:
        mono = [v / scale for v in raw]
    return mono, rate, channels


def _dbfs(value: float) -> float:
    return 20.0 * math.log10(value) if value > 0 else -120.0


def analyze_wav(path: str | Path) -> dict:
    """Loudness/silence metrics for one WAV file."""
    p = Path(path)
    samples, rate, channels = _read_samples(p)
    duration = len(samples) / rate if rate else 0.0
    if not samples:
        return {"path": str(p), "duration_sec": 0.0, "sample_rate": rate,
                "channels": channels, "rms_dbfs": -120.0, "peak_dbfs": -120.0,
                "silence_ratio": 1.0}
    try:
        import numpy as np

        arr = np.asarray(samples, dtype=np.float64)
        rms = float(np.sqrt(np.mean(arr ** 2)))
        peak = float(np.max(np.abs(arr)))
        silence = float(np.mean(np.abs(arr) < 10 ** (_SILENCE_DBFS / 20.0)))
    except ImportError:
        rms = math.sqrt(sum(s * s for s in samples) / len(samples))
        peak = max(abs(s) for s in samples)
        thresh = 10 ** (_SILENCE_DBFS / 20.0)
        silence = sum(1 for s in samples if abs(s) < thresh) / len(samples)
    return {
        "path": str(p),
        "duration_sec": round(duration, 3),
        "sample_rate": rate,
        "channels": channels,
        "rms_dbfs": round(_dbfs(rms), 2),
        "peak_dbfs": round(_dbfs(peak), 2),
        "silence_ratio": round(silence, 4),
    }


def analyze_clips_audio(paths) -> dict:
    """Batch metrics + outliers worth re-recording.

    A clip is an outlier when its RMS deviates from the batch median by
    more than 6 dB, or when more than 45% of it is silence.
    """
    clips = []
    errors = []
    for path in paths:
        try:
            clips.append(analyze_wav(path))
        except Exception as exc:
            errors.append({"path": str(path), "error": str(exc)})
    outliers = []
    recommendations = []
    if clips:
        median_rms = statistics.median(c["rms_dbfs"] for c in clips)
        for c in clips:
            reasons = []
            delta = c["rms_dbfs"] - median_rms
            if delta > 6.0:
                reasons.append(f"{delta:.1f} dB louder than batch median")
            elif delta < -6.0:
                reasons.append(f"{-delta:.1f} dB quieter than batch median")
            if c["silence_ratio"] > 0.45:
                reasons.append(f"{c['silence_ratio']:.0%} silence")
            if c["peak_dbfs"] > -0.3:
                reasons.append("peak near clipping")
            if reasons:
                outliers.append({**c, "reasons": reasons})
                recommendations.append(
                    f"Re-record or normalize {Path(c['path']).name}: {'; '.join(reasons)}"
                )
        if not outliers:
            recommendations.append("All clips within 6 dB of the batch median; no re-takes needed.")
    return {"clips": clips, "errors": errors, "outliers": outliers,
            "recommendations": recommendations}


def normalize_wav(in_path: str | Path, out_path: str | Path,
                  target_dbfs: float = -16.0) -> Path:
    """Normalize loudness to ``target_dbfs`` RMS (ffmpeg loudnorm if present)."""
    src, dst = Path(in_path), Path(out_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = None
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = None
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if ffmpeg:
        try:
            from engine.proc_utils import silent_popen_kwargs
            popen_kw = silent_popen_kwargs()
        except Exception:
            popen_kw = {}
        cmd = [ffmpeg, "-y", "-i", str(src),
               "-af", f"loudnorm=I={target_dbfs}:TP=-1.5:LRA=11",
               "-ar", "48000", str(dst)]
        proc = subprocess.run(cmd, capture_output=True, text=True, **popen_kw)
        if proc.returncode == 0 and dst.exists():
            return dst
    # Fallback: linear gain toward the RMS target, peak-limited.
    samples, rate, channels = _read_samples(src)
    if samples:
        rms = math.sqrt(sum(s * s for s in samples) / len(samples))
        peak = max(abs(s) for s in samples) or 1.0
        gain = (10 ** (target_dbfs / 20.0)) / rms if rms > 0 else 1.0
        gain = min(gain, 0.98 / peak)
    else:
        gain = 1.0
    with wave.open(str(src), "rb") as wf:
        params = wf.getparams()
    out = array.array("h")
    for s in samples:
        v = max(-1.0, min(1.0, s * gain))
        for _ in range(channels):
            out.append(int(v * 32767))
    with wave.open(str(dst), "wb") as wf:
        wf.setparams(params._replace(sampwidth=2))
        wf.writeframes(out.tobytes())
    return dst
