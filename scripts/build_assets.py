"""Builds the README's SVG panels with subsetted, embedded fonts.

Usage: python scripts/build_assets.py [path/to/fonts]
Fonts default to the sibling portfolio project's src/fonts.
"""
import base64
import hashlib
import io
import json
import re
import sys
from datetime import date, timedelta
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
    ".pop{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .5s cubic-bezier(.2,1.4,.4,1) forwards}"
    "@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}"
    ".grow{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .9s cubic-bezier(.16,1,.3,1) forwards}"
    "@keyframes grow{to{transform:scaleY(1)}}"
    ".ring{transform-box:fill-box;transform-origin:center;animation:ring 3.2s ease-out infinite}"
    "@keyframes ring{0%{opacity:.55;transform:scale(.3)}100%{opacity:0;transform:scale(1.6)}}"
    ".fin{visibility:hidden}"
    "@media (prefers-reduced-motion:reduce){.rise,.draw,.pulse,.pop,.grow,.ring{animation:none!important;opacity:1!important;"
    "transform:none!important;stroke-dashoffset:0!important}.ring{opacity:0!important}.cnt{display:none!important}"
    ".fin{visibility:visible!important}}\n"
)


SHIFT = 0.0  # seconds added to every delay; set per panel by schedule() so the page plays top to bottom
SEEN = []  # every unshifted delay used while rendering, so schedule() can measure a panel's span


def delay(seconds):
    SEEN.append(seconds)
    return f' style="animation-delay:{seconds + SHIFT:.2f}s"'


STEP = .3  # pause between the last reveal of one section and the first of the next


def schedule(sections):
    """Plays sections strictly one after another, in page order.

    Each section is rendered once unshifted to measure its first and last delay, then again shifted so it
    starts STEP after the previous section's last element. Hand-picked offsets drifted out of order whenever
    a section's content changed, so the timing is measured instead of written down.
    """
    global SHIFT
    clock = 0.0
    for render in sections:
        SHIFT = 0.0
        SEEN.clear()
        render()
        lo, hi = min(SEEN), max(SEEN)
        SHIFT = clock - lo
        render()
        clock += hi - lo + STEP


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
        s.text(x, baseline, ch, font, f"{size:.1f}", ink, cls="rise", extra=delay(.1 + i * .06))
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
    section_label(s, "03", "TOOLKIT", ink, at=3.2)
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
    section_label(s, "06", "PORTFOLIO", ink, right="ADRZ-26.VERCEL.APP", at=4.4)
    s.rich(0, baseline, [(t, f, f"{size * scale:.1f}") for t, f, scale in line], f"{size:.1f}", ink, at=4.6)
    rule(s, bottom, ink, at=5.0)
    s.text(0, bottom + 40, "CODE, AI, MOTION & VISUALS", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(5.2))
    s.text(W, bottom + 40, "(CLICK TO OPEN ↗)", "mono", LABEL, ink, anchor="end", tracking=1, cls="pulse")
    s.write("Visit my portfolio — adrz-26.vercel.app")


def contact(name, ink):
    s = Svg(name, RULE_Y + 2)
    section_label(s, "07", "CONTACT", ink, right="SAY HELLO", at=5.6)
    s.write("Contact")


LINK_W = 400


def contact_link(name, ink, num, word, at=5.9):
    """One clickable third of the contact row; the README places three side by side."""
    s = Svg(name, 150, width=LINK_W)
    s.text(0, 40, f"({num})", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(at))
    s.rich(0, 118, [(word + " ", "light", 64), ("↗", "light", 52)], 64, ink, at=at + .1)
    s.write(f"{word} ↗")


# ---------------------------------------------------------------- data-driven panels
DATA = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
DAYS = [(date.fromisoformat(d["date"]), d["contributionCount"]) for d in DATA["days"]]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def stats():
    counts = dict(DAYS)
    active = sum(1 for c in counts.values() if c)
    longest = run = 0
    for _, c in DAYS:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, d = 0, DAYS[-1][0]
    if not counts[d]:
        d -= timedelta(days=1)  # today may simply not have a contribution yet
    while counts.get(d):
        cur, d = cur + 1, d - timedelta(days=1)
    best_day = max(DAYS, key=lambda x: x[1])
    return dict(total=DATA["total"], active=active, longest=longest, current=cur, best_day=best_day)


def activity(name, ink):
    """Contribution graph in ink opacities; squares pop in from left to right."""
    first = DAYS[0][0]
    row0 = (first.weekday() + 1) % 7
    cols = (row0 + len(DAYS) + 6) // 7
    cell = W / cols
    size = cell * .78
    top = RULE_Y + 36
    nonzero = sorted(c for _, c in DAYS if c)
    cuts = [nonzero[int(len(nonzero) * q)] for q in (.25, .5, .75)] if nonzero else [1, 2, 3]
    # The last row's squares end (cell - size) short of 7 cells; GAP alone sets the space below, like every panel.
    s = Svg(name, round(top + cell * 6 + size + GAP))
    section_label(s, "04", "ACTIVITY", ink, right=f"{DATA['total']:,} IN THE LAST YEAR", at=1.0)
    for i, (d, c) in enumerate(DAYS):
        idx = row0 + i
        col, row = idx // 7, idx % 7
        level = 0 if not c else min(1 + sum(c > k for k in cuts), 4)
        opacity = (.09, .35, .55, .78, 1)[level]
        fill = ink
        s.raw(f'<rect class="pop" x="{col * cell:.1f}" y="{top + row * cell:.1f}" width="{size:.1f}" height="{size:.1f}" rx="3" '
              f'fill="{fill}" fill-opacity="{opacity}"{delay(1.3 + col * .025)}/>')
    s.write(f"Contribution graph: {DATA['total']} contributions in the last year")


