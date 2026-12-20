"""Unified continuous README page builder.

Generates ONE unbroken master frosted-glass shadow field across the entire vertical
page (W=1200, TOTAL_H=4700) and slices it pixel-for-pixel across:
  - assets/page-top-{dark,light}.svg      (1200 x 2140): Hero + leaf + Bio + Stack + selected work head
  - assets/proj-{1..4}-{dark,light}.svg   ( 600 x  520): 2x2 clickable surreal objects (shared shadow!)
  - assets/page-bottom-{dark,light}.svg   (1200 x 1520): live Orbit Activity + misty mountains finale
  - assets/link-{1..4}-{dark,light}.svg   ( 300 x   84): borderless 4-across clickable contact strip

Zero empty gaps or restarted mist clouds between sections.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import activity as act_mod
import bio as bio_mod
import hero as hero_mod
import projects as proj_mod
import stack as stack_mod
from engrave import fmt, gauss_2d, smoothstep, text_path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "assets"

STAR_IMG = SCRIPTS / "star_base.png"
MOUNTAINS_IMG = SCRIPTS / "mountains_base.png"

W = 1200
TOP_H = 2140
PROJ_ROW_H = 520
PROJ_H = PROJ_ROW_H * 2  # 1040 (y = 2140..3180)
BOT_H = 1520             # (y = 3180..4700)
TOTAL_H = TOP_H + PROJ_H + BOT_H  # 4700

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237), "peak_alpha": 0.21},
    "light": {"ink": "#111111", "rgb": (17, 17, 17), "peak_alpha": 0.44},
}

LINKS = [
    (1, "01", "PORTFOLIO", "https://adarzh.tech"),
    (2, "02", "LINKEDIN",  "https://www.linkedin.com/in/adarzhpathade/"),
    (3, "03", "EMAIL",     "mailto:adarzhpathade@gmail.com"),
    (4, "04", "GITHUB",    "https://github.com/adarzhpathade?tab=repositories"),
]


# ---------------------------------------------- continuous master shadow field
def build_master_shadow(theme: str, work_w: int = 340) -> tuple[np.ndarray, float]:
    """Generate ONE unbroken frosted-glass shadow RGBA array covering W x TOTAL_H."""
    work_h = int(round(work_w * TOTAL_H / W))
    yy, xx = np.mgrid[0:work_h, 0:work_w]
    x = xx / max(work_w - 1, 1)
    y = yy / max(work_h - 1, 1)

    # Continuous chain of overlapping sinuous Gaussian lobes from Hero to Mountains
    # (weight, cx, cy_frac_of_4700, sx, sy, rot_deg)
    lobes = [
        # Hero eye halo & gentle downward trail (y = 0..840 -> 0.00..0.18)
        (0.66, 0.50, 0.098, 0.28, 0.052, -4),
        (0.46, 0.44, 0.148, 0.20, 0.044, -14),

        # Bio diagonal flow straight through the crows (y = 840..1240 -> 0.18..0.264)
        (0.68, 0.46, 0.195, 0.18, 0.048, -18),
        (0.76, 0.52, 0.236, 0.19, 0.052, -16),
        (0.68, 0.42, 0.272, 0.16, 0.044, -14),

        # Tech Stack sinuous S-curve crest (y = 1260..1950 -> 0.268..0.415)
        (0.95, 0.38, 0.300, 0.072, 0.036, -18),
        (1.05, 0.43, 0.332, 0.078, 0.036, -24),
        (1.32, 0.54, 0.362, 0.092, 0.042, -14),
        (0.72, 0.44, 0.344, 0.155, 0.005, 2),     # delicate horizontal wisp (ref 4)
        (1.02, 0.50, 0.394, 0.088, 0.038, 12),
        (0.84, 0.46, 0.426, 0.100, 0.040, -10),
        (0.32, 0.52, 0.360, 0.24,  0.075, -6),

        # Continuous flanks sweeping gently through 2x2 projects (center trough prevents x=600 seam!)
        (0.68, 0.48, 0.452, 0.19, 0.042, -10),
        (0.56, 0.26, 0.518, 0.20, 0.062, -10),
        (0.52, 0.74, 0.526, 0.20, 0.062, 12),
        (0.54, 0.28, 0.616, 0.21, 0.064, 10),
        (0.50, 0.72, 0.624, 0.21, 0.064, -10),

        # Soft atmospheric pool cradling the 12-month Activity orbit (y = 3180..3900 -> 0.676..0.830)
        (0.68, 0.50, 0.720, 0.28, 0.066, -4),
        (0.64, 0.36, 0.768, 0.22, 0.060, 10),
        (0.52, 0.64, 0.782, 0.20, 0.056, -8),
        (0.54, 0.50, 0.822, 0.26, 0.052, -2),

        # Mist tail dissolving naturally into the mountains finale (y = 3900..4700 -> 0.83..1.00)
        (0.58, 0.48, 0.878, 0.30, 0.058, -4),
        (0.42, 0.34, 0.922, 0.24, 0.050, 8),
        (0.44, 0.66, 0.926, 0.24, 0.050, -6),
        (0.32, 0.50, 0.958, 0.34, 0.042, 0),
    ]

    raw = np.zeros((work_h, work_w), dtype=np.float64)
    for w_lobe, cx, cy, sx, sy, rot_deg in lobes:
        raw += w_lobe * gauss_2d(x, y, cx, cy, sx, sy, rot_deg)
    raw_u8 = np.clip(raw / 1.48 * 255.0, 0, 255).astype(np.uint8)

    img = Image.fromarray(raw_u8, mode="L")
    b1 = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=9)), dtype=np.float64) / 255.0
    b2 = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=22)), dtype=np.float64) / 255.0
    field = 0.62 * b1 + 0.38 * b2

    # Fade outer page edges + feather cleanly to exact 0 across GitHub's <br> inline-img seams
    edge = (
        smoothstep(0.0, 0.10, x)
        * smoothstep(1.0, 0.90, x)
        * smoothstep(0.0, 0.03, y)
        * smoothstep(1.0, 0.97, y)
    )
    y_cut1 = TOP_H / TOTAL_H
    y_cut2 = (TOP_H + PROJ_ROW_H) / TOTAL_H
    y_cut3 = (TOP_H + PROJ_H) / TOTAL_H
    h_seams = (
        smoothstep(0.003, 0.024, np.abs(y - y_cut1))
        * smoothstep(0.003, 0.024, np.abs(y - y_cut2))
        * smoothstep(0.003, 0.024, np.abs(y - y_cut3))
    )
    band_mask = smoothstep(y_cut1 - 0.015, y_cut1 + 0.008, y) * smoothstep(y_cut3 + 0.015, y_cut3 - 0.008, y)
    center_trough = 1.0 - (1.0 - smoothstep(0.006, 0.068, np.abs(x - 0.50))) * band_mask
    seam_mask = edge * center_trough * h_seams
    field = np.clip(field * seam_mask, 0.0, 1.0) ** 1.15

    rng = np.random.default_rng(31)
    grain = rng.normal(0.0, 0.028, field.shape) * (4.0 * field * (1.0 - field) + 0.04)
    alpha = np.clip((field + grain) * THEMES[theme]["peak_alpha"], 0.0, 1.0) * seam_mask

    r, g, b = THEMES[theme]["rgb"]
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = np.round(alpha * 255.0).astype(np.uint8)
    return rgba, work_w / W


def slice_shadow_b64(master_rgba: np.ndarray, scale: float, x0: float, y0: float, x1: float, y1: float, pad: int = 1) -> str:
    """Slice exact pixel region from master shadow RGBA array with tiny edge overlap to eliminate sub-pixel seams."""
    mh, mw, _ = master_rgba.shape
    px0 = max(0, min(mw - 1, int(round(x0 * scale)) - (pad if x0 > 0 else 0)))
    py0 = max(0, min(mh - 1, int(round(y0 * scale)) - (pad if y0 > 0 else 0)))
    px1 = max(px0 + 1, min(mw, int(round(x1 * scale)) + (pad if x1 < W else 0)))
    py1 = max(py0 + 1, min(mh, int(round(y1 * scale)) + (pad if y1 < TOTAL_H else 0)))
    crop = Image.fromarray(master_rgba[py0:py1, px0:px1], mode="RGBA")
    buf = io.BytesIO()
    crop.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


# ----------------------------------------------------------- star & mountain pngs
def build_star_png_b64(theme: str, work_w: int = 280) -> tuple[str, float]:
    im = Image.open(STAR_IMG).convert("L")
    ow, oh = im.size
    work_h = int(round(work_w * oh / ow))
    im = im.resize((work_w, work_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    p1, p95 = np.percentile(arr, [1, 95])
    lum = np.clip((arr - p1) / max(p95 - p1, 1e-6), 0.0, 1.0)
    base_d = (1.0 - lum) ** 1.08

    # Soft elliptical edge fade so zero border artifact ever appears
    yy, xx = np.mgrid[0:work_h, 0:work_w]
    ex = (xx - work_w / 2.0) / (work_w * 0.49)
    ey = (yy - work_h / 2.0) / (work_h * 0.49)
    edge = smoothstep(1.0, 0.78, np.sqrt(ex * ex + ey * ey))
    alpha = np.clip(base_d * edge, 0.0, 1.0)

    r, g, b = THEMES[theme]["rgb"]
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = np.round(alpha * 255.0).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), work_h / work_w


def build_mountains_png_b64(theme: str, work_w: int = 560) -> tuple[str, float]:
    im = Image.open(MOUNTAINS_IMG).convert("L")
    ow, oh = im.size
    # Keep full dramatic two-peak composition (trim tiny bottom smudge)
    im = im.crop((0, 0, ow, min(oh, 745)))
    ow, oh = im.size
    work_h = int(round(work_w * oh / ow))
    im = im.resize((work_w, work_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    p1, p93 = np.percentile(arr, [1, 93])
    lum = np.clip((arr - p1) / max(p93 - p1, 1e-6), 0.0, 1.0)
    base_d = (1.0 - lum) ** 1.12

    # Smooth horizontal/bottom/top mist dissolve so zero rectangular border shows
    yy, xx = np.mgrid[0:work_h, 0:work_w]
    nx = xx / max(work_w - 1, 1)
    ny = yy / max(work_h - 1, 1)
    edge = (
        smoothstep(0.0, 0.14, nx)
        * smoothstep(1.0, 0.86, nx)
        * smoothstep(0.0, 0.08, ny)
        * smoothstep(1.0, 0.82, ny)
    )
    rng = np.random.default_rng(55)
    grain = rng.normal(0.0, 0.022, base_d.shape) * (4.0 * base_d * (1.0 - base_d))
    alpha = np.clip((base_d + grain) * edge, 0.0, 1.0)

    r, g, b = THEMES[theme]["rgb"]
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = np.round(alpha * 255.0).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), work_h / work_w


# --------------------------------------------------------- Band 1: page-top SVG
def build_page_top(theme: str, master_rgba: np.ndarray, scale: float) -> str:
    ink = THEMES[theme]["ink"]
    sh_b64 = slice_shadow_b64(master_rgba, scale, 0, 0, W, TOP_H)

    # Hero content (y = 0..840)
    name_d, name_w = text_path(hero_mod.NAME, "Geist.ttf", 250, 104, tracking=-0.035)
    name_x, name_y = (W - name_w) / 2.0, 144.0

    tag_size = 21
    tag_tracking = 0.02
    _, tag_w = text_path(hero_mod.TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tracking=tag_tracking)
    tag_x, tag_y = (W - tag_w) / 2.0, 786.0
    sc_defs, sc_css, tag_svg = hero_mod.build_tagline_scramble(
        hero_mod.TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tag_tracking, tag_x, tag_y
    )

    eye_b64, eye_aspect = hero_mod.build_eye_png_b64(theme, work_w=680)
    eye_w = 860.0
    eye_h = eye_w * eye_aspect
    eye_x = 600.0 - eye_w / 2.0
    eye_y = 456.0 - eye_h / 2.0

    # Stippled orbiting star centered inside the open Tech Stack waist
    star_b64, star_aspect = build_star_png_b64(theme, work_w=280)
    st_w = 240.0
    st_h = st_w * star_aspect
    st_cx, st_cy = 576.0, 1595.0
    st_x, st_y = st_cx - st_w / 2.0, st_cy - st_h / 2.0
    star_op = 0.84 if theme == "dark" else 0.78

    # Bio content (shifted by dy = +820)
    bio_back = "\n".join(bio_mod.render_crow(c) for c in bio_mod.BACK_CROWS)
    bio_front = "\n".join(bio_mod.render_crow(c) for c in bio_mod.FRONT_CROWS)
    bio_text = bio_mod.render_text()

    # Stack content (shifted by dy = +1240)
    stack_typo = stack_mod.render_typography()

    # Selected Work header (y = 1980..2140)
    eb_d, eb_w = text_path("01 — 04   BUILT & SHIPPED", "InstrumentSerif-Regular.ttf", None, 14.0, 0.28)
    sw_d, sw_w = text_path("selected work", "InstrumentSerif-Italic.ttf", None, 48.0, 0.0)

    defs = f"<defs>{sc_defs}{_blur_filters()}</defs>"

    style = f"""
    .ink{{fill:{ink}}}
    .eye{{transform-origin:600px 456px;animation:eye-breathe 12s ease-in-out infinite}}
    .star{{transform-origin:{fmt(st_cx)}px {fmt(st_cy)}px;animation:star-drift 16s ease-in-out infinite}}
    .fl0{{transform-box:fill-box;transform-origin:center;animation:glide0 15s ease-in-out infinite}}
    .fl1{{transform-box:fill-box;transform-origin:center;animation:glide1 18s ease-in-out -4.2s infinite}}
    .fl2{{transform-box:fill-box;transform-origin:center;animation:glide2 13s ease-in-out -7.5s infinite}}
    .fl3{{transform-box:fill-box;transform-origin:center;animation:glide3 19s ease-in-out -2.8s infinite}}
    .fl4{{transform-box:fill-box;transform-origin:center;animation:glide4 21s ease-in-out -9.4s infinite}}
    .sc{{opacity:0;animation:sc-flash .065s steps(1,end) 1}}
    .ch{{opacity:0;animation:ch-on .01s linear 1 forwards}}
    {sc_css}
    @keyframes eye-breathe{{0%,100%{{transform:translate(0,0) scale(1)}}50%{{transform:translate(2.5px,-1px) scale(1.008)}}}}
    @keyframes star-drift{{0%,100%{{transform:rotate(-3.5deg) scale(1)}}50%{{transform:rotate(3.5deg) scale(1.03)}}}}
    @keyframes glide0{{0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}50%{{transform:translate(12px,-6px) rotate(-2deg) scaleY(.96)}}}}
    @keyframes glide1{{0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}50%{{transform:translate(-11px,5px) rotate(2.2deg) scaleY(1.04)}}}}
    @keyframes glide2{{0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}50%{{transform:translate(9px,-4px) rotate(-1.6deg) scaleY(.95)}}}}
    @keyframes glide3{{0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}50%{{transform:translate(7px,-3px) rotate(-1.2deg) scaleY(.97)}}}}
    @keyframes glide4{{0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}50%{{transform:translate(-6px,3px) rotate(1.4deg) scaleY(1.03)}}}}
    @keyframes sc-flash{{0%{{opacity:.48}}100%{{opacity:0}}}}
    @keyframes ch-on{{to{{opacity:1}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.ch{{opacity:1!important}}.sc{{opacity:0!important}}}}
    """

    label = "adarsh pathade — diving deep into design &amp; tech. Frontend developer, stack, and selected work."
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {TOP_H}" width="{W}" height="{TOP_H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        defs,
        '<g class="ink">',
        # unbroken master shadow slice (slight bleed prevents sub-pixel SVG seams)
        f'<image x="-1" y="-1" width="{W + 2}" height="{TOP_H + 2}" preserveAspectRatio="none" href="data:image/png;base64,{sh_b64}"/>',
        # Hero (clean, no top leaf)
        f'<path transform="translate({fmt(name_x)} {fmt(name_y)})" d="{name_d}"/>',
        f'<g class="eye"><image x="{fmt(eye_x)}" y="{fmt(eye_y)}" width="{fmt(eye_w)}" height="{fmt(eye_h)}" '
        f'href="data:image/png;base64,{eye_b64}"/></g>',
        tag_svg,
        # Bio (seamless right under Hero)
        f'<g transform="translate(0 820)">{bio_back}{bio_text}{bio_front}</g>',
        # Stippled orbiting star filling the open center of Tech Stack
        f'<g class="star" opacity="{star_op:.2f}">'
        f'<image x="{fmt(st_x)}" y="{fmt(st_y)}" width="{fmt(st_w)}" height="{fmt(st_h)}" '
        f'href="data:image/png;base64,{star_b64}"/></g>',
        # Tech Stack (seamless right under Bio)
        f'<g transform="translate(0 1240)">{stack_typo}</g>',
        # Selected Work heading (seamless handoff into Band 2 2x2 tiles)
        f'<path transform="translate({fmt((W - eb_w) / 2.0)} 2036)" opacity=".60" d="{eb_d}"/>',
        f'<path transform="translate({fmt((W - sw_w) / 2.0)} 2094)" opacity=".92" d="{sw_d}"/>',
        "</g></svg>",
    ])


def _blur_filters() -> str:
    return (
        '<filter id="mb-heavy" x="-60%" y="-60%" width="220%" height="220%">'
        '<feGaussianBlur stdDeviation="5.5 1.3"/></filter>'
        '<filter id="mb-med" x="-55%" y="-55%" width="210%" height="210%">'
        '<feGaussianBlur stdDeviation="3.0 0.8"/></filter>'
        '<filter id="mb-soft" x="-45%" y="-45%" width="190%" height="190%">'
        '<feGaussianBlur stdDeviation="1.3 0.45"/></filter>'
    )


# ------------------------------------------- Band 2: seamless 2x2 project tiles
def build_project_tile(proj: dict, theme: str, master_rgba: np.ndarray, scale: float) -> str:
    w, h = 600, PROJ_ROW_H
    ink = THEMES[theme]["ink"]

    col = (proj["id"] - 1) % 2
    row = (proj["id"] - 1) // 2
    sx0, sy0 = col * 600, TOP_H + row * PROJ_ROW_H
    sh_b64 = slice_shadow_b64(master_rgba, scale, sx0, sy0, sx0 + w, sy0 + h)

    obj_b64, aspect = proj_mod.build_obj_png_b64(proj["img"], theme, proj["seed"], work_w=340)
    ow = proj["obj_w"]
    oh = ow * aspect
    ox = (w - ow) / 2.0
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
        # pixel-exact shared shadow slice (slight bleed eliminates 1px SVG edge seams)
        f'<image x="-1" y="-1" width="{w + 2}" height="{h + 2}" preserveAspectRatio="none" href="data:image/png;base64,{sh_b64}"/>',
        f'<line x1="32" y1="24" x2="568" y2="24" stroke="{ink}" stroke-opacity=".10" stroke-width="1"/>',
        f'<path transform="translate(36 52)" opacity=".50" d="{idx_d}"/>',
        f'<path transform="translate({fmt(tag_x)} 52)" opacity=".50" d="{tag_d}"/>',
        arrow_svg,
        f'<g class="obj"><image x="{fmt(ox)}" y="{fmt(oy)}" width="{fmt(ow)}" height="{fmt(oh)}" '
        f'href="data:image/png;base64,{obj_b64}"/></g>',
        f'<path transform="translate(36 384)" opacity=".94" d="{title_d}"/>',
        f'<path transform="translate(36 420)" opacity=".64" d="{d1_d}"/>',
        f'<path transform="translate(36 446)" opacity=".64" d="{d2_d}"/>',
        f'<path transform="translate(36 488)" opacity=".44" d="{stack_d}"/>',
        "</g></svg>",
    ])


# ------------------------------------ Band 3: page-bottom (Orbit + Mountains)
def build_page_bottom(
    theme: str,
    master_rgba: np.ndarray,
    scale: float,
    months,
    total,
    peak_month,
    peak_count,
    longest_streak,
    sprites,
) -> str:
    ink = THEMES[theme]["ink"]
    sh_b64 = slice_shadow_b64(master_rgba, scale, 0, TOP_H + PROJ_H, W, TOTAL_H)

    # Orbit section (local y = 0..740)
    orbit_layers = act_mod.build_orbit_layers(months, sprites, theme)
    orbit_svgs = "\n".join(
        f'<g class="ring{k}"><image x="0" y="0" width="{W}" height="{act_mod.H}" '
        f'href="data:image/png;base64,{b64}"/></g>'
        for k, b64 in enumerate(orbit_layers)
    )
    orbit_labels = act_mod.render_labels_and_stats(
        months, total, peak_month, peak_count, longest_streak, ink
    )

    # Misty Mountains Finale (local y = 760..1520)
    m_b64, m_aspect = build_mountains_png_b64(theme, work_w=560)
    m_w = 700.0
    m_h = m_w * m_aspect  # ~709px
    m_x = (W - m_w) / 2.0
    m_y = BOT_H - m_h + 68.0  # crisp peak rises below sky text & in front of ADARSH ghost

    # Sky text above mountains
    eb_d, eb_w = text_path("OPEN TO COLLABORATE   ·   INDIA · IST", "InstrumentSerif-Regular.ttf", None, 13.0, 0.28)
    hl_d, hl_w = text_path("let's build something quiet & alive", "InstrumentSerif-Italic.ttf", None, 44.0, 0.0)
    wh_d, wh_w = text_path("adarzh.tech   ·   adarzhpathade@gmail.com", "JetBrainsMono.ttf", 350, 12.0, 0.10)

    # Subtle giant ghost word BEHIND the mountain summit
    gh_d, gh_w = text_path("ADARSH", "Geist.ttf", 200, 168.0, 0.16)
    gh_op = 0.09 if theme == "dark" else 0.08

    style = f"""
    .ink{{fill:{ink}}}
    .ring0{{animation:shimmer0 10.5s ease-in-out infinite}}
    .ring1{{animation:shimmer1 10.5s ease-in-out -3.5s infinite}}
    .ring2{{animation:shimmer2 10.5s ease-in-out -7.0s infinite}}
    .mt{{transform-origin:600px {fmt(BOT_H)}px;animation:mt-breathe 20s ease-in-out infinite}}
    @keyframes shimmer0{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.76;transform:translate(2.5px,-1px)}}}}
    @keyframes shimmer1{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.76;transform:translate(-2px,1.5px)}}}}
    @keyframes shimmer2{{0%,100%{{opacity:1;transform:translate(0,0)}}50%{{opacity:.78;transform:translate(1.5px,2px)}}}}
    @keyframes mt-breathe{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-3px)}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    """

    label = f"A year in orbit ({total:,} contributions) and misty mountains finale — contact Adarsh Pathade"
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {BOT_H}" width="{W}" height="{BOT_H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        '<g class="ink">',
        # unbroken master shadow slice
        f'<image x="-1" y="-1" width="{W + 2}" height="{BOT_H + 2}" preserveAspectRatio="none" href="data:image/png;base64,{sh_b64}"/>',
        # Live Activity Orbit
        orbit_svgs,
        orbit_labels,
        # Giant ghost watermark peeking from BEHIND the mountain peak
        f'<path transform="translate({fmt((W - gh_w) / 2.0)} 1072)" opacity="{gh_op:.2f}" d="{gh_d}"/>',
        # Misty sky contact details ABOVE the mountains (clear sky gap above summit)
        f'<path transform="translate({fmt((W - eb_w) / 2.0)} 766)" opacity=".58" d="{eb_d}"/>',
        f'<path transform="translate({fmt((W - hl_w) / 2.0)} 820)" opacity=".92" d="{hl_d}"/>',
        f'<path transform="translate({fmt((W - wh_w) / 2.0)} 854)" opacity=".52" d="{wh_d}"/>',
        # Foreground misty monochrome mountains overlapping the ghost watermark
        f'<g class="mt"><image x="{fmt(m_x)}" y="{fmt(m_y)}" width="{fmt(m_w)}" height="{fmt(m_h)}" '
        f'href="data:image/png;base64,{m_b64}"/></g>',
        "</g></svg>",
    ])


# ---------------------------------------------- Clickable 4-across contact strip
def build_link_tile(link_id: int, idx: str, name: str, theme: str) -> str:
    w, h = 300, 84
    ink = THEMES[theme]["ink"]
    idx_d, _ = text_path(idx, "JetBrainsMono.ttf", 350, 11.0, 0.08)
    nm_d, _ = text_path(name, "Geist.ttf", 350, 15.0, 0.06)
    ax = 260.0
    arrow = (
        f'<path d="M{fmt(ax)} 46 L{fmt(ax + 7)} 39 M{fmt(ax + 1.5)} 39 '
        f'L{fmt(ax + 7)} 39 L{fmt(ax + 7)} 44.5" '
        f'fill="none" stroke="{ink}" stroke-width="1.2" stroke-linecap="round" '
        f'stroke-linejoin="round" opacity=".52"/>'
    )
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{name}">',
        f"<title>{name}</title>",
        f'<g fill="{ink}">',
        f'<line x1="20" y1="12" x2="280" y2="12" stroke="{ink}" stroke-opacity=".12" stroke-width="1"/>',
        f'<path transform="translate(28 47)" opacity=".46" d="{idx_d}"/>',
        f'<path transform="translate(60 47)" opacity=".88" d="{nm_d}"/>',
        arrow,
        "</g></svg>",
    ])


# --------------------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    months, total, peak_month, peak_count, longest_streak = act_mod.load_activity(act_mod.DATA_PATH)
    side = act_mod.load_walker_sprite(act_mod.WALKER_SIDE)
    turn = act_mod.load_walker_sprite(act_mod.WALKER_TURN)
    sprites = {
        "side": side,
        "side_left": np.fliplr(side),
        "turn": turn,
        "turn_left": np.fliplr(turn),
    }

    for theme in THEMES:
        master_rgba, scale = build_master_shadow(theme, work_w=400)

        top_svg = build_page_top(theme, master_rgba, scale)
        p_top = OUT / f"page-top-{theme}.svg"
        p_top.write_text(top_svg, encoding="utf-8")
        print(f"{p_top.name}: {len(top_svg) / 1024:.0f} KB")

        for proj in proj_mod.PROJECTS:
            p_svg = build_project_tile(proj, theme, master_rgba, scale)
            p = OUT / f"proj-{proj['id']}-{theme}.svg"
            p.write_text(p_svg, encoding="utf-8")
            print(f"  {p.name}: {len(p_svg) / 1024:.0f} KB")

        bot_svg = build_page_bottom(
            theme, master_rgba, scale, months, total, peak_month, peak_count, longest_streak, sprites
        )
        p_bot = OUT / f"page-bottom-{theme}.svg"
        p_bot.write_text(bot_svg, encoding="utf-8")
        print(f"{p_bot.name}: {len(bot_svg) / 1024:.0f} KB")

        for lid, idx, name, _ in LINKS:
            l_svg = build_link_tile(lid, idx, name, theme)
            p = OUT / f"link-{lid}-{theme}.svg"
            p.write_text(l_svg, encoding="utf-8")
        print(f"  link-1..4-{theme}.svg written")


if __name__ == "__main__":
    main()
