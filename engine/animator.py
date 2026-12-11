from collections import deque
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def find_asset(directory: Path, stem: str) -> Path | None:
    """Find an asset file by stem supporting .png, .jpg, .jpeg, .webp."""
    if not directory.exists():
        return None
    for ext in IMAGE_EXTENSIONS:
        candidate = directory / f"{stem}{ext}"
        if candidate.exists():
            return candidate
    return None


def remove_outer_white_bg(img: Image.Image, white_threshold: int = 236) -> Image.Image:
    """
    Ensure clean alpha transparency on a character sprite.
    If borders are already transparent, return unchanged.
    Otherwise, run a 4-connected border flood-fill to remove only the outer
    solid white background while keeping opaque white fill inside the character.
    """
    rgba = img.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape

    border_alpha = np.concatenate(
        [arr[0, :, 3], arr[h - 1, :, 3], arr[:, 0, 3], arr[:, w - 1, 3]]
    )
    if np.mean(border_alpha < 128) > 0.15:
        return rgba

    is_white = (
        (arr[:, :, 0] >= white_threshold)
        & (arr[:, :, 1] >= white_threshold)
        & (arr[:, :, 2] >= white_threshold)
    )

    visited = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    for x in range(w):
        if is_white[0, x] and not visited[0, x]:
            visited[0, x] = True
            queue.append((0, x))
        if is_white[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            queue.append((h - 1, x))
    for y in range(h):
        if is_white[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            queue.append((y, 0))
        if is_white[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            queue.append((y, w - 1))

    while queue:
        cy, cx = queue.popleft()
        if cy > 0 and not visited[cy - 1, cx] and is_white[cy - 1, cx]:
            visited[cy - 1, cx] = True
            queue.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx] and is_white[cy + 1, cx]:
            visited[cy + 1, cx] = True
            queue.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1] and is_white[cy, cx - 1]:
            visited[cy, cx - 1] = True
            queue.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1] and is_white[cy, cx + 1]:
            visited[cy, cx + 1] = True
            queue.append((cy, cx + 1))

    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


class OrganicNoise:
    """
    Seeded multi-frequency non-harmonic noise generator.
    Combines 4 incommensurate slow frequencies so motion never loops or feels robotic.
    """

    def __init__(self, seed: int) -> None:
        rng = random.Random(seed)
        self.freqs = [0.31, 0.73, 1.29, 2.17]
        self.amps = [0.46, 0.28, 0.16, 0.10]
        self.phases = [rng.uniform(0.0, math.tau) for _ in self.freqs]

    def sample(self, t: float, speed: float = 1.0) -> float:
        val = 0.0
        for f, a, p in zip(self.freqs, self.amps, self.phases):
            val += a * math.sin(t * speed * f * math.tau * 0.35 + p)
        return val  # roughly in [-1.0, 1.0]


class Spring1D:
    """Critically-damped / slightly underdamped spring for natural ease-out + tiny settle."""

    def __init__(self, stiffness: float = 120.0, damping: float = 18.0, initial: float = 0.0) -> None:
        self.stiffness = stiffness
        self.damping = damping
        self.value = initial
        self.velocity = 0.0

    def impulse(self, strength: float) -> None:
        self.velocity += strength

    def update(self, target: float, dt: float) -> float:
        dt = min(0.05, max(0.001, dt))
        accel = self.stiffness * (target - self.value) - self.damping * self.velocity
        self.velocity += accel * dt
        self.value += self.velocity * dt
        return self.value


def detect_emphasis_peaks(rms: np.ndarray, fps: int, min_gap_sec: float = 0.40) -> list[float]:
    """Detect stressed word/syllable emphasis timestamps from per-frame RMS energy."""
    if len(rms) < 3:
        return []
    peak = float(np.max(rms))
    if peak <= 1e-5:
        return []

    threshold = peak * 0.58
    min_gap_frames = max(1, int(min_gap_sec * fps))
    peaks: list[float] = []
    last_idx = -min_gap_frames

    for i in range(1, len(rms) - 1):
        if rms[i] >= threshold and rms[i] >= rms[i - 1] and rms[i] >= rms[i + 1]:
            if i - last_idx >= min_gap_frames:
                peaks.append(i / fps)
                last_idx = i
    return peaks


