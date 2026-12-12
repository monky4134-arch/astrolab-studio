"""Generate high-resolution AstroLab Studio icon (web_ui/favicon.png + assets/astrolab_icon.ico)."""
from pathlib import Path
import tempfile
from PIL import Image
from playwright.sync_api import sync_playwright

SVG_HTML = """<!DOCTYPE html>
<html>
<body style="margin:0;background:transparent;width:512px;height:512px;overflow:hidden;">
<svg viewBox="0 0 512 512" width="512" height="512" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B1224"/>
      <stop offset="55%" stop-color="#111C38"/>
      <stop offset="100%" stop-color="#070B14"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="48%" r="46%">
      <stop offset="0%" stop-color="#3B82F6" stop-opacity="0.55"/>
      <stop offset="65%" stop-color="#6366F1" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#070B14" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="planet" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#60A5FA"/>
      <stop offset="52%" stop-color="#2563EB"/>
      <stop offset="100%" stop-color="#1E1B4B"/>
    </linearGradient>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#FBBF24"/>
      <stop offset="100%" stop-color="#F59E0B"/>
    </linearGradient>
  </defs>
  <rect x="18" y="18" width="476" height="476" rx="108" fill="url(#bg)" stroke="#38BDF8" stroke-opacity="0.42" stroke-width="6"/>
  <rect x="18" y="18" width="476" height="476" rx="108" fill="url(#glow)"/>
  <circle cx="112" cy="118" r="5" fill="#E2E8F0" opacity="0.9"/>
  <circle cx="398" cy="108" r="4" fill="#93C5FD" opacity="0.85"/>
  <circle cx="404" cy="386" r="5.5" fill="#FDE68A" opacity="0.9"/>
  <circle cx="116" cy="392" r="3.5" fill="#BAE6FD" opacity="0.8"/>
  <circle cx="178" cy="88" r="2.8" fill="#FFFFFF" opacity="0.65"/>
  <circle cx="342" cy="422" r="3" fill="#FFFFFF" opacity="0.6"/>
  <g transform="rotate(-24 256 256)">
    <path d="M 74 256 A 182 54 0 0 1 438 256" fill="none" stroke="url(#ring)" stroke-width="16" stroke-linecap="round" opacity="0.55"/>
  </g>
  <circle cx="256" cy="256" r="114" fill="url(#planet)"/>
  <path d="M 176 206 A 104 104 0 0 1 304 156 A 92 92 0 0 0 176 206 Z" fill="#BAE6FD" opacity="0.42"/>
  <path d="M 256 186 L 298 294 L 274 294 L 265 268 L 247 268 L 238 294 L 214 294 Z M 256 222 L 248 250 L 264 250 Z" fill="#FFFFFF" opacity="0.95"/>
  <g transform="rotate(-24 256 256)">
    <path d="M 438 256 A 182 54 0 0 1 74 256" fill="none" stroke="url(#ring)" stroke-width="20" stroke-linecap="round"/>
    <circle cx="422" cy="234" r="13" fill="#FEF08A"/>
  </g>
</svg>
</body>
</html>
"""


def main() -> None:
    base = Path(__file__).resolve().parent.parent
    png_out = base / "web_ui" / "favicon.png"
    ico_out = base / "assets" / "astrolab_icon.ico"
    png_out.parent.mkdir(parents=True, exist_ok=True)
    ico_out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(SVG_HTML)
        hp = Path(tf.name)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 512, "height": 512})
            page.goto(hp.resolve().as_uri())
            page.screenshot(path=str(png_out), type="png", omit_background=True)
            browser.close()
        im = Image.open(png_out).convert("RGBA")
        im.save(ico_out, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        print(f"ICON_OK: {png_out.name} ({png_out.stat().st_size}B) | {ico_out.name} ({ico_out.stat().st_size}B)")
    finally:
        hp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
