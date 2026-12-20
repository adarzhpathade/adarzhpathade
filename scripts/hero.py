"""Hero header: name, 35mm grainy monochrome eye, shutter-drag corner crows, tagline.

Writes assets/hero-dark.svg and assets/hero-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from engrave import CROWS, fmt, glyph_path, smoothstep, text_path

ROOT = Path(__file__).resolve().parent.parent
EYE_IMG = ROOT / "scripts" / "eye_base.png"
OUT = ROOT / "assets"

NAME = "adarsh pathade"
TAGLINE = "diving deep into design & tech"

W, H = 1200, 860
EYE_CX, EYE_CY = 600.0, 466.0
EYE_TARGET_W = 860.0

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237)},   # GitHub dark mode
    "light": {"ink": "#111111", "rgb": (17, 17, 17)},     # GitHub light mode
}

# Corner flanking crows using shutter-drag motion blur
# (pose, x, y, scale, rot_deg, opacity, filter_id, anim_cls)
HERO_CROWS = [
    ("bank",  135, 264, 0.88, -18, 0.86, "mb-med", "hc0"),
    ("far",   232, 214, 0.56, -10, 0.68, "mb-soft", "hc0"),
    ("down", 1068, 616, 0.90, -14, 0.86, "mb-med", "hc1"),
    ("far",   962, 686, 0.56,  -8, 0.68, "mb-soft", "hc1"),
]


# ------------------------------------------------------------ tagline scramble
def build_tagline_scramble(text: str, file: str, wght: int, size: float, tracking: float, tag_x: float, tag_y: float):
    """Build pure-CSS left-to-right text scramble reveal (defs, css, svg group)."""
    scramble_chars = "x/+:_~#01vz-"
    sc_defs = []
    for idx, ch in enumerate(scramble_chars):
        d, _ = glyph_path(ch, file, wght, size)
        sc_defs.append(f'<path id="sc{idx}" d="{d}"/>')

    rng = np.random.default_rng(42)
    step_k = 4
    sc_dur = 0.065
    css_lines: list[str] = []
    elements: list[str] = []

    x = tag_x
    sc_counter = 0
    for i, ch in enumerate(text):
        ch_d, adv = glyph_path(ch, file, wght, size)
        if ch != " " and ch_d:
            t_settle = 0.28 + i * 0.042
            for k in range(step_k):
                delay = max(0.0, t_settle - (step_k - k) * sc_dur)
                r = int(rng.integers(0, len(scramble_chars)))
                cls = f"sd{sc_counter}"
                sc_counter += 1
                css_lines.append(f".{cls}{{animation-delay:{delay:.3f}s}}")
                elements.append(f'<use href="#sc{r}" x="{fmt(x)}" y="{fmt(tag_y)}" class="sc {cls}"/>')
            css_lines.append(f".cd{i}{{animation-delay:{t_settle:.3f}s}}")
            elements.append(f'<path transform="translate({fmt(x)} {fmt(tag_y)})" d="{ch_d}" class="ch cd{i}"/>')
        x += adv + tracking * size

    group = f'<g opacity=".72">{"".join(elements)}</g>'
    return "".join(sc_defs), "".join(css_lines), group


# --------------------------------------------------------------- 35mm film eye
def build_eye_png_b64(theme: str, work_w: int = 680) -> tuple[str, float]:
    """Build transparent-alpha 35mm grainy monochrome eye PNG as base64."""
    im = Image.open(EYE_IMG).convert("L")
    ow, oh = im.size
    work_h = int(round(work_w * oh / ow))
    im = im.resize((work_w, work_h), Image.Resampling.LANCZOS)

    # Soft directional horizontal blur blend to match the shutter-drag crows
    soft = im.filter(ImageFilter.BoxBlur((2, 0)))
    arr_sharp = np.asarray(im, dtype=np.float64) / 255.0
    arr_soft = np.asarray(soft, dtype=np.float64) / 255.0
    arr = 0.65 * arr_sharp + 0.35 * arr_soft

    # Percentile stretch
    p2, p98 = np.percentile(arr, [2, 98])
    lum = np.clip((arr - p2) / max(p98 - p2, 1e-6), 0.0, 1.0)

    # Locate pupil center for symmetric elliptical vignette
    x0, x1 = int(work_w * 0.35), int(work_w * 0.65)
    y0, y1 = int(work_h * 0.35), int(work_h * 0.65)
    sub = lum[y0:y1, x0:x1]
    dark = sub < 0.08
    if dark.any():
        ys, xs = np.nonzero(dark)
        cy_px = y0 + float(ys.mean())
        cx_px = x0 + float(xs.mean())
    else:
        cx_px, cy_px = work_w / 2.0, work_h / 2.0

    yy, xx = np.mgrid[0:work_h, 0:work_w]
    ex = (xx - cx_px) / (work_w * 0.49)
    ey = (yy - cy_px) / (work_h * 0.47)
    ed = np.sqrt(ex * ex + ey * ey)
    edge_mask = smoothstep(1.0, 0.44, ed)

    # Tone map per theme (pupil stays clean — no person overlay)
    if theme == "light":
        base_d = (1.0 - lum) ** 1.18
    else:
        base_d = lum ** 1.12

    # Subtle analog 35mm film grain concentrated in midtones + soft edge
    rng = np.random.default_rng(7)
    raw_grain = rng.normal(0.0, 0.045, lum.shape)
    weight = 4.0 * base_d * (1.0 - base_d) + 0.15 * (1.0 - edge_mask)
    alpha = np.clip((base_d + raw_grain * weight) * edge_mask, 0.0, 1.0)
    alpha_u8 = np.round(alpha * 255.0).astype(np.uint8)

    r, g, b = THEMES[theme]["rgb"]
    rgba = np.empty((work_h, work_w, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = alpha_u8

    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return b64, work_h / work_w


# ----------------------------------------------------------- shutter-drag crows
def render_crow(spec: tuple) -> str:
    pose, x, y, sc, rot, op, flt, cls = spec
    d = CROWS[pose]
    if flt == "mb-med":
        body = (
            f'<path transform="translate(-3 1)" opacity="{op * 0.55:.2f}" filter="url(#mb-med)" d="{d}"/>'
            f'<path opacity="{op * 0.90:.2f}" filter="url(#mb-soft)" d="{d}"/>'
        )
    else:
        body = f'<path opacity="{op:.2f}" filter="url(#{flt})" d="{d}"/>'
    return (
        f'<g transform="translate({fmt(x)} {fmt(y)})">'
        f'<g class="{cls}">'
        f'<g transform="rotate({rot}) scale({sc:.2f})">{body}</g>'
        f"</g></g>"
    )


# --------------------------------------------------------------------------- build
def build(theme: str) -> str:
    ink = THEMES[theme]["ink"]

    # name
    name_d, name_w = text_path(NAME, "Geist.ttf", 250, 104, tracking=-0.035)
    name_x, name_y = (W - name_w) / 2.0, 148.0

    # tagline (centered by its true width, no cursor) + scramble reveal
    tag_size = 21
    tag_tracking = 0.02
    _, tag_w = text_path(TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tracking=tag_tracking)
    tag_x, tag_y = (W - tag_w) / 2.0, 804.0
    sc_defs, sc_css, tag_svg = build_tagline_scramble(
        TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tag_tracking, tag_x, tag_y
    )

    # 35mm photographic eye
    eye_b64, aspect = build_eye_png_b64(theme, work_w=680)
    eye_w = EYE_TARGET_W
    eye_h = eye_w * aspect
    eye_x = EYE_CX - eye_w / 2.0
    eye_y = EYE_CY - eye_h / 2.0

    defs = (
        "<defs>"
        f"{sc_defs}"
        '<filter id="mb-heavy" x="-60%" y="-60%" width="220%" height="220%">'
        '<feGaussianBlur stdDeviation="5.5 1.3"/></filter>'
        '<filter id="mb-med" x="-55%" y="-55%" width="210%" height="210%">'
        '<feGaussianBlur stdDeviation="3.0 0.8"/></filter>'
        '<filter id="mb-soft" x="-45%" y="-45%" width="190%" height="190%">'
        '<feGaussianBlur stdDeviation="1.3 0.45"/></filter>'
        "</defs>"
    )

    style = f"""
    .ink{{fill:{ink}}}
    .eye{{transform-origin:{fmt(EYE_CX)}px {fmt(EYE_CY)}px;animation:eye-breathe 12s ease-in-out infinite}}
    .hc0{{animation:hdrift0 16s ease-in-out infinite}}
    .hc1{{animation:hdrift1 19s ease-in-out -5.4s infinite}}
    .sc{{opacity:0;animation:sc-flash .065s steps(1,end) 1}}
    .ch{{opacity:0;animation:ch-on .01s linear 1 forwards}}
    {sc_css}
    @keyframes eye-breathe{{
      0%,100%{{transform:translate(0,0) scale(1)}}
      50%{{transform:translate(2.5px,-1px) scale(1.008)}}
    }}
    @keyframes hdrift0{{
      0%,100%{{transform:translate(0,0)}}
      50%{{transform:translate(8px,-5px)}}
    }}
    @keyframes hdrift1{{
      0%,100%{{transform:translate(0,0)}}
      50%{{transform:translate(-8px,4px)}}
    }}
    @keyframes sc-flash{{0%{{opacity:.48}}100%{{opacity:0}}}}
    @keyframes ch-on{{to{{opacity:1}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.ch{{opacity:1!important}}.sc{{opacity:0!important}}}}
    """

    label = f"{NAME} - {TAGLINE}".replace("&", "&amp;")
    crows_svg = "\n".join(render_crow(c) for c in HERO_CROWS)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        defs,
        '<g class="ink">',
        f'<path transform="translate({fmt(name_x)} {fmt(name_y)})" d="{name_d}"/>',
        f'<g class="eye"><image x="{fmt(eye_x)}" y="{fmt(eye_y)}" width="{fmt(eye_w)}" height="{fmt(eye_h)}" '
        f'href="data:image/png;base64,{eye_b64}"/></g>',
        crows_svg,
        tag_svg,
        "</g></svg>",
    ]
    return "\n".join(parts)


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        svg = build(theme)
        p = OUT / f"hero-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
