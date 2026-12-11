from pathlib import Path

from PIL import Image, ImageDraw

from engine.animator import OrganicMotionController, find_asset, remove_outer_white_bg

INK = (18, 18, 18, 255)
WHITE = (255, 255, 255, 255)
MOUTH_DARK = (32, 32, 32, 255)
TONGUE = (180, 110, 110, 255)

# Normalized (0..1) neck-split and mouth coordinates matching the real hand-drawn PNGs
CHARACTER_GEOMETRY = {
    "doc": {
        "neck_x": 0.49,
        "neck_y": 0.455,
        "mouth_cx": 0.530,
        "mouth_cy": 0.378,
        "mouth_rx": 0.052,
        "mouth_ry": 0.032,
        "stroke_ratio": 0.010,
    },
    "friend": {
        "neck_x": 0.49,
        "neck_y": 0.460,
        "mouth_cx": 0.475,
        "mouth_cy": 0.375,
        "mouth_rx": 0.055,
        "mouth_ry": 0.032,
        "stroke_ratio": 0.010,
    },
}


def _draw_rhubarb_mouth_overlay(
    size: int,
    geo: dict,
    mouth_shape: str,
    emotion: str,
) -> Image.Image:
    """
    Create a crisp 2x-supersampled transparent overlay that masks ONLY the small mouth
    oval with opaque white and draws the matching hand-drawn black-ink Rhubarb mouth shape.
    """
    ss = 2
    s_size = size * ss
    overlay = Image.new("RGBA", (s_size, s_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    cx = geo["mouth_cx"] * s_size
    cy = geo["mouth_cy"] * s_size
    rx = geo["mouth_rx"] * s_size
    ry = geo["mouth_ry"] * s_size
    sw = max(3, int(round(geo["stroke_ratio"] * s_size)))

    # 1. Cleanly mask ONLY the original mouth region with opaque white
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=WHITE)

    happy = emotion in ("laughing", "excited")
    shocked = emotion == "shocked"

    # 2. Draw crisp black-ink Rhubarb mouth shape matched to original marker stroke weight
    if mouth_shape == "closed":
        if happy:
            draw.arc([cx - rx * 0.75, cy - ry * 0.7, cx + rx * 0.75, cy + ry * 0.6], start=15, end=165, fill=INK, width=sw)
        else:
            draw.arc([cx - rx * 0.65, cy - ry * 0.5, cx + rx * 0.65, cy + ry * 0.55], start=20, end=160, fill=INK, width=sw)

    elif mouth_shape == "small_open":
        w, h = rx * 0.55, ry * 0.48
        draw.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], radius=h * 0.8, fill=MOUTH_DARK, outline=INK, width=sw)

    elif mouth_shape == "wide_e":
        w = rx * (0.88 if happy else 0.80)
        h_top = ry * (0.58 if happy else 0.46)
        h_bot = ry * (0.72 if happy else 0.58)
        draw.rounded_rectangle([cx - w, cy - h_top, cx + w, cy + h_bot], radius=ry * 0.45, fill=MOUTH_DARK, outline=INK, width=sw)
        # Subtle upper teeth bar
        draw.rectangle([cx - w * 0.72, cy - h_top + sw * 0.4, cx + w * 0.72, cy - h_top + sw * 1.1], fill=WHITE)

    elif mouth_shape == "wide_open":
        w = rx * (0.78 if happy else 0.70)
        h_top = ry * 0.72
        h_bot = ry * (0.98 if shocked else 0.88)
        draw.ellipse([cx - w, cy - h_top, cx + w, cy + h_bot], fill=MOUTH_DARK, outline=INK, width=sw)
        draw.chord([cx - w * 0.55, cy + h_bot * 0.15, cx + w * 0.55, cy + h_bot - sw * 0.3], start=180, end=360, fill=TONGUE)

    elif mouth_shape == "round_o":
        r = rx * 0.44
        draw.ellipse([cx - r, cy - r * 1.05, cx + r, cy + r * 1.05], fill=MOUTH_DARK, outline=INK, width=sw)

    elif mouth_shape == "fv":
        w, h = rx * 0.65, ry * 0.46
        draw.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], radius=h * 0.7, fill=WHITE, outline=INK, width=sw)
        draw.line([(cx - w * 0.85, cy + h * 0.25), (cx + w * 0.85, cy + h * 0.25)], fill=INK, width=max(2, sw - 1))

    return overlay.resize((size, size), Image.Resampling.LANCZOS)


