"""Hero header: name, concentric-ring engraved eye with floating figure, tagline.

Writes assets/hero-dark.svg and assets/hero-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
EYE_IMG = ROOT / "scripts" / "eye_base.png"
OUT = ROOT / "assets"

NAME = "adarsh pathade"
TAGLINE = "diving deep into design & tech"

W, H = 1200, 860
EYE_CX, EYE_CY = 600.0, 462.0
EYE_TARGET_W = 780.0

THEMES = {
    "dark": {"ink": "#ededed"},   # shown on GitHub dark mode
    "light": {"ink": "#111111"},  # shown on GitHub light mode
}


# --------------------------------------------------------------------------- text
_font_cache: dict[tuple[str, int], TTFont] = {}


def load_font(file: str, wght: int) -> TTFont:
    key = (file, wght)
    if key not in _font_cache:
        f = TTFont(FONTS / file)
        if "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        _font_cache[key] = f
    return _font_cache[key]


def glyph_path(ch: str, file: str, wght: int, size: float):
    """Return (svg path d, advance width) for a single glyph at baseline (0, 0)."""
    font = load_font(file, wght)
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    s = size / upm
    gname = cmap.get(ord(ch))
    if gname is None:
        return "", 0.0
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    gs[gname].draw(TransformPen(pen, (s, 0, 0, -s, 0, 0)))
    return pen.getCommands(), hmtx[gname][0] * s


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


def text_path(text: str, file: str, wght: int, size: float, tracking: float = 0.0):
    """Return (svg path d, width) for text whose baseline starts at (0, 0)."""
    font = load_font(file, wght)
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    s = size / upm
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    x = 0.0
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            continue
        gs[gname].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += hmtx[gname][0] * s + tracking * size
    return pen.getCommands(), x - tracking * size


# ------------------------------------------------------------------------ helpers
def smoothstep(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sample_bilinear(field: np.ndarray, yy: np.ndarray, xx: np.ndarray) -> np.ndarray:
    h, w = field.shape
    mask_out = (yy < 0) | (yy > h - 1) | (xx < 0) | (xx > w - 1)
    yc = np.clip(yy, 0.0, h - 1.001)
    xc = np.clip(xx, 0.0, w - 1.001)
    y0 = yc.astype(int)
    x0 = xc.astype(int)
    fy = yc - y0
    fx = xc - x0
    a = field[y0, x0]
    b = field[y0, x0 + 1]
    c = field[y0 + 1, x0]
    d = field[y0 + 1, x0 + 1]
    val = (a * (1.0 - fx) + b * fx) * (1.0 - fy) + (c * (1.0 - fx) + d * fx) * fy
    return np.where(mask_out, 0.0, val)


def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ---------------------------------------------------------------------- eye field
def load_eye_field(path: Path, target_w: int = 800):
    """Load monochrome eye image, normalize luminance, find pupil & edge mask."""
    im = Image.open(path).convert("L")
    ow, oh = im.size
    target_h = int(round(target_w * oh / ow))
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    p2, p98 = np.percentile(arr, [2, 98])
    lum = np.clip((arr - p2) / max(p98 - p2, 1e-6), 0.0, 1.0)

    # locate pupil in central 30%x30% box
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

    # smooth elliptical vignette so ink density vanishes before image edges
    yy, xx = np.mgrid[0:target_h, 0:target_w]
    ex = (xx - cx_px) / (target_w * 0.49)
    ey = (yy - cy_px) / (target_h * 0.47)
    ed = np.sqrt(ex * ex + ey * ey)
    edge_mask = smoothstep(1.0, 0.50, ed)

    return lum, edge_mask, cx_px, cy_px, r_pupil_px


def density_for_theme(lum: np.ndarray, edge_mask: np.ndarray, theme: str) -> np.ndarray:
    if theme == "light":
        # dark lashes, iris shadow, lid crease = thick black rings on white
        return ((1.0 - lum) ** 1.15) * edge_mask
    # dark mode: bright sclera, eyelid highlights, iris sheen = thick white rings
    return (lum ** 1.10) * edge_mask


# --------------------------------------------------------------- concentric rings
def segment_to_path(cx: float, cy: float, r: float, thetas: np.ndarray, hws: np.ndarray) -> str:
    outer_r = r + hws
    inner_r = np.maximum(0.0, r - hws)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    ox = cx + outer_r * cos_t
    oy = cy + outer_r * sin_t
    ix = cx + inner_r * cos_t
    iy = cy + inner_r * sin_t

    pts = [f"{fmt(ox[0])} {fmt(oy[0])}"]
    for k in range(1, len(ox)):
        pts.append(f"L{fmt(ox[k])} {fmt(oy[k])}")
    for k in range(len(ix) - 1, -1, -1):
        pts.append(f"L{fmt(ix[k])} {fmt(iy[k])}")
    return "M" + "".join(pts) + "Z"


def concentric_rings(
    density: np.ndarray,
    cx_px: float,
    cy_px: float,
    px_to_canvas: float,
    cx: float,
    cy: float,
    r_pupil: float,
    r_max: float = 350.0,
    dr: float = 4.6,
    arc_step: float = 3.5,
    min_hw: float = 0.22,
):
    """Build grouped concentric engraved ring paths around (cx, cy)."""
    iris_paths: list[str] = []
    mid_paths: list[str] = []
    outer_paths: list[str] = []

    iris_cut = r_pupil * 2.7
    mid_cut = r_max * 0.62

    r = r_pupil + 2.0
    while r <= r_max:
        n = max(72, int(2.0 * math.pi * r / arc_step))
        thetas = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        sx = cx_px + (r * np.cos(thetas)) / px_to_canvas
        sy = cy_px + (r * np.sin(thetas)) / px_to_canvas
        dens = sample_bilinear(density, sy, sx)
        hws = 0.5 * dr * 0.96 * dens
        active = hws >= min_hw

        if active.any():
            if active.all():
                # full closed ring: emit as outer loop + inner cutout (evenodd)
                cos_t = np.cos(thetas)
                sin_t = np.sin(thetas)
                ox = cx + (r + hws) * cos_t
                oy = cy + (r + hws) * sin_t
                ix = cx + np.maximum(0.0, r - hws) * cos_t
                iy = cy + np.maximum(0.0, r - hws) * sin_t
                p_out = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in zip(ox, oy)) + "Z"
                p_in = "M" + "L".join(f"{fmt(x)} {fmt(y)}" for x, y in zip(ix[::-1], iy[::-1])) + "Z"
                segs = [p_out + p_in]
            else:
                # find contiguous True runs, wrapping across index 0
                idx0 = int(np.argmin(active))
                rot_a = np.roll(active, -idx0)
                rot_t = np.roll(thetas, -idx0)
                rot_h = np.roll(hws, -idx0)
                segs = []
                i = 0
                while i < n:
                    if not rot_a[i]:
                        i += 1
                        continue
                    j = i
                    while j < n and rot_a[j]:
                        j += 1
                    if j - i >= 2:
                        segs.append(segment_to_path(cx, cy, r, rot_t[i:j], rot_h[i:j]))
                    i = j

            if r <= iris_cut:
                iris_paths.extend(segs)
            elif r <= mid_cut:
                mid_paths.extend(segs)
            else:
                outer_paths.extend(segs)

        r += dr

    return "".join(iris_paths), "".join(mid_paths), "".join(outer_paths)


# ----------------------------------------------------------- tiny pupil silhouette
def tiny_figure_group(cx: float, cy: float, fill: str, scale: float = 1.18) -> str:
    """Minimal floating human silhouette (~33px tall) centered at (cx, cy)."""
    # Local coordinates centered at (0, 0), height from -14 (head top) to +14 (feet)
    head = '<circle cx="0" cy="-10.8" r="2.8"/>'
    body = (
        '<path d="'
        'M-2.4 -6.6 C-3.2 -6.4 -4.5 -5.2 -6.8 -2.8 L-8.6 -0.8 '
        'C-9.1 -0.2 -8.3 0.7 -7.6 0.1 L-5.2 -2.0 L-3.6 -3.1 '
        'L-3.0 2.0 L-5.4 10.6 L-6.2 13.4 C-6.4 14.1 -4.9 14.4 -4.5 13.6 '
        'L-2.0 6.8 L-0.4 3.4 L0.4 3.4 L2.1 7.0 L4.4 13.5 '
        'C4.8 14.3 6.2 14.0 6.0 13.2 L5.1 10.2 L3.1 1.8 L3.7 -3.2 '
        'L5.6 -1.5 L7.9 1.2 C8.5 1.8 9.4 1.0 8.8 0.3 L6.5 -2.8 '
        'C4.8 -5.0 3.3 -6.4 2.4 -6.6 Z"/>'
    )
    return f'<g transform="translate({fmt(cx)} {fmt(cy)}) scale({scale:.2f})" fill="{fill}">{head}{body}</g>'


# --------------------------------------------------------------------------- build
def build(theme: str, lum: np.ndarray, edge_mask: np.ndarray, cx_px: float, cy_px: float, r_pupil_px: float) -> str:
    ink = THEMES[theme]["ink"]
    px_to_canvas = EYE_TARGET_W / lum.shape[1]
    r_pupil = float(np.clip(r_pupil_px * px_to_canvas, 34.0, 46.0))

    # name
    name_d, name_w = text_path(NAME, "Geist.ttf", 250, 104, tracking=-0.035)
    name_x, name_y = (W - name_w) / 2.0, 148.0

    # tagline (centered by its true width, no cursor) + scramble reveal
    tag_size = 21
    tag_tracking = 0.02
    _, tag_w = text_path(TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tracking=tag_tracking)
    tag_x, tag_y = (W - tag_w) / 2.0, 800.0
    sc_defs, sc_css, tag_svg = build_tagline_scramble(
        TAGLINE, "JetBrainsMono.ttf", 350, tag_size, tag_tracking, tag_x, tag_y
    )

    # concentric rings
    dens = density_for_theme(lum, edge_mask, theme)
    iris_d, mid_d, outer_d = concentric_rings(
        dens, cx_px, cy_px, px_to_canvas, EYE_CX, EYE_CY, r_pupil, r_max=350.0, dr=4.6
    )

    # pupil catchlight offset (upper-left)
    cl_x, cl_y = EYE_CX - r_pupil * 0.56, EYE_CY - r_pupil * 0.56
    cl_r = 4.2

    if theme == "light":
        defs = (
            f'<defs>{sc_defs}<mask id="pupil-mask">'
            f'<rect x="{fmt(EYE_CX - r_pupil - 4)}" y="{fmt(EYE_CY - r_pupil - 4)}" '
            f'width="{fmt((r_pupil + 4) * 2)}" height="{fmt((r_pupil + 4) * 2)}" fill="#fff"/>'
            f'<g class="tiny-fig">{tiny_figure_group(EYE_CX, EYE_CY, "#000")}</g>'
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
            f'<g class="tiny-fig">{tiny_figure_group(EYE_CX, EYE_CY, ink)}</g>'
            f'<circle cx="{fmt(cl_x)}" cy="{fmt(cl_y)}" r="{fmt(cl_r)}" fill="{ink}" opacity=".9"/>'
        )

    style = f"""
    .ink{{fill:{ink}}}
    .rings{{fill:{ink};fill-rule:evenodd}}
    .gaze{{animation:gaze 11s ease-in-out infinite}}
    .tiny-fig{{animation:floaty 5.5s ease-in-out infinite}}
    .mid-rings{{animation:breathe 7.5s ease-in-out infinite}}
    .outer-rings{{animation:breathe 9.5s ease-in-out -3.2s infinite}}
    .sc{{opacity:0;animation:sc-flash .065s steps(1,end) 1}}
    .ch{{opacity:0;animation:ch-on .01s linear 1 forwards}}
    {sc_css}
    @keyframes gaze{{
      0%,100%{{transform:translate(0,0)}}
      32%{{transform:translate(3px,-1.2px)}}
      68%{{transform:translate(-2.5px,1px)}}
    }}
    @keyframes floaty{{
      0%,100%{{transform:translateY(-2px)}}
      50%{{transform:translateY(2px)}}
    }}
    @keyframes breathe{{
      0%,100%{{opacity:1}}
      50%{{opacity:.84}}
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
        tag_svg,
        "</g></svg>",
    ]
    return "\n".join(p for p in parts if p)


def main():
    OUT.mkdir(exist_ok=True)
    lum, edge_mask, cx_px, cy_px, r_pupil_px = load_eye_field(EYE_IMG, target_w=800)
    print(f"eye field: {lum.shape[1]}x{lum.shape[0]}, pupil=({cx_px:.1f},{cy_px:.1f}) r={r_pupil_px:.1f}px")
    for theme in THEMES:
        svg = build(theme, lum, edge_mask, cx_px, cy_px, r_pupil_px)
        p = OUT / f"hero-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
