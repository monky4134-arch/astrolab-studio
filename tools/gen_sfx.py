"""
Generate 3 subtle, clean placeholder UI sound effects (pop.wav, whoosh.wav, ding.wav)
in assets/sfx/ using pure numpy + wave. Any user-supplied .mp3/.wav with the same
name in assets/sfx/ will automatically take precedence.
"""
from pathlib import Path
import wave
import numpy as np

SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: np.ndarray) -> None:
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def generate_default_sfx(sfx_dir: Path) -> None:
    sfx_dir.mkdir(parents=True, exist_ok=True)
    # Only generate if directory has no audio files yet
    existing = list(sfx_dir.glob("*.mp3")) + list(sfx_dir.glob("*.wav"))
    if existing:
        return

    # 1. pop.wav — crisp short upward pitch-envelope bubble pop (0.12s)
    t = np.linspace(0, 0.12, int(SAMPLE_RATE * 0.12), endpoint=False)
    freq = 280.0 + 520.0 * (t / 0.12) ** 0.6
    env = np.exp(-t * 28.0) * np.minimum(1.0, t / 0.008)
    pop = 0.45 * env * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
    _write_wav(sfx_dir / "pop.wav", pop)

    # 2. whoosh.wav — soft bandpass-swept air whoosh (0.28s)
    rng = np.random.default_rng(42)
    n = int(SAMPLE_RATE * 0.28)
    t = np.linspace(0, 0.28, n, endpoint=False)
    noise = rng.standard_normal(n)
    # Simple moving-average lowpass for warm soft whoosh
    kernel = np.ones(24) / 24.0
    smooth_noise = np.convolve(noise, kernel, mode="same")
    env = np.sin(np.pi * t / 0.28) ** 1.6
    whoosh = 0.38 * env * smooth_noise / (np.max(np.abs(smooth_noise)) + 1e-6)
    _write_wav(sfx_dir / "whoosh.wav", whoosh)

    # 3. ding.wav — gentle warm bell chime (0.45s)
    t = np.linspace(0, 0.45, int(SAMPLE_RATE * 0.45), endpoint=False)
    env = np.exp(-t * 7.5) * np.minimum(1.0, t / 0.006)
    ding = 0.35 * env * (
        0.75 * np.sin(2 * np.pi * 880.0 * t)
        + 0.25 * np.sin(2 * np.pi * 1760.0 * t)
    )
    _write_wav(sfx_dir / "ding.wav", ding)
    print(f"[SFX] Generated placeholder pop.wav, whoosh.wav, ding.wav in {sfx_dir}")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    generate_default_sfx(base / "assets" / "sfx")
