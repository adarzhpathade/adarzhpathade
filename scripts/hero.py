"""Hero header: name, large concentric-ring engraved eye, flanking engraved crows, tagline.

Writes assets/hero-dark.svg and assets/hero-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from engrave import (
    concentric_rings,
    fmt,
    glyph_path,
    rasterize_crows,
    smoothstep,
    text_path,
)

ROOT = Path(__file__).resolve().parent.parent
EYE_IMG = ROOT / "scripts" / "eye_base.png"
OUT = ROOT / "assets"

NAME = "adarsh pathade"
TAGLINE = "diving deep into design & tech"

W, H = 1200, 860
EYE_CX, EYE_CY = 600.0, 468.0
EYE_TARGET_W = 1000.0
DR = 4.8

THEMES = {
    "dark": {"ink": "#ededed"},   # shown on GitHub dark mode
    "light": {"ink": "#111111"},  # shown on GitHub light mode
}

# Corner flanking crows (rasterized + engraved around the eye's origin)
# (pose, x, y, scale, rot_deg, opacity, streak_len)
HERO_CROWS_TL = [
    ("bank", 118, 268, 0.94, -18, 0.94, 16),
    ("far",  216, 218, 0.62, -10, 0.86, 9),
]
HERO_CROWS_BR = [
    ("down", 1078, 615, 0.98, -14, 0.94, 16),
    ("far",   968, 688, 0.64,  -8, 0.86, 9),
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


# ---------------------------------------------------------------------- eye field
def load_eye_field(path: Path, target_w: int = 1000):
    """Load monochrome eye image, normalize luminance, find pupil & edge mask."""
    im = Image.open(path).convert("L")
    ow, oh = im.size
    target_h = int(round(target_w * oh / ow))
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    p2, p98 = np.percentile(arr, [2, 98])
    lum = np.clip((arr - p2) / max(p98 - p2, 1e-6), 0.0, 1.0)

    x0, x1 = int(target_w * 0.35), int(target_w * 0.65)
    y0, y1 = int(target_h * 0.35), int(target_h * 0.65)
    sub = lum[y0:y1, x0:x1]
    dark = sub < 0.08
    if dark.any():
        ys, xs = np.nonzero(dark)
        cy_px = y0 + float(ys.mean())
        cx_px = x0 + float(xs.mean())
        r_pupil_px = float(np.sqrt(dark.sum() / np.pi))
    else:
        cx_px, cy_px = target_w / 2.0, target_h / 2.0
        r_pupil_px = target_h * 0.08

    # relaxed elliptical vignette so concentric rings sweep broadly across canvas
    yy, xx = np.mgrid[0:target_h, 0:target_w]
    ex = (xx - cx_px) / (target_w * 0.50)
    ey = (yy - cy_px) / (target_h * 0.49)
    ed = np.sqrt(ex * ex + ey * ey)
    edge_mask = smoothstep(1.0, 0.40, ed)

    return lum, edge_mask, cx_px, cy_px, r_pupil_px


def density_for_theme(lum: np.ndarray, edge_mask: np.ndarray, theme: str) -> np.ndarray:
    if theme == "light":
        return ((1.0 - lum) ** 1.15) * edge_mask
    return (lum ** 1.10) * edge_mask


def build_corner_crows() -> tuple[str, str]:
    """Rasterize and engrave the top-left and bottom-right corner crow pairs."""
    tl_field = rasterize_crows(W, H, HERO_CROWS_TL)
    br_field = rasterize_crows(W, H, HERO_CROWS_BR)
    (tl_d,) = concentric_rings(
        tl_field, EYE_CX, EYE_CY, 1.0, EYE_CX, EYE_CY,
        r_min=360.0, r_max=720.0, dr=3.6, arc_step=3.8, min_hw=0.20,
    )
    (br_d,) = concentric_rings(
        br_field, EYE_CX, EYE_CY, 1.0, EYE_CX, EYE_CY,
        r_min=360.0, r_max=720.0, dr=3.6, arc_step=3.8, min_hw=0.20,
    )
    return tl_d, br_d


# --------------------------------------------------------------------------- build
def build(
    theme: str,
    lum: np.ndarray,
    edge_mask: np.ndarray,
    cx_px: float,
    cy_px: float,
    r_pupil_px: float,
    crows_tl_d: str,
    crows_br_d: str,
) -> str:
    ink = THEMES[theme]["ink"]
    px_to_canvas = EYE_TARGET_W / lum.shape[1]
    r_pupil = float(np.clip(r_pupil_px * px_to_canvas, 38.0, 62.0))
    r_max = 475.0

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

    # eye concentric rings
    dens = density_for_theme(lum, edge_mask, theme)
    iris_d, mid_d, outer_d = concentric_rings(
        dens, cx_px, cy_px, px_to_canvas, EYE_CX, EYE_CY,
        r_min=r_pupil + 2.0, r_max=r_max, dr=DR, arc_step=4.2, min_hw=0.22,
        cuts=(r_pupil * 2.7, r_max * 0.62),
    )

    # clean pupil catchlight only (no person)
    cl_x, cl_y = EYE_CX - r_pupil * 0.50, EYE_CY - r_pupil * 0.48
    cl_r = 5.0

    if theme == "light":
        defs = (
            f'<defs>{sc_defs}<mask id="pupil-mask">'
            f'<rect x="{fmt(EYE_CX - r_pupil - 4)}" y="{fmt(EYE_CY - r_pupil - 4)}" '
            f'width="{fmt((r_pupil + 4) * 2)}" height="{fmt((r_pupil + 4) * 2)}" fill="#fff"/>'
            f'<circle cx="{fmt(cl_x)}" cy="{fmt(cl_y)}" r="{fmt(cl_r)}" fill="#000"/>'
            f'</mask></defs>'
        )
        pupil_svg = (
            f'<circle cx="{fmt(EYE_CX)}" cy="{fmt(EYE_CY)}" r="{fmt(r_pupil)}" '
            f'fill="{ink}" mask="url(#pupil-mask)"/>'
        )
    else:
        defs = f'<defs>{sc_defs}</defs>'
        pupil_svg = (
            f'<circle cx="{fmt(cl_x)}" cy="{fmt(cl_y)}" r="{fmt(cl_r)}" fill="{ink}" opacity=".9"/>'
        )

    style = f"""
    .ink{{fill:{ink}}}
    .rings{{fill:{ink};fill-rule:evenodd}}
    .gaze{{animation:gaze 11s ease-in-out infinite}}
    .mid-rings{{animation:breathe 7.5s ease-in-out infinite}}
    .outer-rings{{animation:breathe 9.5s ease-in-out -3.2s infinite}}
    .hc0{{animation:hdrift0 16s ease-in-out infinite}}
    .hc1{{animation:hdrift1 19s ease-in-out -5.4s infinite}}
    .sc{{opacity:0;animation:sc-flash .065s steps(1,end) 1}}
    .ch{{opacity:0;animation:ch-on .01s linear 1 forwards}}
    {sc_css}
    @keyframes gaze{{
      0%,100%{{transform:translate(0,0)}}
      32%{{transform:translate(3.5px,-1.2px)}}
      68%{{transform:translate(-2.8px,1px)}}
    }}
    @keyframes breathe{{
      0%,100%{{opacity:1}}
      50%{{opacity:.84}}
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
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        defs,
        '<g class="ink">',
        f'<path transform="translate({fmt(name_x)} {fmt(name_y)})" d="{name_d}"/>',
        '<g class="eye">',
        f'<path class="rings outer-rings" d="{outer_d}"/>',
        f'<path class="rings mid-rings" d="{mid_d}"/>',
        '<g class="gaze">',
        f'<path class="rings iris-rings" d="{iris_d}"/>',
        pupil_svg,
        "</g>",
        "</g>",
        f'<g class="hc0" opacity=".88"><path class="rings" d="{crows_tl_d}"/></g>',
        f'<g class="hc1" opacity=".88"><path class="rings" d="{crows_br_d}"/></g>',
        tag_svg,
        "</g></svg>",
    ]
    return "\n".join(parts)


def main():
    OUT.mkdir(exist_ok=True)
    lum, edge_mask, cx_px, cy_px, r_pupil_px = load_eye_field(EYE_IMG, target_w=int(EYE_TARGET_W))
    print(f"eye field: {lum.shape[1]}x{lum.shape[0]}, pupil=({cx_px:.1f},{cy_px:.1f}) r={r_pupil_px:.1f}px")
    crows_tl_d, crows_br_d = build_corner_crows()
    for theme in THEMES:
        svg = build(theme, lum, edge_mask, cx_px, cy_px, r_pupil_px, crows_tl_d, crows_br_d)
        p = OUT / f"hero-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
