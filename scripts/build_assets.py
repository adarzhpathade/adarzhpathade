"""Builds the README's SVG panels with subsetted, embedded fonts.

Usage: python scripts/build_assets.py [path/to/fonts]
Fonts default to the sibling portfolio project's src/fonts.
"""
import base64
import hashlib
import io
import re
import sys
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "adrz - Portfolio" / "src" / "fonts"
OUT = ROOT / "assets"

INK, PAPER = "#080808", "#F0F0F0"
W = 1200

FONTS = {
    "light": ("PPNeueMontreal-Light.woff2", "NM Light"),
    "regular": ("PPNeueMontreal-Regular.woff2", "NM Regular"),
    "eiko": ("PPEiko-RegularItalic.woff2", "Eiko Italic"),
    "mono": ("FragmentMono-Regular.woff2", "Fragment Mono"),
}
FALLBACK = {
    "light": "'Helvetica Neue',Arial,sans-serif",
    "regular": "'Helvetica Neue',Arial,sans-serif",
    "eiko": "Georgia,serif",
    "mono": "Consolas,monospace",
}
_tt = {k: TTFont(FONT_DIR / f) for k, (f, _) in FONTS.items()}


def measure(text, font, size, tracking=0.0):
    tt = _tt[font]
    cmap, hmtx, upm = tt.getBestCmap(), tt["hmtx"], tt["head"].unitsPerEm
    units = 0
    for ch in text:
        glyph = cmap.get(ord(ch))
        if glyph is None:
            raise ValueError(f"{FONTS[font][0]} has no glyph for {ch!r} in {text!r}")
        units += hmtx[glyph][0]
    return units * size / upm + tracking * len(text)


class Svg:
    """Collects elements and the characters each font needs."""

    def __init__(self, name, height, width=W):
        self.name, self.h, self.w = name, height, width
        self.css, self.body = [], []
        self.used = {k: set() for k in FONTS}

    def text(self, x, y, s, font, size, fill, anchor="start", tracking=0, cls="", extra=""):
        self.used[font].update(s)
        self.body.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="{font} {cls}" font-size="{size}" fill="{fill}"'
            f' text-anchor="{anchor}" letter-spacing="{tracking}" xml:space="preserve"{extra}>{escape(s)}</text>'
        )

    def rich(self, x, y, segments, size, fill, at=None):
        """One text line with inline font changes, so the browser does the spacing. segments: [(text, font, size)]."""
        spans = []
        for t, font, fs in segments:
            self.used[font].update(t)
            spans.append(f'<tspan class="{font}" font-size="{fs}">{escape(t)}</tspan>')
        anim = f' class="rise"{delay(at)}' if at is not None else ""
        self.body.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}"{anim} xml:space="preserve">{"".join(spans)}</text>')

    def raw(self, markup):
        self.body.append(markup)

    def font_faces(self):
        faces = []
        for key, (file, family) in FONTS.items():
            chars = self.used[key]
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga"]
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)))
            font = TTFont(FONT_DIR / file)
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            data = base64.b64encode(buf.getvalue()).decode()
            faces.append(f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2');}}")
            faces.append(f".{key}{{font-family:'{family}',{FALLBACK[key]};}}")
        return "\n".join(faces)

    def write(self, label):
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(label)}">\n'
            f"<style>\n{self.font_faces()}\n{ANIM_CSS}{''.join(self.css)}\n</style>\n"
            + "\n".join(self.body)
            + "\n</svg>\n"
        )
        (OUT / self.name).write_text(svg, encoding="utf-8")
        print(f"{self.name}: {len(svg) / 1024:.0f} KB")


RISE_CSS = ""  # kept for call sites; the shared ANIM_CSS below now covers every panel

# Shared keyframes, staggered with per-element delays so the page plays top to bottom:
# header -> about -> toolkit -> portfolio -> contact. Everything is off under prefers-reduced-motion.
ANIM_CSS = (
    ".rise{opacity:0;transform-box:fill-box;animation:rise 1.1s cubic-bezier(.16,1,.3,1) forwards}"
    "@keyframes rise{from{opacity:0;transform:translateY(40%)}to{opacity:1;transform:translateY(0)}}"
    ".draw{stroke-dasharray:1200;stroke-dashoffset:1200;animation:draw 1.4s cubic-bezier(.16,1,.3,1) forwards}"
    "@keyframes draw{to{stroke-dashoffset:0}}"
    ".pulse{animation:pulse 2.4s ease-in-out infinite}"
    "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}"
    "@media (prefers-reduced-motion:reduce){.rise,.draw,.pulse{animation:none!important;opacity:1!important;"
    "transform:none!important;stroke-dashoffset:0!important}}\n"
)


