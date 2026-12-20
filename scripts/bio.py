"""Bio section: center-aligned intro with motion-blurred flying crows.

Writes assets/bio-dark.svg and assets/bio-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"

W, H = 1200, 460

THEMES = {
    "dark": {"ink": "#ededed"},   # shown on GitHub dark mode
    "light": {"ink": "#111111"},  # shown on GitHub light mode
}

ARIA_LABEL = (
    "frontend developer & B.Tech CS student. "
    "I obsess over quiet motion, sharp typography, "
    "and interfaces that feel human."
)


# --------------------------------------------------------------------------- text
_font_cache: dict[tuple[str, int | None], TTFont] = {}


def load_font(file: str, wght: int | None) -> TTFont:
    key = (file, wght)
    if key not in _font_cache:
        f = TTFont(FONTS / file)
        if wght is not None and "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        _font_cache[key] = f
    return _font_cache[key]


def text_path(text: str, file: str, wght: int | None, size: float, tracking: float = 0.0):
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
    return pen.getCommands(), x - (tracking * size if text else 0.0)


def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ------------------------------------------------------------------ crow silhouettes
# Five anatomical crow-in-flight silhouettes centered near (0, 0)
CROWS = {
    # 0: broad soaring hero crow (wide feathered wings, angled tail, sleek head/beak)
    "soar": (
        "M-112 -22 C-92 -19 -68 -14 -46 -11 C-28 -8 -16 -9 -5 -7 "
        "C1 -10 8 -13 15 -12 C21 -11 25 -8 30 -6 C25 -4 20 -3 16 -2 "
        "C36 -7 62 -14 88 -17 C98 -18 106 -16 112 -12 C102 -10 92 -7 84 -3 "
        "C64 2 44 5 24 6 C14 7 6 8 -2 10 C-6 15 -11 22 -17 29 "
        "C-20 26 -21 23 -22 19 C-27 23 -32 27 -38 30 C-37 24 -34 18 -30 13 "
        "C-26 9 -20 6 -15 4 C-32 4 -50 2 -68 -2 C-84 -6 -98 -12 -112 -22 Z"
    ),
    # 1: banking crow (asymmetric wings, tilting into a turn)
    "bank": (
        "M-78 14 C-60 4 -42 -4 -24 -9 C-13 -12 -5 -12 3 -9 "
        "C9 -12 15 -13 21 -10 C25 -8 28 -5 32 -3 C27 -2 22 -1 19 1 "
        "C34 -5 54 -14 74 -26 C81 -30 87 -30 92 -27 C84 -20 73 -11 61 -3 "
        "C46 5 30 9 15 11 C7 12 2 14 -3 18 C-7 23 -12 28 -18 33 "
        "C-21 29 -22 24 -20 19 C-24 22 -28 24 -33 25 C-31 19 -28 14 -24 10 "
        "C-38 11 -52 13 -66 15 C-71 16 -75 16 -78 14 Z"
    ),
    # 2: deep downstroke (strong arched wings pitching forward)
    "down": (
        "M-72 20 C-56 4 -39 -10 -22 -16 C-12 -19 -3 -17 4 -13 "
        "C10 -15 17 -15 23 -11 C27 -8 30 -4 33 -1 C28 -1 23 0 18 1 "
        "C32 0 48 3 63 11 C70 15 76 21 80 28 C70 23 59 17 47 13 "
        "C34 9 22 7 11 7 C4 8 -2 10 -6 14 C-9 19 -13 25 -18 30 "
        "C-21 26 -22 21 -20 16 C-26 17 -31 15 -34 11 C-29 8 -23 5 -18 2 "
        "C-31 3 -45 8 -58 14 C-64 17 -68 19 -72 20 Z"
    ),
    # 3: high-wing glide (swept upward dihedral wings, flared tail)
    "high": (
        "M-66 -28 C-48 -18 -31 -7 -16 1 C-9 4 -3 5 3 4 "
        "C8 1 13 -2 19 -2 C24 -2 28 0 32 3 C27 4 23 5 19 6 "
        "C33 -2 48 -12 62 -25 C68 -30 74 -33 78 -33 C70 -23 61 -12 50 -2 "
        "C38 7 25 12 12 13 C6 14 2 16 -2 20 C-5 24 -9 29 -14 33 "
        "C-17 30 -18 26 -17 22 C-21 25 -25 27 -30 28 C-28 22 -24 17 -20 13 "
        "C-32 7 -44 -2 -55 -13 C-60 -18 -64 -23 -66 -28 Z"
    ),
    # 4: compact distant crow (streamlined silhouette)
    "far": (
        "M-42 -8 C-30 -7 -19 -5 -9 -2 C-4 -1 1 -1 5 -2 "
        "C9 -4 14 -4 18 -1 C21 0 23 2 26 3 C22 4 19 4 16 4 "
        "C24 0 34 -4 44 -6 C48 -7 51 -6 54 -4 C47 -1 39 3 31 5 "
        "C22 7 13 8 4 8 C0 9 -4 11 -8 14 C-10 12 -11 10 -10 8 "
        "C-19 5 -29 0 -37 -4 C-39 -5 -41 -7 -42 -8 Z"
    ),
}

# Back layer (rendered behind text): (pose, x, y, scale, rot_deg, opacity, filter_id, flight_cls)
BACK_CROWS = [
    ("far",  305, 304, 0.56, -12, 0.22, "mb-soft", "fl3"),
    ("bank", 585, 356, 0.44,   6, 0.14, "mb-med",  "fl4"),
    ("far",  875, 290, 0.50, -16, 0.22, "mb-soft", "fl3"),
    ("high", 760, 382, 0.38,   4, 0.14, "mb-med",  "fl4"),
]

# Front / sky layer (rendered above text):
# Asymmetric organic flock sweeping diagonally toward upper-right/center
FRONT_CROWS = [
    ("bank",  240,  76, 0.78, -19, 0.80, "mb-med",   "fl1"),
    ("far",   360,  58, 0.42,  -8, 0.55, "mb-soft",  "fl2"),
    ("high",  595,  64, 0.70, -14, 0.76, "mb-med",   "fl0"),
    ("far",   675,  94, 0.44,  -4, 0.54, "mb-soft",  "fl2"),
    ("down",  885, 118, 0.84, -15, 0.80, "mb-med",   "fl1"),
    ("soar",  645, 166, 1.30,  -9, 0.90, "mb-heavy", "fl0"),  # hero foreground crow
    ("bank",  835, 198, 0.92, -12, 0.82, "mb-heavy", "fl1"),  # tight trailing pair
    ("far",   485, 134, 0.46,  -9, 0.58, "mb-soft",  "fl2"),
    ("down",  375, 198, 0.74,  -6, 0.72, "mb-heavy", "fl0"),
    ("far",   432, 224, 0.38,   4, 0.48, "mb-soft",  "fl3"),
    ("far",   185, 408, 0.44, -10, 0.44, "mb-soft",  "fl3"),
    ("bank", 1015, 412, 0.46, -15, 0.48, "mb-soft",  "fl4"),
]


def render_crow(spec: tuple) -> str:
    pose, x, y, sc, rot, op, flt, cls = spec
    d = CROWS[pose]
    # Shutter-drag effect: trailing motion-blurred pass + crisper leading body pass
    if flt == "mb-heavy":
        body = (
            f'<path transform="translate(-5 1.5)" opacity="{op * 0.62:.2f}" filter="url(#mb-heavy)" d="{d}"/>'
            f'<path transform="translate(2 -0.5)" opacity="{op * 0.92:.2f}" filter="url(#mb-soft)" d="{d}"/>'
        )
    elif flt == "mb-med":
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


def render_text() -> str:
    base_font, base_wght, base_size, base_track = "Geist.ttf", 300, 34.0, -0.02
    serif_font, serif_size, serif_track = "InstrumentSerif-Italic.ttf", 45.0, 0.0

    # Line 1
    l1_text = "frontend developer & B.Tech CS student."
    l1_d, l1_w = text_path(l1_text, base_font, base_wght, base_size, base_track)
    l1_x, l1_y = (W - l1_w) / 2.0, 292.0

    # Line 2 (mixed Geist + Instrument Serif Italic + Geist)
    s1_d, s1_w = text_path("I obsess over ", base_font, base_wght, base_size, base_track)
    s2_d, s2_w = text_path("quiet motion", serif_font, None, serif_size, serif_track)
    s3_d, s3_w = text_path(", sharp typography,", base_font, base_wght, base_size, base_track)
    gap_after_pre = 4.0
    gap_after_serif = 2.5
    l2_total = s1_w + gap_after_pre + s2_w + gap_after_serif + s3_w
    l2_x, l2_y = (W - l2_total) / 2.0, 348.0
    s2_x = l2_x + s1_w + gap_after_pre
    s3_x = s2_x + s2_w + gap_after_serif

    # Line 3
    l3_text = "and interfaces that feel human."
    l3_d, l3_w = text_path(l3_text, base_font, base_wght, base_size, base_track)
    l3_x, l3_y = (W - l3_w) / 2.0, 404.0

    return "\n".join([
        '<g class="bio-text">',
        f'<path transform="translate({fmt(l1_x)} {fmt(l1_y)})" opacity=".88" d="{l1_d}"/>',
        f'<path transform="translate({fmt(l2_x)} {fmt(l2_y)})" opacity=".88" d="{s1_d}"/>',
        f'<path transform="translate({fmt(s2_x)} {fmt(l2_y)})" opacity="1" d="{s2_d}"/>',
        f'<path transform="translate({fmt(s3_x)} {fmt(l2_y)})" opacity=".88" d="{s3_d}"/>',
        f'<path transform="translate({fmt(l3_x)} {fmt(l3_y)})" opacity=".88" d="{l3_d}"/>',
        "</g>",
    ])


# --------------------------------------------------------------------------- build
def build(theme: str) -> str:
    ink = THEMES[theme]["ink"]

    defs = (
        "<defs>"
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
    .fl0{{transform-box:fill-box;transform-origin:center;animation:glide0 15s ease-in-out infinite}}
    .fl1{{transform-box:fill-box;transform-origin:center;animation:glide1 18s ease-in-out -4.2s infinite}}
    .fl2{{transform-box:fill-box;transform-origin:center;animation:glide2 13s ease-in-out -7.5s infinite}}
    .fl3{{transform-box:fill-box;transform-origin:center;animation:glide3 19s ease-in-out -2.8s infinite}}
    .fl4{{transform-box:fill-box;transform-origin:center;animation:glide4 21s ease-in-out -9.4s infinite}}
    @keyframes glide0{{
      0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}
      50%{{transform:translate(12px,-6px) rotate(-2.0deg) scaleY(.96)}}
    }}
    @keyframes glide1{{
      0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}
      50%{{transform:translate(-11px,5px) rotate(2.2deg) scaleY(1.04)}}
    }}
    @keyframes glide2{{
      0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}
      50%{{transform:translate(9px,-4px) rotate(-1.6deg) scaleY(.95)}}
    }}
    @keyframes glide3{{
      0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}
      50%{{transform:translate(7px,-3px) rotate(-1.2deg) scaleY(.97)}}
    }}
    @keyframes glide4{{
      0%,100%{{transform:translate(0,0) rotate(0deg) scaleY(1)}}
      50%{{transform:translate(-6px,3px) rotate(1.4deg) scaleY(1.03)}}
    }}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    """

    label = ARIA_LABEL.replace("&", "&amp;")
    back_svg = "\n".join(render_crow(c) for c in BACK_CROWS)
    front_svg = "\n".join(render_crow(c) for c in FRONT_CROWS)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        defs,
        '<g class="ink">',
        back_svg,
        render_text(),
        front_svg,
        "</g></svg>",
    ]
    return "\n".join(parts)


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        svg = build(theme)
        p = OUT / f"bio-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