def monthly(name, ink):
    st = stats()
    by = {}
    for d, c in DAYS:
        by[(d.year, d.month)] = by.get((d.year, d.month), 0) + c
    keys = sorted(by)[-12:]
    vals = [by[k] for k in keys]
    best = vals.index(max(vals))
    slot, chart_h, base = W / 12, 200, RULE_Y + 36 + 36 + 200
    h = base + 132 + GAP  # stats values sit at base + 128
    s = Svg(name, round(h))
    section_label(s, "05", "MONTH BY MONTH", ink, right="CONTRIBUTIONS", at=2.4)
    for i, (k, v) in enumerate(zip(keys, vals)):
        bh = max(6, chart_h * v / max(vals))
        x = i * slot + (slot - 56) / 2
        hot = i == best
        s.raw(f'<rect class="grow" x="{x:.1f}" y="{base - bh:.1f}" width="56" height="{bh:.1f}" rx="3" '
              f'fill="{ink}" fill-opacity="{1 if hot else .22}"{delay(2.7 + i * .06)}/>')
        s.text(x + 28, base - bh - 12, f"{v:,}", "mono", 16, ink, anchor="middle", cls="rise",
               extra=('' if hot else ' fill-opacity=".6"') + delay(3.3 + i * .06))
        s.text(x + 28, base + 30, MONTHS[k[1] - 1], "mono", 16, ink, anchor="middle", tracking=1, cls="rise",
               extra=' fill-opacity=".5"' + delay(2.9 + i * .04))
    rule(s, base + 46, ink, at=3.6)
    bd, bc = st["best_day"]
    meta = [("CURRENT STREAK", f"{st['current']} days"), ("LONGEST STREAK", f"{st['longest']} days"),
            ("ACTIVE DAYS", f"{st['active']}"), ("BUSIEST DAY", f"{bc} on {MONTHS[bd.month - 1].title()} {bd.day}")]
    for i, (k, v) in enumerate(meta):
        s.text(i * W / 4, base + 90, k, "mono", 16, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(3.7 + i * .1))
        s.text(i * W / 4, base + 128, v, "regular", 24, ink, cls="rise", extra=delay(3.8 + i * .1))
    s.write(f"Monthly contributions; best month {MONTHS[keys[best][1] - 1].title()} with {vals[best]}. "
            f"Current streak {st['current']} days, longest {st['longest']}, {st['active']} active days.")


def work(name, ink):
    """Section label for the repo cards, which the README lays out two per row beneath it."""
    s = Svg(name, RULE_Y + 30)
    section_label(s, "02", "WORK", ink, right="SELECTED REPOSITORIES", at=0)
    s.write("Work")


def wrap(text, width=540, size=22, max_lines=3):
    words, lines, cur = (text or "").encode("ascii", "ignore").decode().split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if measure(trial, "light", size) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    return lines if len(lines) <= max_lines else lines[:max_lines - 1] + [lines[max_lines - 1].rstrip(".,") + "..."]


def repo_cards(theme, ink):
    repos = DATA["repos"][:4]
    wrapped = [wrap(r["description"]) for r in repos]
    for i, r in enumerate(repos):
        # Both cards in a row share the height of the taller one, so the row lines up and the next row
        # starts GAP below the longest description rather than below a fixed box.
        row = wrapped[i - i % 2:i - i % 2 + 2]
        height = 154 + (max(len(l) for l in row) - 1) * 30 + 40
        # Each card is exactly half the page (README width 50%), so a 40px gutter is split between the two columns:
        # the left card's content ends 20px early and the right card's starts 20px in.
        s = Svg(f"repo-{i + 1}-{theme}.svg", height + 4 + GAP, width=600)
        x0, x1 = (0, 580) if i % 2 == 0 else (20, 600)
        a = .2 + i * .15
        s.text(x0, 44, f"(0{i + 1})", "mono", LABEL, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(a))
        s.text(x1, 46, "↗", "light", 30, ink, anchor="end", cls="rise", extra=delay(a))
        s.text(x0, 112, r["name"], "eiko", 46, ink, cls="rise", extra=delay(a + .1))
        lines = wrapped[i]
        for j, line in enumerate(lines):
            s.text(x0, 154 + j * 30, line, "light", 22, ink, cls="rise", extra=' fill-opacity=".75"' + delay(a + .2 + j * .05))
        lang = (r.get("primaryLanguage") or {}).get("name", "")
        if lang:  # sits a fixed step under the description, not pinned to the card's bottom
            y = 154 + (len(lines) - 1) * 30 + 40
            s.text(x0, y, lang.upper(), "mono", 16, ink, tracking=1, cls="rise", extra=' fill-opacity=".5"' + delay(a + .4))
        s.write(f"{r['name']}: {r['description']}")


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
        def contact_group(theme=theme, ink=ink):
            contact(f"contact-{theme}.svg", ink)
            for k, (num, word) in enumerate((("01", "LinkedIn"), ("02", "Email"), ("03", "GitHub"))):
                contact_link(f"contact-{word.lower()}-{theme}.svg", ink, num, word, at=5.9 + k * .2)

        # Page order, top to bottom. Keep this list in the same order as the README.
        schedule([
            lambda: header(f"header-{theme}.svg", ink),
            lambda: about(f"about-{theme}.svg", ink),
            lambda: (work(f"work-{theme}.svg", ink), repo_cards(theme, ink)),
            lambda: toolkit(f"toolkit-{theme}.svg", ink),
            lambda: activity(f"activity-{theme}.svg", ink),
            lambda: monthly(f"monthly-{theme}.svg", ink),
            lambda: portfolio(f"portfolio-{theme}.svg", ink),
            contact_group,
        ])
    bust_readme_cache()
