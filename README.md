# philippheider93.github.io

Personal site of Philipp Heider: engineering notes on software and AI systems in production.

A static site, built by one Python script that uses only the standard library. There is no npm, no framework and
nothing to update. GitHub Pages serves the folder `docs/`.

```
src/posts/*.md        the posts (front matter + a Markdown subset, see tools/build.py)
src/pages/*.html      the bodies of the home page and the About page
src/figures/*.svg     the post figures (drawn by tools/figures.py; do not edit by hand)
src/assets/           CSS, two small scripts, fonts, certificates
tools/build.py        builds docs/ from src/ (deletes and rewrites docs/ each time)
tools/figures.py      draws the figures
tools/ste_check.py    checks the posts against the mechanical rules of ASD-STE100
tools/leak_check.py   refuses a build that names what the site must never publish
docs/                 the built site: never edit it by hand
```

The writing guide and the term list of the leak check are kept outside this public repository, in
`../PhilippHeider93-site-private/`.

## Build and preview

```bash
python3 tools/figures.py        # only after a change to the figures
python3 tools/build.py
python3 tools/ste_check.py      # 0 errors required
python3 tools/leak_check.py     # "clean" required (needs the private term list)
cd docs && python3 -m http.server 8000   # then open http://localhost:8000
```

Commit `src/`, `tools/` and the rebuilt `docs/` together.

## Publish

GitHub Pages: branch `main`, folder `/docs` (Settings → Pages). A push to `main` publishes at once.

## Crawlers and AI systems

The site asks every crawler, search engine and AI system to stay away:

- `robots.txt` refuses all crawlers, names the known AI crawlers one by one and sets
  `Content-Signal: search=no, ai-input=no, ai-train=no`
- every page carries `noindex, nofollow, noarchive, nosnippet, noimageindex, noai, noimageai`
- a TDM reservation (EU text-and-data-mining opt-out): a meta tag on every page and `/.well-known/tdmrep.json`
- `ai.txt`, no sitemap, no feed, no Open Graph data

**This is a request, not a lock.** GitHub Pages cannot refuse a request: it sends no custom headers and runs no
code. Well-behaved crawlers follow these signals; others ignore them. The repository is also public, so its
content is readable on github.com. Real blocking needs a host that can refuse requests, for example Cloudflare
Pages with a small middleware.

`Disallow: /` stops crawling, so a search engine never reads the `noindex` tag. If another site links to a page,
a search engine can still list the bare address, without any text from the page.

## Fonts

- Inter (SIL Open Font License 1.1): licence in `src/assets/fonts/Inter-OFL.txt`. Not General Sans, the
  Simplura website's face: its licence forbids redistribution from public servers, and this repository is public.
- JetBrains Mono (SIL Open Font License 1.1): licence in `src/assets/fonts/JetBrainsMono-OFL.txt`.
