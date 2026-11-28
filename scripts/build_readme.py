"""Writes README.md from the generated cards. Run after build_assets.py (the workflow does both)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
repos = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))["repos"][:4]


def pic(name, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/{name}-light.svg">'
            f'<img src="./assets/{name}-light.svg" alt="{alt}" width="{width}"></picture>')


def link(url, inner):
    return f'<a href="{url}">{inner}</a>'


out = [
    pic("header", "ADARSH'26 - frontend developer, B.Tech CS & IT '28"),
    pic("activity", "GitHub contribution graph for the last year"),
    pic("monthly", "Contributions per month, with streaks and busiest day"),
    "".join(link(u, f'<img src="./assets/tile-{n}.svg" alt="{a}" width="32.5%">') for n, a, u in (
        ("build", "Build", "https://github.com/adarzhpathade?tab=repositories"),
        ("motion", "Motion", "https://adrz-26.vercel.app"),
        ("learn", "Learn", "https://github.com/adarzhpathade"))),
    "".join(link(r["url"], pic(f"repo-{i + 1}", r["name"], "49%")) for i, r in enumerate(repos)),
    pic("about", "About: I build interfaces that feel alive - responsive, accessible and quietly animated."),
    pic("toolkit", "Toolkit: Java, JavaScript, TypeScript, HTML, CSS, React, Next.js, Tailwind CSS, GSAP, Framer Motion, Three.js, Node.js, Express, PostgreSQL, MongoDB, Drizzle ORM, Supabase, Git, GitHub, VS Code, Figma, Postman, Vercel."),
    link("https://adrz-26.vercel.app", pic("portfolio", "Visit my portfolio - adrz-26.vercel.app")),
    pic("contact", "Contact"),
    "".join(link(u, pic(f"contact-{n}", a, "32.5%")) for n, a, u in (
        ("linkedin", "LinkedIn", "https://www.linkedin.com/in/adarzhpathade/"),
        ("email", "Email", "mailto:adarzhpathade@gmail.com"),
        ("github", "GitHub", "https://github.com/adarzhpathade?tab=repositories"))),
]
(ROOT / "README.md").write_text("\n\n".join(out) + "\n", encoding="utf-8")
print("README.md written")