class OrganicMotionController:
    """
    Drives realistic, non-repetitive character motion:
    - Multi-frequency organic noise for breathing and subtle micro-sway
    - Audio-emphasis-driven spring physics for head nods & subtle forward leans
    - Weighted random pose/stillness state machine (never repeats twice in a row)
    - Irregular blink timing + occasional quick double-blinks
    - Subtle listener acknowledgments so the non-speaking character is alive
    """

    STATES = [
        ("calm_still", 0.0, 0.0),
        ("slight_left", -3.2, -2.0),
        ("slight_right", 3.2, 2.0),
        ("lean_in", 1.8, 5.0),
        ("relaxed_tilt", -2.0, 1.0),
    ]

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.breath_noise = OrganicNoise(seed + 11)
        self.sway_noise = OrganicNoise(seed + 23)

        self.head_tilt_spring = Spring1D(stiffness=95.0, damping=16.5)
        self.head_nod_spring = Spring1D(stiffness=150.0, damping=18.0)
        self.lean_spring = Spring1D(stiffness=80.0, damping=15.0)

        # Pre-generate irregular blink schedule with occasional double-blinks
        self.blink_windows: list[tuple[float, float]] = []
        t_c = self.rng.uniform(1.6, 3.8)
        while t_c < 600.0:
            dur = self.rng.uniform(0.11, 0.15)
            self.blink_windows.append((t_c, t_c + dur))
            if self.rng.random() < 0.18:
                # Quick natural double-blink
                t2 = t_c + dur + self.rng.uniform(0.12, 0.20)
                self.blink_windows.append((t2, t2 + 0.11))
                t_c = t2
            t_c += self.rng.uniform(2.2, 5.2)

        # Pre-generate subtle listener nod moments
        self.listener_nod_times: list[float] = []
        t_n = self.rng.uniform(2.5, 5.5)
        while t_n < 600.0:
            self.listener_nod_times.append(t_n)
            t_n += self.rng.uniform(3.8, 7.2)

        # Weighted random posture state machine (never repeats twice in a row)
        self._state_name = "calm_still"
        self._state_tilt = 0.0
        self._state_lean = 0.0
        self._next_state_t = self.rng.uniform(1.5, 3.4)
        self._triggered_peaks: set[tuple[int, int]] = set()
        self._triggered_listener_nods: set[int] = set()
        self._last_t = -1.0

    def is_blinking(self, t: float) -> bool:
        for s, e in self.blink_windows:
            if s <= t < e:
                return True
            if s > t:
                break
        return False

    def _advance_state_machine(self, t: float) -> None:
        if t < self._next_state_t:
            return
        candidates = [s for s in self.STATES if s[0] != self._state_name]
        # Give calm_still slightly higher weight so characters don't fidget nonstop
        weights = [2.2 if s[0] == "calm_still" else 1.0 for s in candidates]
        chosen = self.rng.choices(candidates, weights=weights, k=1)[0]
        self._state_name, self._state_tilt, self._state_lean = chosen
        self._next_state_t = t + self.rng.uniform(1.4, 3.8)

    def update(
        self,
        t: float,
        is_speaking: bool,
        seg_index: int = 0,
        rel_t: float = 0.0,
        emphasis_peaks: list[float] | None = None,
    ) -> dict:
        """Advance organic motion physics and return transform parameters for the rig."""
        dt = 1.0 / 30.0 if self._last_t < 0 or t <= self._last_t else min(0.05, t - self._last_t)
        self._last_t = t

        self._advance_state_machine(t)

        # Trigger spring impulses on speech emphasis peaks
        if is_speaking and emphasis_peaks:
            for p_idx, peak_t in enumerate(emphasis_peaks):
                key = (seg_index, p_idx)
                if key not in self._triggered_peaks and abs(rel_t - peak_t) < 0.045:
                    self._triggered_peaks.add(key)
                    self.head_nod_spring.impulse(self.rng.uniform(22.0, 36.0))
                    self.head_tilt_spring.impulse(self.rng.uniform(-14.0, 14.0))
                    self.lean_spring.impulse(self.rng.uniform(8.0, 16.0))
        elif not is_speaking:
            # Subtle occasional listener nod
            for n_idx, nod_t in enumerate(self.listener_nod_times):
                if n_idx not in self._triggered_listener_nods and abs(t - nod_t) < 0.045:
                    self._triggered_listener_nods.add(n_idx)
                    self.head_nod_spring.impulse(self.rng.uniform(14.0, 22.0))

        # Organic multi-frequency micro-sway & breathing
        breath = self.breath_noise.sample(t, speed=0.85) * 0.008  # +/- 0.8% subtle chest breathing
        sway = self.sway_noise.sample(t, speed=0.75)

        target_tilt = self._state_tilt + sway * (1.8 if is_speaking else 0.9)
        target_lean = self._state_lean * (1.0 if is_speaking else 0.45)

        head_angle = self.head_tilt_spring.update(target_tilt, dt)
        head_nod_y = self.head_nod_spring.update(0.0, dt) * 0.22  # subtle vertical nod pixels
        lean_x = self.lean_spring.update(target_lean, dt)

        return {
            "head_angle": max(-6.5, min(6.5, head_angle)),
            "head_nod_y": max(-4.0, min(7.0, head_nod_y)),
            "lean_x": max(-8.0, min(8.0, lean_x)),
            "breath_scale_y": 1.0 + breath,
            "blinking": self.is_blinking(t),
        }
