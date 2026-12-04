"""Generates the original TubePilot AI brand logo package (10 variants: SVG, PNG, ICO, light/dark/horizontal/social)."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
BRAND_DIR = ROOT / "brand-kit"
FRONTEND_BRAND_DIR = ROOT / "frontend" / "public" / "brand"
DESKTOP_BUILD_DIR = ROOT / "desktop" / "build"

NAVY = (5, 8, 22, 255)
SLATE_DARK = (15, 23, 42, 255)
CYAN = (34, 211, 238, 255)
PURPLE = (139, 92, 246, 255)
WHITE = (248, 250, 252, 255)
INK_DARK = (11, 17, 36, 255)
TRANSPARENT = (0, 0, 0, 0)


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for p in (
        "C:/Windows/Fonts/NirmalaB.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(p, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _draw_emblem(canvas: Image.Image, box: tuple[int, int, int, int], mode: str = "color", bg_tile: bool = True) -> None:
    """Draws the original TubePilot AI Play-Prism + AI Pilot Spark emblem."""
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    draw = ImageDraw.Draw(canvas)

    if mode == "white":
        tile_fill = TRANSPARENT
        tile_outline = WHITE
        prism_fill = WHITE
        wing_fill = (226, 232, 240, 235)
        spark_fill = WHITE
    elif mode == "dark":
        tile_fill = TRANSPARENT
        tile_outline = INK_DARK
        prism_fill = INK_DARK
        wing_fill = (51, 65, 85, 240)
        spark_fill = INK_DARK
    else:
        tile_fill = SLATE_DARK
        tile_outline = CYAN
        prism_fill = CYAN
        wing_fill = PURPLE
        spark_fill = WHITE

    if bg_tile:
        r = int(w * 0.24)
        draw.rounded_rectangle([(x0, y0), (x1, y1)], radius=r, fill=tile_fill, outline=tile_outline, width=max(2, int(w * 0.032)))

    # Abstract Play-Pilot Chevron (left-to-right forward trajectory)
    p1 = (x0 + int(w * 0.27), y0 + int(h * 0.22))
    p2 = (x0 + int(w * 0.78), y0 + int(h * 0.50))
    p3 = (x0 + int(w * 0.27), y0 + int(h * 0.78))
    p_notch = (x0 + int(w * 0.42), y0 + int(h * 0.50))
    draw.polygon([p1, p2, p_notch], fill=prism_fill)
    draw.polygon([p_notch, p2, p3], fill=wing_fill)

    # AI Neural Orbit Node + Trajectory Beam
    node_r = max(3, int(w * 0.068))
    nx, ny = x0 + int(w * 0.69), y0 + int(h * 0.27)
    draw.ellipse([(nx - node_r, ny - node_r), (nx + node_r, ny + node_r)], fill=spark_fill, outline=prism_fill, width=max(1, int(w * 0.015)))

    # Small inner pilot core dot
    cr = max(2, int(w * 0.035))
    cx, cy = x0 + int(w * 0.34), y0 + int(h * 0.50)
    draw.ellipse([(cx - cr, cy - cr), (cx + cr, cy + cr)], fill=spark_fill)


def _svg_markup(variant: str = "color") -> str:
    if variant == "white":
        bg = "none"
        stroke = "#F8FAFC"
        c1, c2, core = "#F8FAFC", "#CBD5E1", "#F8FAFC"
        txt = "#F8FAFC"
    elif variant == "dark":
        bg = "none"
        stroke = "#0B1124"
        c1, c2, core = "#0B1124", "#334155", "#0B1124"
        txt = "#0B1124"
    else:
        bg = "#0F172A"
        stroke = "url(#tpGrad)"
        c1, c2, core = "url(#tpCyan)", "url(#tpPurple)", "#F8FAFC"
        txt = "#F8FAFC"

    defs = """  <defs>
    <linearGradient id="tpGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
    <linearGradient id="tpCyan" x1="0%" y1="0%" x2="100%" y2="50%">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="tpPurple" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8B5CF6"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
  </defs>"""

    if variant == "horizontal":
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 160" fill="none">
{defs}
  <rect x="12" y="12" width="136" height="136" rx="34" fill="#0F172A" stroke="url(#tpGrad)" stroke-width="5"/>
  <polygon points="48,40 120,80 68,80" fill="url(#tpCyan)"/>
  <polygon points="68,80 120,80 48,120" fill="url(#tpPurple)"/>
  <circle cx="106" cy="46" r="9" fill="#F8FAFC" stroke="#22D3EE" stroke-width="2.5"/>
  <circle cx="56" cy="80" r="5" fill="#F8FAFC"/>
  <text x="172" y="88" font-family="Inter, Segoe UI, sans-serif" font-size="50" font-weight="800" fill="#F8FAFC">TubePilot <tspan fill="#22D3EE">AI</tspan></text>
  <text x="174" y="122" font-family="Inter, Segoe UI, sans-serif" font-size="18" font-weight="600" fill="#94A3B8">Your Channel. Your AI. Your Growth.</text>
</svg>
"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none">
{defs}
  <rect x="16" y="16" width="224" height="224" rx="56" fill="{bg}" stroke="{stroke}" stroke-width="8"/>
  <polygon points="74,60 198,128 110,128" fill="{c1}"/>
  <polygon points="110,128 198,128 74,196" fill="{c2}"/>
  <circle cx="174" cy="72" r="14" fill="{core}" stroke="{c1}" stroke-width="4"/>
  <circle cx="90" cy="128" r="8" fill="{core}"/>
</svg>
"""


