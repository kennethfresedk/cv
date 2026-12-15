# CV

Markdown is the single source of truth for [cv.kennethfrese.dk](https://cv.kennethfrese.dk) and `cv.pdf`.

- `config.yml` – name, title, tagline, contact details, PDF "stack" strip
- `content/` – summary, skills, experience (one file per job, ordered by `order`), education, certifications, projects.; the website and the PDF show the same content
- `templates/website/` – Jinja2 template for the site; `templates/pdf/` – A4 layout that flows onto as many pages as needed
- `scripts/build.py` – builds `dist/`

```sh
pip install -r requirements.txt
python scripts/build.py            # needs Chrome/Chromium (CHROME_PATH to override)
python scripts/build.py --no-pdf   # website only
```

GitHub Actions publishes `dist/` to GitHub Pages on push to `main`; pull requests upload it as a `cv-preview` artifact.
Pages must be set to **Source: GitHub Actions** in the repository settings.
