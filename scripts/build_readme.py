"""Writes README.md from the continuous 35mm monochrome page assets.

Run after scripts/build_page.py (the daily GitHub Action does both).
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPOS = [
    {"name": "tween", "url": "https://github.com/adarzhpathade/tween"},
    {"name": "nook-releases", "url": "https://github.com/adarzhpathade/nook-releases"},
    {"name": "LazyLayout", "url": "https://github.com/NetPranav/LazyLayout"},
    {"name": "adrz-portfolio", "url": "https://github.com/adarzhpathade/adrz-portfolio"},
]
data_path = ROOT / "data" / "contributions.json"
if data_path.exists():
    repos = json.loads(data_path.read_text(encoding="utf-8")).get("repos", DEFAULT_REPOS)[:4]
else:
    repos = DEFAULT_REPOS

LINKS = [
    (1, "Portfolio - adarzh.tech", "https://adarzh.tech"),
    (2, "LinkedIn", "https://www.linkedin.com/in/adarzhpathade/"),
    (3, "Email", "mailto:adarzhpathade@gmail.com"),
    (4, "GitHub", "https://github.com/adarzhpathade?tab=repositories"),
]


def pic(name: str, alt: str, width: str = "100%") -> str:
    """GitHub's documented theme switch: one <picture>, so only one variant renders."""
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg">'
        f'<source media="(prefers-color-scheme: light)" srcset="./assets/{name}-light.svg">'
        f'<img src="./assets/{name}-light.svg" alt="{alt}" width="{width}" align="top"></picture>'
    )


def link(url: str, inner: str) -> str:
    return f'<a href="{url}">{inner}</a>'


rows = [
    pic("page-top", "adarsh pathade - diving deep into design &amp; tech. Bio, tech stack, and selected work."),
    "".join(link(r["url"], pic(f"proj-{i + 1}", r["name"], "50%")) for i, r in enumerate(repos[:2])),
    "".join(link(r["url"], pic(f"proj-{i + 3}", r["name"], "50%")) for i, r in enumerate(repos[2:4])),
    pic("page-bottom", "A year in orbit - GitHub contributions and contact"),
    "".join(link(u, pic(f"link-{lid}", alt, "25%")) for lid, alt, u in LINKS),
]

text = '<p align="center">\n' + "<br>\n".join(rows) + "\n</p>\n"

# GitHub caches images by URL, so stamp every asset link with a hash of its content.
for svg in (ROOT / "assets").glob("*.svg"):
    digest = hashlib.sha1(svg.read_bytes()).hexdigest()[:8]
    text = text.replace(f"assets/{svg.name}", f"assets/{svg.name}?v={digest}")

(ROOT / "README.md").write_text(text, encoding="utf-8")
print("README.md written")