def delay(seconds):
    return f' style="animation-delay:{seconds:.2f}s"'


# Labels are sized for phones too: the panels scale down to ~30% of their width there.
LABEL = 18
RULE_Y = 58
# Breathing room left under each section; GitHub stacks the images with no gap of their own.
GAP = 64


def rule(s, y, ink, x2=W, at=0.0):
    s.raw(f'<line class="draw" x1="0" y1="{y:.0f}" x2="{x2}" y2="{y:.0f}" stroke="{ink}" stroke-opacity=".2"{delay(at)}/>')


def section_label(s, num, title, ink, right=None, at=0.0):
    d = delay(at)
    s.text(0, 30, f"({num})", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + d)
    s.text(measure(f"({num}) ", "mono", LABEL, 1), 30, f"— {title}", "mono", LABEL, ink, tracking=1, cls="rise", extra=d)
    if right:
        s.text(W, 30, right, "mono", LABEL, ink, anchor="end", tracking=1, cls="rise", extra=' fill-opacity=".5"' + d)
    rule(s, RULE_Y, ink, at=at)


def header(name, ink):
    """Transparent header; one file per GitHub theme so the ink matches the page."""
    s = Svg(name, 384 + GAP)
    s.css.append(RISE_CSS)
    s.text(0, 30, "(PORTFOLIO '26)", "mono", LABEL, ink, tracking=1, cls="rise", extra=delay(0))
    s.text(W, 30, "(B.TECH CS & IT '28)", "mono", LABEL, ink, anchor="end", tracking=1, cls="rise", extra=delay(0.1))
    rule(s, RULE_Y, ink)

    letters = [(ch, "light") for ch in "ADARSH"] + [(ch, "eiko") for ch in "'26"]
    gap = .04  # breathing room between the sans name and the italic year, in em
    size = W / (sum(measure(ch, font, 1) for ch, font in letters) + gap)
    x, baseline = 0, 302
    for i, (ch, font) in enumerate(letters):
        if ch == "'":
            x += gap * size
        s.text(x, baseline, ch, font, f"{size:.1f}", ink, cls="rise", extra=f' style="animation-delay:{.1 + i * .06:.2f}s"')
        x += measure(ch, font, size)

    tagline = [("FRONTEND — ", "regular"), ("Developer", "eiko")]
    tsize = 36
    x = (W - sum(measure(t, f, tsize) for t, f in tagline)) / 2
    s.rich(x, 378, [(t, f, tsize + (4 if f == "eiko" else 0)) for t, f in tagline], tsize, ink, at=.9)
    s.write("ADARSH'26 — frontend developer, B.Tech CS & IT '28")


def about(name, ink):
    s = Svg(name, 412 + GAP)
    section_label(s, "01", "ABOUT", ink, at=1.0)

    words = [
        ("I", "light"), ("build", "light"), ("interfaces", "light"), ("that", "light"), ("feel", "eiko"),
        ("alive", "light"), ("—", "light"), ("responsive,", "light"), ("accessible", "light"), ("and", "light"),
        ("quietly", "eiko"), ("animated.", "light"), ("Right", "light"), ("now", "light"), ("I'm", "light"),
        ("growing", "light"), ("into", "light"), ("full-stack", "eiko"), ("architecture", "light"), ("while", "light"),
        ("sharpening", "light"), ("my", "light"), ("problem", "light"), ("solving", "light"), ("with", "light"),
        ("DSA", "light"), ("in", "light"), ("Java.", "light"),
    ]
    size, lh, left = 42, 54, 300
    x, y = left, 132
    for n, (word, font) in enumerate(words):
        fs = size + (4 if font == "eiko" else 0)
        w = measure(word, font, fs)
        if x + w > W:
            x, y = left, y + lh
        s.text(x, y, word, font, fs, ink, cls="rise", extra=delay(1.2 + n * .05))
        x += w + measure(" ", "light", size)

    rule(s, 330, ink, at=2.6)
    meta = [
        ("ROLE", "Frontend Developer"),
        ("EDUCATION", "B.Tech CS & IT, 2024—28"),
        ("FOCUS", "UI engineering & motion"),
        ("PRACTICE", "DSA in Java"),
    ]
    col = W / 4
    for i, (k, v) in enumerate(meta):
        s.text(i * col, 372, k, "mono", 16, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(2.7 + i * .1))
        s.text(i * col, 410, v, "regular", 24, ink, cls="rise", extra=delay(2.8 + i * .1))
    s.write("About: I build interfaces that feel alive — responsive, accessible and quietly animated. "
            "Right now I'm growing into full-stack architecture while sharpening my problem solving with DSA in Java.")