class RealArtCutoutRig:
    """
    Real-Art Hybrid Cutout Rig:
    - Uses the actual hand-drawn PNG assets (border flood-fill background removal)
    - Smart neck-split into grounded Lower Body+Legs + pivoting Head
    - Composites crisp Rhubarb phoneme mouth shapes directly onto the real head art
    - Swaps real expression PNGs (blink, shocked, laughing, facepalm) seamlessly while
      keeping Rhubarb lip-sync alive whenever speaking
    """

    def __init__(
        self,
        role: str,
        assets_dir: Path,
        canvas_size: int = 760,
        seed: int = 42,
    ) -> None:
        self.role = role
        self.canvas_size = canvas_size
        self.geo = CHARACTER_GEOMETRY[role]
        self.motion = OrganicMotionController(seed=seed)

        self.poses: dict[str, tuple[Image.Image, Image.Image]] = {}  # pose -> (body_img, head_img)
        self._mouth_cache: dict[tuple[str, str], Image.Image] = {}

        pose_names = [
            f"{role}_closed",
            f"{role}_blink",
            f"{role}_shocked",
            f"{role}_facepalm",
            f"{role}_laughing",
        ]
        for pose in pose_names:
            path = find_asset(assets_dir, pose)
            if path is not None:
                short_key = pose.replace(f"{role}_", "")
                self.poses[short_key] = self._load_and_split(path)

        if "closed" not in self.poses:
            raise FileNotFoundError(f"Missing required sprite '{role}_closed' in {assets_dir}")

    def _load_and_split(self, path: Path) -> tuple[Image.Image, Image.Image]:
        """Load real PNG, remove outer white bg via flood-fill, and split cleanly at neck."""
        img = Image.open(path).convert("RGBA")
        if img.size != (self.canvas_size, self.canvas_size):
            img = img.resize((self.canvas_size, self.canvas_size), Image.Resampling.LANCZOS)
        img = remove_outer_white_bg(img)

        neck_px = int(round(self.geo["neck_y"] * self.canvas_size))
        overlap = 8  # tiny overlap so head pivot never exposes a seam

        body = Image.new("RGBA", (self.canvas_size, self.canvas_size), (0, 0, 0, 0))
        body.paste(img.crop((0, neck_px - overlap, self.canvas_size, self.canvas_size)), (0, neck_px - overlap))

        head = Image.new("RGBA", (self.canvas_size, self.canvas_size), (0, 0, 0, 0))
        head.paste(img.crop((0, 0, self.canvas_size, neck_px + overlap)), (0, 0))
        return body, head

    def _resolve_pose_key(self, emotion: str, gesture: str | None, blinking: bool) -> str:
        # Check explicit gesture/emotion matches against real PNGs
        for key in (gesture, emotion):
            if key:
                clean = key.replace(f"{self.role}_", "")
                if clean in self.poses:
                    return clean
        if blinking and "blink" in self.poses:
            return "blink"
        return "closed"

    def _get_mouth_overlay(self, mouth_shape: str, emotion: str) -> Image.Image:
        key = (mouth_shape, emotion)
        cached = self._mouth_cache.get(key)
        if cached is None:
            cached = _draw_rhubarb_mouth_overlay(self.canvas_size, self.geo, mouth_shape, emotion)
            self._mouth_cache[key] = cached
        return cached

    def render(
        self,
        t: float,
        is_speaking: bool,
        mouth_shape: str = "closed",
        emotion: str = "neutral",
        gesture: str | None = None,
        seg_index: int = 0,
        rel_t: float = 0.0,
        emphasis_peaks: list[float] | None = None,
    ) -> Image.Image:
        """Render the real-art hybrid cutout character at timestamp t."""
        m = self.motion.update(
            t=t,
            is_speaking=is_speaking,
            seg_index=seg_index,
            rel_t=rel_t,
            emphasis_peaks=emphasis_peaks,
        )

        pose_key = self._resolve_pose_key(emotion, gesture, m["blinking"])
        body_img, head_img = self.poses[pose_key]

        canvas = Image.new("RGBA", (self.canvas_size, self.canvas_size), (0, 0, 0, 0))

        # 1. Grounded Lower Body + Legs (feet stay planted; ultra-subtle organic breathing)
        breath_h = max(1, int(round(self.canvas_size * m["breath_scale_y"])))
        if breath_h != self.canvas_size:
            body_scaled = body_img.resize((self.canvas_size, breath_h), Image.Resampling.BILINEAR)
            y_off = self.canvas_size - breath_h  # anchor bottom (feet) firmly on ground!
            canvas.alpha_composite(body_scaled, dest=(0, y_off))
        else:
            canvas.alpha_composite(body_img)

        # 2. Head Layer with Rhubarb Mouth Overlay (when speaking)
        if is_speaking and mouth_shape != "closed":
            head_work = head_img.copy()
            mouth_ov = self._get_mouth_overlay(mouth_shape, emotion)
            head_work.alpha_composite(mouth_ov)
        else:
            head_work = head_img

        # 3. Pivot Head naturally around the neck joint with spring-driven nod, tilt & lean
        neck_x = int(round(self.geo["neck_x"] * self.canvas_size))
        neck_y = int(round(self.geo["neck_y"] * self.canvas_size))

        if abs(m["head_angle"]) > 0.05:
            head_work = head_work.rotate(
                m["head_angle"],
                resample=Image.Resampling.BILINEAR,
                center=(neck_x, neck_y),
            )

        dx = int(round(m["lean_x"]))
        dy = int(round(m["head_nod_y"]))
        canvas.alpha_composite(head_work, dest=(dx, dy))

        return canvas