def main() -> None:
    for d in (BRAND_DIR, FRONTEND_BRAND_DIR, DESKTOP_BUILD_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Icon-only & Transparent PNG (512x512)
    icon_rgba = Image.new("RGBA", (512, 512), TRANSPARENT)
    _draw_emblem(icon_rgba, (32, 32, 480, 480), mode="color", bg_tile=True)
    icon_rgba.save(BRAND_DIR / "tubepilot-icon.png")
    icon_rgba.save(BRAND_DIR / "tubepilot-transparent.png")
    icon_rgba.save(FRONTEND_BRAND_DIR / "tubepilot-icon.png")

    # 2. Main brand logo (1024x1024 dark navy backdrop)
    main_logo = Image.new("RGBA", (1024, 1024), NAVY)
    _draw_emblem(main_logo, (256, 140, 768, 652), mode="color", bg_tile=True)
    dm = ImageDraw.Draw(main_logo)
    dm.text((228, 705), "TubePilot AI", fill=WHITE, font=_load_font(94))
    dm.text((246, 825), "Your Channel. Your AI. Your Growth.", fill=CYAN, font=_load_font(32))
    main_logo.save(BRAND_DIR / "tubepilot-main-logo.png")
    main_logo.save(FRONTEND_BRAND_DIR / "tubepilot-main-logo.png")

    # 3. Horizontal logo (1200x320 transparent)
    horiz = Image.new("RGBA", (1200, 320), TRANSPARENT)
    _draw_emblem(horiz, (28, 28, 292, 292), mode="color", bg_tile=True)
    dh = ImageDraw.Draw(horiz)
    dh.text((336, 76), "TubePilot AI", fill=WHITE, font=_load_font(98))
    dh.text((340, 198), "Your Channel. Your AI. Your Growth.", fill=CYAN, font=_load_font(34))
    horiz.save(BRAND_DIR / "tubepilot-horizontal.png")
    horiz.save(FRONTEND_BRAND_DIR / "tubepilot-horizontal.png")

    # 4. White logo (512x512 transparent)
    white_logo = Image.new("RGBA", (512, 512), TRANSPARENT)
    _draw_emblem(white_logo, (36, 36, 476, 476), mode="white", bg_tile=True)
    white_logo.save(BRAND_DIR / "tubepilot-white.png")

    # 5. Dark logo (512x512 transparent)
    dark_logo = Image.new("RGBA", (512, 512), TRANSPARENT)
    _draw_emblem(dark_logo, (36, 36, 476, 476), mode="dark", bg_tile=True)
    dark_logo.save(BRAND_DIR / "tubepilot-dark.png")

    # 6. Social media profile icon (1024x1024)
    social = Image.new("RGBA", (1024, 1024), NAVY)
    _draw_emblem(social, (160, 160, 864, 864), mode="color", bg_tile=True)
    social.save(BRAND_DIR / "tubepilot-social-1024.png")

    # 7. SVG versions
    (BRAND_DIR / "tubepilot-logo.svg").write_text(_svg_markup("color"), encoding="utf-8")
    (BRAND_DIR / "tubepilot-white.svg").write_text(_svg_markup("white"), encoding="utf-8")
    (BRAND_DIR / "tubepilot-dark.svg").write_text(_svg_markup("dark"), encoding="utf-8")
    (BRAND_DIR / "tubepilot-horizontal.svg").write_text(_svg_markup("horizontal"), encoding="utf-8")
    (FRONTEND_BRAND_DIR / "tubepilot-logo.svg").write_text(_svg_markup("color"), encoding="utf-8")
    (FRONTEND_BRAND_DIR / "tubepilot-horizontal.svg").write_text(_svg_markup("horizontal"), encoding="utf-8")

    # 8. Favicon & Windows Application Icon (.ico multi-resolution)
    icon_rgba.resize((32, 32), Image.Resampling.LANCZOS).save(BRAND_DIR / "favicon-32x32.png")
    ico_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    icon_rgba.save(BRAND_DIR / "favicon.ico", format="ICO", sizes=[(48, 48), (32, 32), (16, 16)])
    icon_rgba.save(ROOT / "frontend" / "src" / "app" / "favicon.ico", format="ICO", sizes=[(48, 48), (32, 32), (16, 16)])
    icon_rgba.save(BRAND_DIR / "tubepilot-windows.ico", format="ICO", sizes=ico_sizes)
    icon_rgba.save(DESKTOP_BUILD_DIR / "icon.ico", format="ICO", sizes=ico_sizes)
    icon_rgba.save(DESKTOP_BUILD_DIR / "icon.png")

    print("Generated all TubePilot AI brand assets in:", BRAND_DIR)


if __name__ == "__main__":
    main()
