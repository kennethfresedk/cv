#!/usr/bin/env python3
"""Build the CV website and PDF from the Markdown content in content/."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"


def md(text):
    return markdown.markdown(text.strip())


def read_markdown(path):
    """Return (front matter dict, body text) for a Markdown file."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        _, front, text = text.split("---\n", 2)
        meta = yaml.safe_load(front) or {}
    return meta, text


def inline(text):
    return md(text)[3:-4]  # strip the wrapping <p>


def plain_bullets(path):
    """Return the items of a Markdown bullet list as plain text."""
    _, body = read_markdown(path)
    return [line[2:].strip() for line in body.splitlines() if line.startswith("- ")]


def bullets(path):
    """Return the items of a Markdown bullet list as inline HTML strings."""
    return [inline(item) for item in plain_bullets(path)]


def skills(path):
    """Parse 'Group (item, item)' lines into {name, items}."""
    result = []
    for line in plain_bullets(path):
        m = re.fullmatch(r"(.+?) \((.+)\)", line)
        if not m:
            sys.exit(f"{path.name}: expected 'Group (item, item)', got '{line}'")
        result.append({"name": m[1], "entries": [i.strip() for i in m[2].split(",")]})
    return result


def certifications(path):
    """Group 'Issuer: Name (year)' lines by issuer."""
    groups = {}
    for line in plain_bullets(path):
        issuer, _, name = line.partition(": ")
        groups.setdefault(issuer + ":", []).append(name)
    return [{"issuer": k, "names": v} for k, v in groups.items()]


def load_cv():
    config = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
    summary_meta, summary = read_markdown(CONTENT / "summary.md")
    education, _ = read_markdown(CONTENT / "education.md")

    experience = []
    for path in sorted((CONTENT / "experience").glob("*.md")):
        meta, _ = read_markdown(path)
        for key in ("company", "role", "period", "order"):
            if key not in meta:
                sys.exit(f"{path.name}: missing '{key}' in front matter")
        web = bullets(path)
        pdf = [inline(b) for b in meta.pop("pdf_bullets", [])] or web
        experience.append({**meta, "bullets": web, "pdf_bullets": pdf})
    experience.sort(key=lambda e: e["order"])

    projects = []
    for path in sorted((CONTENT / "projects").glob("*.md")):
        meta, body = read_markdown(path)
        projects.append({**meta, "description": md(body)})
    projects.sort(key=lambda p: p["order"])

    cv = {
        **config,
        "summary": md(summary),
        "pdf_summary": summary_meta.get("pdf") or summary.strip(),
        "skills": skills(CONTENT / "skills.md"),
        "projects": projects,
        "experience": experience,
        "education": education,
        "certifications": certifications(CONTENT / "certifications.md"),
    }
    for key in ("name", "contact", "summary", "skills", "experience", "education", "certifications"):
        if not cv.get(key):
            sys.exit(f"Missing required content: {key}")
    return cv


def render(env, template, out, cv):
    out.write_text(env.get_template(template).render(cv=cv), encoding="utf-8")


def find_chrome():
    for name in (os.environ.get("CHROME_PATH"), "google-chrome", "chromium", "chromium-browser"):
        if name and shutil.which(name):
            return shutil.which(name)
    sys.exit("Chrome/Chromium not found; set CHROME_PATH or use --no-pdf")


def build_pdf(html_path, pdf_path):
    subprocess.run(
        [
            find_chrome(), "--headless", "--no-sandbox", "--disable-gpu",
            "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", html_path.as_uri(),
        ],
        check=True,
        capture_output=True,
    )
    pages = len(re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes()))
    if pages != 1:
        sys.exit(f"cv.pdf is {pages} pages; the standard CV must fit on one A4 page")


def main():
    cv = load_cv()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()

    shutil.copy(ASSETS / cv["photo"], DIST / cv["photo"])
    shutil.copy(ROOT / "CNAME", DIST / "CNAME")
    shutil.copy(TEMPLATES / "pdf" / "cv.css", DIST / "print.css")
    shutil.copy(TEMPLATES / "website" / "site.css", DIST / "site.css")

    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html", "j2"]),
    )
    render(env, "website/index.html.j2", DIST / "index.html", cv)

    if "--no-pdf" not in sys.argv:
        build_pdf(DIST / "index.html", DIST / "cv.pdf")  # prints the site via print.css
    print("Built", ", ".join(sorted(p.name for p in DIST.iterdir())))


if __name__ == "__main__":
    main()
