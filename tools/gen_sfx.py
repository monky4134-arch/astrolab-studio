"""
Generate subtle, studio-clean UI & astrophysics documentary sound effects in assets/sfx/
plus a seamless loopable Ambient Space Documentary music bed in assets/music/
using pure numpy + wave (zero external audio downloads or copyright issues).
Any user-supplied .mp3/.wav with the same name automatically takes precedence.
"""
from pathlib import Path
import wave
import numpy as np

SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _has_sfx(sfx_dir: Path, stem: str) -> bool:
    return any((sfx_dir / f"{stem}{ext}").exists() for ext in (".wav", ".mp3", ".ogg", ".m4a"))


def generate_default_sfx(sfx_dir: Path) -> None:
    sfx_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    # 1. pop.wav — crisp short upward pitch-envelope bubble pop (0.12s)
    if not _has_sfx(sfx_dir, "pop"):
        t = np.linspace(0, 0.12, int(SAMPLE_RATE * 0.12), endpoint=False)
        freq = 280.0 + 520.0 * (t / 0.12) ** 0.6
        env = np.exp(-t * 28.0) * np.minimum(1.0, t / 0.008)
        pop = 0.45 * env * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
        _write_wav(sfx_dir / "pop.wav", pop)
        generated.append("pop.wav")

    # 2. whoosh.wav — soft bandpass-swept air whoosh (0.28s)
    if not _has_sfx(sfx_dir, "whoosh"):
        rng = np.random.default_rng(42)
        n = int(SAMPLE_RATE * 0.28)
        t = np.linspace(0, 0.28, n, endpoint=False)
        noise = rng.standard_normal(n)
        kernel = np.ones(24) / 24.0
        smooth_noise = np.convolve(noise, kernel, mode="same")
        env = np.sin(np.pi * t / 0.28) ** 1.6
        whoosh = 0.38 * env * smooth_noise / (np.max(np.abs(smooth_noise)) + 1e-6)
        _write_wav(sfx_dir / "whoosh.wav", whoosh)
        generated.append("whoosh.wav")

    # 3. ding.wav — gentle warm bell chime (0.45s)
    if not _has_sfx(sfx_dir, "ding"):
        t = np.linspace(0, 0.45, int(SAMPLE_RATE * 0.45), endpoint=False)
        env = np.exp(-t * 7.5) * np.minimum(1.0, t / 0.006)
        ding = 0.35 * env * (
            0.75 * np.sin(2 * np.pi * 880.0 * t)
            + 0.25 * np.sin(2 * np.pi * 1760.0 * t)
        )
        _write_wav(sfx_dir / "ding.wav", ding)
        generated.append("ding.wav")

    # 4. cosmic_boom.wav — cinematic deep sub-bass reveal boom (0.85s)
    if not _has_sfx(sfx_dir, "cosmic_boom"):
        t = np.linspace(0, 0.85, int(SAMPLE_RATE * 0.85), endpoint=False)
        freq = 110.0 * np.exp(-t * 2.4) + 38.0
        env = np.exp(-t * 3.8) * np.minimum(1.0, t / 0.015)
        sub = np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
        harm = 0.28 * np.sin(2 * np.pi * np.cumsum(freq * 2.0) / SAMPLE_RATE) * np.exp(-t * 7.0)
        boom = 0.60 * env * (sub + harm)
        _write_wav(sfx_dir / "cosmic_boom.wav", boom)
        generated.append("cosmic_boom.wav")

    # 5. sparkle.wav — shimmering ascending cosmic arpeggio chime (0.55s)
    if not _has_sfx(sfx_dir, "sparkle"):
        dur = 0.55
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        sig = np.zeros(n, dtype=np.float64)
        notes = [1046.5, 1318.5, 1568.0, 2093.0]  # C6, E6, G6, C7
        for idx, f in enumerate(notes):
            start = idx * 0.075
            mask = t >= start
            lt = t[mask] - start
            env = np.exp(-lt * 10.0) * np.minimum(1.0, lt / 0.008)
            sig[mask] += 0.22 * env * np.sin(2 * np.pi * f * lt)
        _write_wav(sfx_dir / "sparkle.wav", sig)
        generated.append("sparkle.wav")

    # 6. sci_fi_blip.wav — sleek holographic AI telemetry chirp for A.R.I.A. (0.22s)
    if not _has_sfx(sfx_dir, "sci_fi_blip"):
        t = np.linspace(0, 0.22, int(SAMPLE_RATE * 0.22), endpoint=False)
        f1 = np.where(t < 0.09, 740.0, 1180.0)
        env = np.minimum(1.0, t / 0.006) * np.exp(-np.maximum(0.0, t - 0.09) * 18.0)
        blip = 0.30 * env * (0.8 * np.sin(2 * np.pi * np.cumsum(f1) / SAMPLE_RATE) + 0.2 * np.sin(2 * np.pi * 2360.0 * t))
        _write_wav(sfx_dir / "sci_fi_blip.wav", blip)
        generated.append("sci_fi_blip.wav")

    # 7. chalk.wav — soft rhythmic whiteboard/chalkboard scribble (0.32s)
    if not _has_sfx(sfx_dir, "chalk"):
        rng = np.random.default_rng(99)
        n = int(SAMPLE_RATE * 0.32)
        t = np.linspace(0, 0.32, n, endpoint=False)
        noise = rng.standard_normal(n)
        # High-mid scratch texture via diff + slight smoothing
        band = np.diff(noise, prepend=noise[0])
        kernel = np.ones(6) / 6.0
        band = np.convolve(band, kernel, mode="same")
        pulse = (0.55 + 0.45 * np.sin(2 * np.pi * 16.0 * t)) * np.sin(np.pi * t / 0.32)
        chalk = 0.26 * pulse * band / (np.max(np.abs(band)) + 1e-6)
        _write_wav(sfx_dir / "chalk.wav", chalk)
        generated.append("chalk.wav")

    # 8. boing.wav — playful cartoon spring pitch wobble for funny moments (0.34s)
    if not _has_sfx(sfx_dir, "boing"):
        t = np.linspace(0, 0.34, int(SAMPLE_RATE * 0.34), endpoint=False)
        freq = 220.0 + 180.0 * (t / 0.34) + 55.0 * np.sin(2 * np.pi * 24.0 * t) * np.exp(-t * 5.0)
        env = np.exp(-t * 7.5) * np.minimum(1.0, t / 0.008)
        boing = 0.40 * env * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
        _write_wav(sfx_dir / "boing.wav", boing)
        generated.append("boing.wav")

    # 9. wow_shimmer.wav — ascending cosmic wonder swell for amazed moments (0.65s)
    if not _has_sfx(sfx_dir, "wow_shimmer"):
        dur = 0.65
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        sig = np.zeros(n, dtype=np.float64)
        for idx, f in enumerate([523.25, 659.25, 783.99, 1046.5, 1318.5]):
            st = idx * 0.06
            mask = t >= st
            lt = t[mask] - st
            env = np.minimum(1.0, lt / 0.04) * np.exp(-lt * 4.5)
            sig[mask] += 0.18 * env * (np.sin(2 * np.pi * f * lt) + 0.35 * np.sin(2 * np.pi * f * 2.0 * lt))
        _write_wav(sfx_dir / "wow_shimmer.wav", sig)
        generated.append("wow_shimmer.wav")

    # 10. gasp_whoosh.wav — punchy quick reveal whoosh for dramatic_punch_in / shocked beats (0.24s)
    if not _has_sfx(sfx_dir, "gasp_whoosh"):
        rng = np.random.default_rng(77)
        dur = 0.24
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        kernel = np.ones(12) / 12.0
        smooth = np.convolve(noise, kernel, mode="same")
        env = (t / dur) ** 0.7 * np.exp(-np.maximum(0.0, t - 0.14) * 30.0)
        freq = 180.0 + 480.0 * (t / dur)
        tone = 0.28 * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE) * env
        gw = 0.45 * env * smooth / (np.max(np.abs(smooth)) + 1e-6) + tone
        _write_wav(sfx_dir / "gasp_whoosh.wav", gw)
        generated.append("gasp_whoosh.wav")

    # 11. comic_pop.wav — playful upbeat double-pop accent for funny banter (0.24s)
    if not _has_sfx(sfx_dir, "comic_pop"):
        dur = 0.24
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        sig = np.zeros(n, dtype=np.float64)
        for st, f0, f1 in [(0.0, 320.0, 680.0), (0.10, 460.0, 960.0)]:
            mask = (t >= st) & (t < st + 0.10)
            lt = t[mask] - st
            freq = f0 + (f1 - f0) * (lt / 0.10) ** 0.55
            env = np.exp(-lt * 32.0) * np.minimum(1.0, lt / 0.006)
            sig[mask] += 0.42 * env * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
        _write_wav(sfx_dir / "comic_pop.wav", sig)
        generated.append("comic_pop.wav")

    if generated:
        print(f"[SFX] Generated {', '.join(generated)} in {sfx_dir}")