def toolkit(name, ink):
    rows = [
        ("LANGUAGES", ["Java", "JavaScript", "TypeScript", "HTML", "CSS"]),
        ("FRONTEND", ["React", "Next.js", "Tailwind CSS", "GSAP", "Framer Motion", "Three.js"]),
        ("BACKEND", ["Node.js", "Express", "PostgreSQL", "MongoDB", "Drizzle ORM", "Supabase"]),
        ("TOOLS", ["Git", "GitHub", "VS Code", "Figma", "Postman", "Vercel"]),
    ]
    left, row_h, top = 300, 104, RULE_Y

    def line(items):
        """Comma-separated list whose final joiner is an Eiko italic ampersand."""
        return [(", ".join(items[:-1]) + " ", "light"), ("&", "eiko"), (" " + items[-1], "light")]

    size = min(40, min((W - left) / sum(measure(t, f, 1) for t, f in line(items)) for _, items in rows))

    end = top + row_h * len(rows)
    s = Svg(name, end + GAP)
    section_label(s, "02", "TOOLKIT", ink, at=3.2)
    for i, (label, items) in enumerate(rows):
        y = top + 56 + i * row_h
        s.text(left, y, label, "mono", 16, ink, tracking=1.5, cls="rise", extra=' fill-opacity=".55"' + delay(3.4 + i * .15))
        s.rich(left, y + 46, [(t, font, f"{size + (3 if font == 'eiko' else 0):.1f}") for t, font in line(items)],
               f"{size:.1f}", ink, at=3.5 + i * .15)
    s.write("Toolkit — " + ". ".join(f"{label.title()}: {', '.join(items)}" for label, items in rows))


def portfolio(name, ink):
    """Whole image is the link to the portfolio, so it reads as one big call to action."""
    eiko_scale = 1.08
    line = [("VISIT MY ", "light", 1), ("portfolio", "eiko", eiko_scale), (" ↗", "light", 1)]
    size = W / sum(measure(t, f, scale) for t, f, scale in line) * .985
    baseline = 82 + size * .95  # clears the tall italic f
    bottom = baseline + size * .42  # clears the italic p descender

    s = Svg(name, round(bottom + 46 + GAP))
    section_label(s, "03", "PORTFOLIO", ink, right="ADRZ-26.VERCEL.APP", at=4.4)
    s.rich(0, baseline, [(t, f, f"{size * scale:.1f}") for t, f, scale in line], f"{size:.1f}", ink, at=4.6)
    rule(s, bottom, ink, at=5.0)
    s.text(0, bottom + 40, "CODE, AI, MOTION & VISUALS", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(5.2))
    s.text(W, bottom + 40, "(CLICK TO OPEN ↗)", "mono", LABEL, ink, anchor="end", tracking=1, cls="pulse")
    s.write("Visit my portfolio — adrz-26.vercel.app")


def contact(name, ink):
    s = Svg(name, RULE_Y + 2)
    section_label(s, "04", "CONTACT", ink, right="SAY HELLO", at=5.6)
    s.write("Contact")


LINK_W = 400


def contact_link(name, ink, num, word, at=5.9):
    """One clickable third of the contact row; the README places three side by side."""
    s = Svg(name, 150, width=LINK_W)
    s.text(0, 40, f"({num})", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(at))
    s.rich(0, 118, [(word + " ", "light", 64), ("↗", "light", 52)], 64, ink, at=at + .1)
    s.write(f"{word} ↗")


def bust_readme_cache():
    """GitHub caches images by URL, so stamp each asset link with a hash of its content."""
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    for svg in OUT.glob("*.svg"):
        digest = hashlib.sha1(svg.read_bytes()).hexdigest()[:8]
        text = re.sub(rf"assets/{re.escape(svg.name)}(\?v=\w+)?", f"assets/{svg.name}?v={digest}", text)
    readme.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for theme, ink in (("light", INK), ("dark", PAPER)):
        header(f"header-{theme}.svg", ink)
        about(f"about-{theme}.svg", ink)
        toolkit(f"toolkit-{theme}.svg", ink)
        portfolio(f"portfolio-{theme}.svg", ink)
        contact(f"contact-{theme}.svg", ink)
        for k, (num, word) in enumerate((("01", "LinkedIn"), ("02", "Email"), ("03", "GitHub"))):
            contact_link(f"contact-{word.lower()}-{theme}.svg", ink, num, word, at=5.9 + k * .2)
    bust_readme_cache()
