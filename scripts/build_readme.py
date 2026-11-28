"""Writes README.md from the generated cards. Run after build_assets.py (the workflow does both)."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
repos = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))["repos"][:4]


def pic(name, alt, width="100%"):
    """Both theme variants, tagged so GitHub's own stylesheet shows the one matching the viewer's GitHub theme.

    <picture> + prefers-color-scheme follows the OS/browser setting and relies on GitHub's script to remap it
    to the GitHub theme; that script misses on in-app navigation, so a dark GitHub theme on a light OS showed
    the light images. The #gh-*-mode-only fragments are handled by plain CSS and always match the GitHub theme.
    """
    return (f'<img src="./assets/{name}-dark.svg#gh-dark-mode-only" alt="{alt}" width="{width}">'
            f'<img src="./assets/{name}-light.svg#gh-light-mode-only" alt="{alt}" width="{width}">')


def link(url, inner):
    return f'<a href="{url}">{inner}</a>'


out = [
    pic("header", "ADARSH'26 - frontend developer, B.Tech CS & IT '28"),
    pic("about", "About: I build interfaces that feel alive - responsive, accessible and quietly animated."),
    pic("work", "Work"),
    "".join(link(r["url"], pic(f"repo-{i + 1}", r["name"], "50%")) for i, r in enumerate(repos)),
    pic("toolkit","Toolkit: Java, JavaScript, TypeScript, HTML, CSS, React, Next.js, Tailwind CSS, GSAP, Framer Motion, Three.js, Node.js, Express, PostgreSQL, MongoDB, Drizzle ORM, Supabase, Git, GitHub, VS Code, Figma, Postman, Vercel."),
    pic("activity", "GitHub contribution graph for the last year"),
    pic("monthly", "Contributions per month, with streaks and busiest day"),
    link("https://adrz-26.vercel.app", pic("portfolio", "Visit my portfolio - adrz-26.vercel.app")),
    pic("contact", "Contact"),
    "".join(link(u, pic(f"contact-{n}", a, "32.5%")) for n, a, u in (
        ("linkedin", "LinkedIn", "https://www.linkedin.com/in/adarzhpathade/"),
        ("email", "Email", "mailto:adarzhpathade@gmail.com"),
        ("github", "GitHub", "https://github.com/adarzhpathade?tab=repositories"))),
]
text = "\n\n".join(out) + "\n"
# GitHub caches images by URL, so stamp every asset link with a hash of its content.
for svg in (ROOT / "assets").glob("*.svg"):
    digest = hashlib.sha1(svg.read_bytes()).hexdigest()[:8]
    text = text.replace(f"assets/{svg.name}", f"assets/{svg.name}?v={digest}")
(ROOT / "README.md").write_text(text, encoding="utf-8")
print("README.md written")
