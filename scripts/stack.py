"""Tech stack section: frosted-glass 35mm shadow with scattered editorial typography.

Writes assets/stack-dark.svg and assets/stack-light.svg (transparent backgrounds).
Text is converted to outlines so the fonts render identically everywhere.
"""
from __future__ import annotations

from pathlib import Path

from engrave import build_veil_png_b64, fmt, text_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

W, H = 1200, 740

THEMES = {
    "dark": {"ink": "#ededed", "rgb": (237, 237, 237), "peak_alpha": 0.22},
    "light": {"ink": "#111111", "rgb": (17, 17, 17), "peak_alpha": 0.48},
}

ARIA_LABEL = (
    "Stack: TypeScript, JavaScript, Java, HTML, CSS, React, Next.js, Tailwind CSS, "
    "GSAP, Framer Motion, Three.js, Node.js, Express, PostgreSQL, MongoDB, Drizzle ORM, "
    "Supabase, Git, GitHub, Figma, VS Code, Postman, Vercel."
)

# Voice A: tiny wide-tracked uppercase editorial whispers (Instrument Serif Regular)
# (text, x, y, size, tracking, opacity, align)
WHISPERS = [
    ("LANGUAGES",                    96,  92, 15, 0.28, 0.72, "left"),
    ("INTERFACE & MOTION",          785, 118, 15, 0.28, 0.70, "left"),
    ("ALL THE PIECES THAT SHIP",     84, 344, 14, 0.30, 0.68, "left"),
    ("BACKEND & DATA",              825, 388, 15, 0.28, 0.72, "left"),
    ("THE TOOLS I REACH FOR",       600, 566, 14, 0.30, 0.78, "center"),
]

# Voice B: crisp tool names (Geist Light/Regular) weaving around the central S-curve shadow
# (text, x, y, size, opacity, align)
TOOLS = [
    # Languages cluster (upper-left / upper-center)
    ("TypeScript",    152, 146, 24, 0.94, "left"),
    ("JavaScript",    288, 194, 22, 0.88, "left"),
    ("Java",          118, 226, 23, 0.90, "left"),
    ("HTML",          218, 274, 22, 0.88, "left"),
    ("CSS",           312, 274, 22, 0.86, "left"),

    # Frontend & Motion cluster (upper-right & mid-left)
    ("React",         818, 168, 25, 0.95, "left"),
    ("Next.js",       914, 168, 23, 0.90, "left"),
    ("Tailwind CSS",  862, 224, 23, 0.90, "left"),
    ("GSAP",          776, 276, 24, 0.92, "left"),
    ("Framer Motion", 872, 276, 22, 0.88, "left"),
    ("Three.js",      968, 326, 23, 0.90, "left"),

    # Backend & Data cluster (mid-left lower + mid-right & lower-right)
    ("Node.js",       168, 408, 24, 0.92, "left"),
    ("Express",       290, 408, 22, 0.88, "left"),
    ("PostgreSQL",    812, 444, 23, 0.92, "left"),
    ("MongoDB",       966, 444, 22, 0.88, "left"),
    ("Drizzle ORM",   848, 496, 22, 0.88, "left"),
    ("Supabase",      212, 466, 23, 0.90, "left"),

    # Tools cluster (lower-left & lower-center)
    ("Git",           138, 560, 23, 0.90, "left"),
    ("GitHub",        196, 560, 23, 0.92, "left"),
    ("Figma",         306, 616, 25, 0.94, "left"),
    ("VS Code",       410, 616, 22, 0.88, "left"),
    ("Postman",       526, 668, 22, 0.86, "left"),
    ("Vercel",        652, 668, 24, 0.92, "left"),
]


# ------------------------------------------------------ 35mm frosted-glass shadow
SHADOW_LOBES = [
    # Sinuous S-curve spine weaving from upper-left-center through middle down to lower-center
    (0.95, 0.36, 0.16, 0.056, 0.15, -20),
    (1.05, 0.41, 0.32, 0.058, 0.14, -30),
    (1.40, 0.54, 0.49, 0.072, 0.17, -16),   # richer central waist
    (0.78, 0.43, 0.38, 0.150, 0.015, 2),    # delicate horizontal wisp (ref 4)
    (1.02, 0.51, 0.67, 0.068, 0.14, 16),
    (0.85, 0.48, 0.84, 0.064, 0.14, -10),
    # Ambient frosted atmospheric halo leaning left/right
    (0.26, 0.52, 0.46, 0.24, 0.36, -6),
    (0.16, 0.30, 0.32, 0.16, 0.22, 12),
    (0.14, 0.68, 0.66, 0.18, 0.24, -10),
]


def build_shadow_png_b64(theme: str, work_w: int = 420) -> str:
    """Procedural sinuous S-curve shadow through frosted glass with film grain."""
    return build_veil_png_b64(
        W, H, THEMES[theme]["rgb"], SHADOW_LOBES,
        peak_alpha=THEMES[theme]["peak_alpha"], seed=31, work_w=work_w,
        blur1=9, blur2=22, edge_pad=(0.16, 0.14), grain_std=0.032,
    )


# --------------------------------------------------------------------------- text
def render_typography() -> str:
    elems: list[str] = []

    # Voice A: tiny wide-tracked uppercase whispers
    for text, x, y, size, track, op, align in WHISPERS:
        d, w = text_path(text, "InstrumentSerif-Regular.ttf", None, size, track)
        tx = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
        elems.append(f'<path transform="translate({fmt(tx)} {fmt(y)})" opacity="{op:.2f}" d="{d}"/>')

    # Voice B: crisp grounded tool names
    for text, x, y, size, op, align in TOOLS:
        d, w = text_path(text, "Geist.ttf", 380, size, -0.015)
        tx = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
        elems.append(f'<path transform="translate({fmt(tx)} {fmt(y)})" opacity="{op:.2f}" d="{d}"/>')

    # Bottom-right editorial colophon ("stack / CRAFT & SYSTEMS")
    col_x = 1108.0
    col_d, col_w = text_path("stack", "InstrumentSerif-Italic.ttf", None, 40.0, 0.0)
    sub_d, sub_w = text_path("CRAFT & SYSTEMS", "InstrumentSerif-Regular.ttf", None, 13.0, 0.24)
    elems.append(f'<path transform="translate({fmt(col_x - col_w)} 656)" opacity=".95" d="{col_d}"/>')
    elems.append(f'<path transform="translate({fmt(col_x - sub_w)} 678)" opacity=".68" d="{sub_d}"/>')

    return "\n".join(elems)


# --------------------------------------------------------------------------- build
def build(theme: str) -> str:
    ink = THEMES[theme]["ink"]
    shadow_b64 = build_shadow_png_b64(theme, work_w=420)

    style = f"""
    .ink{{fill:{ink}}}
    .shadow{{transform-origin:600px 370px;animation:sh-drift 16s ease-in-out infinite}}
    @keyframes sh-drift{{
      0%,100%{{transform:translate(0,0) scale(1)}}
      50%{{transform:translate(6px,-4px) scale(1.015)}}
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
        f'<g class="shadow"><image x="0" y="0" width="{W}" height="{H}" '
        f'href="data:image/png;base64,{shadow_b64}"/></g>',
        render_typography(),
        "</g></svg>",
    ]
    return "\n".join(parts)


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        svg = build(theme)
        p = OUT / f"stack-{theme}.svg"
        p.write_text(svg, encoding="utf-8")
        print(f"{p.name}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