def generate_ambient_space_music(music_dir: Path) -> Path:
    """
    Generate a warm, gentle, seamlessly loopable 24-second Ambient Space Documentary
    music bed (Dm9 -> Bbmaj7 -> Fmaj7 -> Csus2) in assets/music/space_ambient_bed.wav.
    """
    music_dir.mkdir(parents=True, exist_ok=True)
    out_wav = music_dir / "space_ambient_bed.wav"
    if out_wav.exists() and out_wav.stat().st_size > 100_000:
        return out_wav

    dur = 24.0
    n = int(SAMPLE_RATE * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    mix = np.zeros(n, dtype=np.float64)

    # 4 warm space-documentary chords, 6 seconds each
    chords = [
        [146.83, 220.00, 261.63, 329.63, 349.23],  # Dm9
        [116.54, 174.61, 220.00, 293.66, 349.23],  # Bbmaj7
        [174.61, 220.00, 261.63, 329.63, 392.00],  # Fmaj9
        [130.81, 196.00, 220.00, 293.66, 329.63],  # C6/9
    ]
    seg_dur = 6.0
    for c_idx, freqs in enumerate(chords):
        start = c_idx * seg_dur
        end = start + seg_dur
        mask = (t >= start) & (t < end)
        lt = t[mask] - start
        # Smooth crossfade envelope per chord
        fade_in = np.minimum(1.0, lt / 1.2)
        fade_out = np.minimum(1.0, (seg_dur - lt) / 1.2)
        env = fade_in * fade_out
        pad = np.zeros_like(lt)
        for f in freqs:
            # Gentle detuned cosmic sine pad
            pad += 0.55 * np.sin(2 * np.pi * f * lt)
            pad += 0.25 * np.sin(2 * np.pi * (f * 1.003) * lt + 0.7)
            pad += 0.12 * np.sin(2 * np.pi * (f * 0.5) * lt)  # soft sub warmth
        pad /= len(freqs)
        # Subtle slow breathing LFO
        lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * lt)
        mix[mask] += 0.34 * env * lfo * pad

    # Delicate sparse cosmic chime plucks every 3 seconds
    chime_notes = [587.33, 659.25, 523.25, 698.46, 587.33, 523.25, 659.25, 783.99]
    for i, f in enumerate(chime_notes):
        start = i * 3.0 + 0.6
        mask = (t >= start) & (t < min(dur, start + 2.2))
        lt = t[mask] - start
        env = np.exp(-lt * 2.2) * np.minimum(1.0, lt / 0.03)
        mix[mask] += 0.075 * env * np.sin(2 * np.pi * f * lt)

    # Seamless loop edge smoothing (0.2s fade at very start & end)
    edge = int(SAMPLE_RATE * 0.2)
    mix[:edge] *= np.linspace(0, 1, edge)
    mix[-edge:] *= np.linspace(1, 0, edge)

    # Normalize gently to -14 dB peak so it sits smoothly behind narration
    peak = np.max(np.abs(mix)) + 1e-6
    mix = mix / peak * 0.28
    _write_wav(out_wav, mix)
    print(f"[Music] Generated ambient space documentary bed: {out_wav}")
    return out_wav


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    generate_default_sfx(base / "assets" / "sfx")
    generate_ambient_space_music(base / "assets" / "music")
