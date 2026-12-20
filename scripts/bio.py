"""Bio section: center-aligned intro with concentric-ring engraved flying crows.

Writes assets/bio-dark.svg and assets/bio-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

from pathlib import Path

from engrave import concentric_rings, fmt, rasterize_crows, text_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

W, H = 1200, 460
RING_CX, RING_CY = 600.0, -120.0  # shared focal origin echoing the eye above
DR = 3.6

THEMES = {
    "dark": {"ink": "#ededed"},   # shown on GitHub dark mode
    "light": {"ink": "#111111"},  # shown on GitHub light mode
}

ARIA_LABEL = (
    "frontend developer & B.Tech CS student. "
    "I obsess over quiet motion, sharp typography, "
    "and interfaces that feel human."
)

# Each spec: (pose, x, y, scale, rot_deg, opacity, streak_len)
BACK_SPECS = [
    ("far",  305, 304, 0.72, -12, 0.90, 10),
    ("bank", 585, 356, 0.56,   6, 0.85, 12),
    ("far",  875, 290, 0.66, -16, 0.90, 10),
    ("high", 760, 382, 0.52,   4, 0.85, 10),
]

MID_SPECS = [
    ("bank",  240,  76, 0.86, -19, 0.95, 18),
    ("far",   360,  58, 0.62,  -8, 0.90, 10),
    ("high",  595,  64, 0.80, -14, 0.95, 16),
    ("far",   675,  94, 0.60,  -4, 0.88, 10),
    ("down",  885, 118, 0.90, -15, 0.95, 18),
    ("far",   485, 134, 0.64,  -9, 0.92, 10),
    ("far",   185, 408, 0.62, -10, 0.88, 10),
    ("bank", 1015, 412, 0.58, -15, 0.90, 12),
]

HERO_SPECS = [
    ("soar",  645, 166, 1.38,  -9, 1.00, 26),  # hero foreground crow
    ("bank",  840, 198, 0.98, -12, 0.96, 20),  # trailing pair
    ("down",  375, 198, 0.84,  -6, 0.94, 18),
    ("far",   435, 224, 0.58,   4, 0.88, 10),
]


def engrave_layer(specs: list[tuple]) -> str:
    field = rasterize_crows(W, H, specs)
    (d,) = concentric_rings(
        field, RING_CX, RING_CY, 1.0, RING_CX, RING_CY,
        r_min=90.0, r_max=760.0, dr=DR, arc_step=4.0, min_hw=0.20,
    )
    return d


def render_text() -> str:
    base_font, base_wght, base_size, base_track = "Geist.ttf", 300, 34.0, -0.02
    serif_font, serif_size, serif_track = "InstrumentSerif-Italic.ttf", 45.0, 0.0

    # Line 1
    l1_d, l1_w = text_path("frontend developer & B.Tech CS student.", base_font, base_wght, base_size, base_track)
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
    l3_d, l3_w = text_path("and interfaces that feel human.", base_font, base_wght, base_size, base_track)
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
def build(theme: str, back_d: str, mid_d: str, hero_d: str) -> str:
    ink = THEMES[theme]["ink"]

    style = f"""
    .ink{{fill:{ink}}}
    .rings{{fill:{ink};fill-rule:evenodd}}
    .fl0{{animation:drift0 15s ease-in-out infinite}}
    .fl1{{animation:drift1 18s ease-in-out -4.2s infinite}}
    .fl2{{animation:drift2 20s ease-in-out -8.5s infinite}}
    @keyframes drift0{{
      0%,100%{{transform:translate(0,0)}}
      50%{{transform:translate(10px,-5px)}}
    }}
    @keyframes drift1{{
      0%,100%{{transform:translate(0,0)}}
      50%{{transform:translate(-9px,4px)}}
    }}
    @keyframes drift2{{
      0%,100%{{transform:translate(0,0)}}
      50%{{transform:translate(7px,-3px)}}
    }}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    """

    label = ARIA_LABEL.replace("&", "&amp;")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        f"<style>{style}</style>",
        '<g class="ink">',
        f'<g class="fl2" opacity=".24"><path class="rings" d="{back_d}"/></g>',
        render_text(),
        f'<g class="fl1" opacity=".82"><path class="rings" d="{mid_d}"/></g>',
        f'<g class="fl0" opacity=".94"><path class="rings" d="{hero_d}"/></g>',
        "</g></svg>",
    ]
    return "\n".join(parts)


def main():
    OUT.mkdir(exist_ok=True)
    back_d = engrave_layer(BACK_SPECS)
    mid_d = engrave_layer(MID_SPECS)
    hero_d = engrave_layer(HERO_SPECS)
    for theme in THEMES:
        svg = build(theme, back_d, mid_d, hero_d)
        p = OUT / f"bio-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
