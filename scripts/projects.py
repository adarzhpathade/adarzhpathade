"""Projects ('selected work') section: borderless 2x2 surreal objects gallery.

Writes:
  assets/projects-head-dark.svg, assets/projects-head-light.svg
  assets/proj-1-dark.svg .. assets/proj-4-light.svg

Transparent backgrounds, text converted to outlines for consistent rendering.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image

from engrave import build_veil_png_b64, fmt, smoothstep, text_path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "assets"

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237), "head_veil": 0.12, "card_veil": 0.15},
    "light": {"ink": "#111111", "rgb": (17, 17, 17), "head_veil": 0.20, "card_veil": 0.26},
}

PROJECTS = [
    {
        "id": 1,
        "idx": "01",
        "title": "tween",
        "desc": ("GPU video frame-rate upscaling", "powered by RIFE & FFmpeg."),
        "tag": "C++",
        "stack": "C++ · RIFE · FFMPEG",
        "url": "https://github.com/adarzhpathade/tween",
        "img": SCRIPTS / "obj_tween.png",
        "obj_w": 360.0,
        "anim": (
            "12s ease-in-out infinite",
            "0%,100%{transform:rotate(-1.2deg) scale(1)}50%{transform:rotate(1.2deg) scale(1.016)}",
        ),
        "seed": 11,
    },
    {
        "id": 2,
        "idx": "02",
        "title": "nook-releases",
        "desc": ("An animated dynamic island", "crafted for Windows 11."),
        "tag": "WIN 11",
        "stack": "WINDOWS 11 · ANIMATED ISLAND",
        "url": "https://github.com/adarzhpathade/nook-releases",
        "img": SCRIPTS / "obj_nook.png",
        "obj_w": 420.0,
        "anim": (
            "11s ease-in-out -2.4s infinite",
            "0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}",
        ),
        "seed": 13,
    },
    {
        "id": 3,
        "idx": "03",
        "title": "LazyLayout",
        "desc": ("Rapid, modular layout & template", "generation for the web."),
        "tag": "TS",
        "stack": "TYPESCRIPT · TEMPLATES",
        "url": "https://github.com/NetPranav/LazyLayout",
        "img": SCRIPTS / "obj_layout.png",
        "obj_w": 310.0,
        "anim": (
            "13.5s ease-in-out -4.8s infinite",
            "0%,100%{transform:translate(0,0) rotate(0deg)}50%{transform:translate(3px,-3px) rotate(.8deg)}",
        ),
        "seed": 17,
    },
    {
        "id": 4,
        "idx": "04",
        "title": "adrz-portfolio",
        "desc": ("Scroll-driven portfolio blending", "code, motion, and visual craft."),
        "tag": "WEB",
        "stack": "TYPESCRIPT · MOTION · AI",
        "url": "https://github.com/adarzhpathade/adrz-portfolio",
        "img": SCRIPTS / "obj_portfolio.png",
        "obj_w": 420.0,
        "anim": (
            "15s ease-in-out -7.1s infinite",
            "0%,100%{transform:scale(1)}50%{transform:scale(1.018)}",
        ),
        "seed": 23,
    },
]


# ------------------------------------------------------------ transparent 35mm png
def build_obj_png_b64(img_path: Path, theme: str, seed: int, work_w: int = 340) -> tuple[str, float]:
    """Convert pure-white-background monochrome illustration to transparent RGBA PNG."""
    im = Image.open(img_path).convert("L")
    ow, oh = im.size
    work_h = int(round(work_w * oh / ow))
    im = im.resize((work_w, work_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    # Percentile stretch so the #ffffff backdrop cleanly becomes 1.0 -> alpha 0
    p1, p94 = np.percentile(arr, [1, 94])
    lum = np.clip((arr - p1) / max(p94 - p1, 1e-6), 0.0, 1.0)
    base_d = (1.0 - lum) ** 1.12

    # Soft elliptical edge fade so there is zero rectangular seam
    yy, xx = np.mgrid[0:work_h, 0:work_w]
    ex = (xx - work_w / 2.0) / (work_w * 0.49)
    ey = (yy - work_h / 2.0) / (work_h * 0.49)
    ed = np.sqrt(ex * ex + ey * ey)
    edge_mask = smoothstep(1.0, 0.78, ed)

    # Light 35mm film grain weighted to midtones
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 0.028, lum.shape) * (4.0 * base_d * (1.0 - base_d))
    alpha = np.clip((base_d + grain) * edge_mask, 0.0, 1.0)
    alpha_u8 = np.round(alpha * 255.0).astype(np.uint8)

    r, g, b = THEMES[theme]["rgb"]
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = alpha_u8

    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), work_h / work_w


# ------------------------------------------------------------------ section head
def build_head(theme: str) -> str:
    w, h = 1200, 140
    ink = THEMES[theme]["ink"]

    veil_b64 = build_veil_png_b64(
        w, h, THEMES[theme]["rgb"],
        [(0.95, 0.50, 0.56, 0.22, 0.34, -4), (0.45, 0.44, 0.46, 0.14, 0.26, 8)],
        peak_alpha=THEMES[theme]["head_veil"], seed=201, work_w=260,
        blur1=8, blur2=18, edge_pad=(0.14, 0.18), grain_std=0.026,
    )

    eyebrow_d, eyebrow_w = text_path(
        "01 — 04   BUILT & SHIPPED", "InstrumentSerif-Regular.ttf", None, 14.0, tracking=0.28
    )
    title_d, title_w = text_path("selected work", "InstrumentSerif-Italic.ttf", None, 48.0, tracking=0.0)

    ex, ey = (w - eyebrow_w) / 2.0, 52.0
    tx, ty = (w - title_w) / 2.0, 108.0

    label = "Selected Work — 01 to 04"
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f'<g fill="{ink}">',
        f'<image x="0" y="0" width="{w}" height="{h}" href="data:image/png;base64,{veil_b64}"/>',
        f'<path transform="translate({fmt(ex)} {fmt(ey)})" opacity=".60" d="{eyebrow_d}"/>',
        f'<path transform="translate({fmt(tx)} {fmt(ty)})" opacity=".92" d="{title_d}"/>',
        "</g></svg>",
    ])


# ------------------------------------------------------------------ project card
def build_project(proj: dict, theme: str) -> str:
    w, h = 600, 520
    ink = THEMES[theme]["ink"]

    obj_b64, aspect = build_obj_png_b64(proj["img"], theme, proj["seed"], work_w=340)
    tilt = (-14, 12, -8, 16)[proj["id"] - 1]
    off_x = (-0.03, 0.04, -0.02, 0.03)[proj["id"] - 1]
    veil_b64 = build_veil_png_b64(
        w, h, THEMES[theme]["rgb"],
        [
            (1.05, 0.50 + off_x, 0.39, 0.25, 0.21, tilt),
            (0.42, 0.48 - off_x, 0.44, 0.19, 0.15, -tilt * 0.6),
        ],
        peak_alpha=THEMES[theme]["card_veil"], seed=210 + proj["id"], work_w=220,
        blur1=8, blur2=19, edge_pad=(0.15, 0.14), grain_std=0.028,
    )
    ow = proj["obj_w"]
    oh = ow * aspect
    ox = (w - ow) / 2.0
    # Center vertically inside the visual band (y=68..342 -> center=205)
    oy = 205.0 - oh / 2.0
    ocx, ocy = w / 2.0, 205.0

    idx_d, _ = text_path(proj["idx"], "JetBrainsMono.ttf", 350, 13.0, tracking=0.06)
    tag_d, tag_w = text_path(proj["tag"], "JetBrainsMono.ttf", 350, 12.0, tracking=0.10)
    arrow_x = 564.0 - 8.0
    tag_x = arrow_x - 10.0 - tag_w

    title_d, _ = text_path(proj["title"], "Geist.ttf", 300, 34.0, tracking=-0.025)
    d1_d, _ = text_path(proj["desc"][0], "Geist.ttf", 300, 19.0, tracking=-0.01)
    d2_d, _ = text_path(proj["desc"][1], "Geist.ttf", 300, 19.0, tracking=-0.01)
    stack_d, _ = text_path(proj["stack"], "JetBrainsMono.ttf", 350, 12.0, tracking=0.08)

    anim_spec, anim_kf = proj["anim"]
    style = f"""
    .ink{{fill:{ink}}}
    .obj{{transform-origin:{fmt(ocx)}px {fmt(ocy)}px;animation:obj-m {anim_spec}}}
    @keyframes obj-m{{{anim_kf}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    """

    # crisp vector ↗ arrow aligned with the tag baseline
    arrow_svg = (
        f'<path d="M{fmt(arrow_x)} 51 L{fmt(arrow_x + 7)} 44 M{fmt(arrow_x + 1.5)} 44 '
        f'L{fmt(arrow_x + 7)} 44 L{fmt(arrow_x + 7)} 49.5" '
        f'fill="none" stroke="{ink}" stroke-width="1.2" stroke-linecap="round" '
        f'stroke-linejoin="round" opacity=".50"/>'
    )

    label = f'{proj["idx"]} {proj["title"]} - {proj["desc"][0]} {proj["desc"][1]}'.replace("&", "&amp;")
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        '<g class="ink">',
        f'<line x1="32" y1="24" x2="568" y2="24" stroke="{ink}" stroke-opacity=".14" stroke-width="1"/>',
        f'<path transform="translate(36 52)" opacity=".50" d="{idx_d}"/>',
        f'<path transform="translate({fmt(tag_x)} 52)" opacity=".50" d="{tag_d}"/>',
        arrow_svg,
        f'<image x="0" y="0" width="{w}" height="{h}" href="data:image/png;base64,{veil_b64}"/>',
        f'<g class="obj"><image x="{fmt(ox)}" y="{fmt(oy)}" width="{fmt(ow)}" height="{fmt(oh)}" '
        f'href="data:image/png;base64,{obj_b64}"/></g>',
        f'<path transform="translate(36 384)" opacity=".94" d="{title_d}"/>',
        f'<path transform="translate(36 420)" opacity=".64" d="{d1_d}"/>',
        f'<path transform="translate(36 446)" opacity=".64" d="{d2_d}"/>',
        f'<path transform="translate(36 488)" opacity=".44" d="{stack_d}"/>',
        "</g></svg>",
    ])


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        svg = build_head(theme)
        p = OUT / f"projects-head-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")

        for proj in PROJECTS:
            svg = build_project(proj, theme)
            p = OUT / f"proj-{proj['id']}-{theme}.svg"
            p.write_text(svg, encoding="utf-8")
            print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
