"""Bio section: center-aligned intro with shutter-drag motion-blurred flying crows.

Writes assets/bio-dark.svg and assets/bio-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

from pathlib import Path

from engrave import CROWS, build_veil_png_b64, fmt, text_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

W, H = 1200, 460

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237), "veil_alpha": 0.16},   # GitHub dark mode
    "light": {"ink": "#111111", "rgb": (17, 17, 17), "veil_alpha": 0.30},     # GitHub light mode
}

ARIA_LABEL = (
    "frontend developer & B.Tech CS student. "
    "I obsess over quiet motion, sharp typography, "
    "and interfaces that feel human."
)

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
def build(theme: str) -> str:
    ink = THEMES[theme]["ink"]

    # flowing diagonal frosted-glass veil bridging Hero eye -> Crows -> Tech Stack S-curve
    veil_lobes = [
        (0.85, 0.44, 0.22, 0.18, 0.20, -14),
        (1.05, 0.52, 0.52, 0.22, 0.26, -18),
        (0.80, 0.40, 0.80, 0.16, 0.20, -12),
        (0.32, 0.66, 0.46, 0.18, 0.18, 8),
    ]
    veil_b64 = build_veil_png_b64(
        W, H, THEMES[theme]["rgb"], veil_lobes,
        peak_alpha=THEMES[theme]["veil_alpha"], seed=107, work_w=300,
        blur1=9, blur2=22, edge_pad=(0.14, 0.16), grain_std=0.030,
    )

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
    .veil{{transform-origin:600px 230px;animation:veil-drift 17s ease-in-out -3s infinite}}
    .fl0{{transform-box:fill-box;transform-origin:center;animation:glide0 15s ease-in-out infinite}}
    .fl1{{transform-box:fill-box;transform-origin:center;animation:glide1 18s ease-in-out -4.2s infinite}}
    .fl2{{transform-box:fill-box;transform-origin:center;animation:glide2 13s ease-in-out -7.5s infinite}}
    .fl3{{transform-box:fill-box;transform-origin:center;animation:glide3 19s ease-in-out -2.8s infinite}}
    .fl4{{transform-box:fill-box;transform-origin:center;animation:glide4 21s ease-in-out -9.4s infinite}}
    @keyframes veil-drift{{
      0%,100%{{transform:translate(0,0) scale(1)}}
      50%{{transform:translate(5px,-3px) scale(1.015)}}
    }}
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
        f'<g class="veil"><image x="0" y="0" width="{W}" height="{H}" href="data:image/png;base64,{veil_b64}"/></g>',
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
