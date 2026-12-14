#!/usr/bin/env python3
"""Build the website from src/ into docs/ (GitHub Pages serves main /docs).

Standard library only. Run from anywhere:  python3 tools/build.py

- src/posts/*.md      one file per post: a front-matter block, then Markdown (the subset below)
- src/pages/*.html    page bodies (home intro, about); the build adds the frame
- src/assets/         fonts, certificates, CSS and JS; copied as they are
- docs/               the finished site. The build deletes and rewrites it each time: never edit it by hand.

Markdown subset: ## / ### headings, paragraphs, - lists, 1. lists, ``` code fences (ts is highlighted),
> **Note:** / > **Caution:** callouts, | tables |, `code`, **bold**, *italic*, [links](url).
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
OUT = ROOT / 'docs'

SITE_NAME = 'Philipp Heider'
SITE_TAGLINE = 'Engineering notes on software and AI systems in production'
# Every page asks search engines and AI systems to stay away. Honest crawlers follow it; nothing enforces it
# on GitHub Pages (README, «Crawlers»).
ROBOTS_META = 'noindex, nofollow, noarchive, nosnippet, noimageindex, noai, noimageai'
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; "
       "connect-src 'none'; base-uri 'none'; form-action 'none'")

# Crawlers named one by one in robots.txt. `User-agent: *` already says no to every crawler; a named group
# repeats it for crawlers that only read their own group. List: the ai-robots-txt project (checked 2026-12-14)
# plus the search engines this site also refuses.
NAMED_CRAWLERS = [
    'GPTBot', 'ChatGPT-User', 'ChatGPT Agent', 'OAI-SearchBot', 'OAI-AdsBot', 'Operator',
    'ClaudeBot', 'Claude-User', 'Claude-SearchBot', 'Claude-Web', 'anthropic-ai',
    'Google-Extended', 'GoogleOther', 'GoogleOther-Image', 'Google-CloudVertexBot', 'Google-NotebookLM', 'Gemini-Deep-Research',
    'Applebot-Extended', 'Amazonbot', 'meta-externalagent', 'meta-externalfetcher', 'FacebookBot',
    'PerplexityBot', 'Perplexity-User', 'CCBot', 'Bytespider', 'cohere-ai', 'cohere-training-data-crawler',
    'MistralAI-User', 'MistralAI-Index', 'MistralAI-Training', 'DeepSeekBot', 'GrokBot', 'xAI-Grok',
    'DuckAssistBot', 'Diffbot', 'YouBot', 'AI2Bot', 'Ai2Bot-Dolma', 'PetalBot', 'Timpibot', 'ImagesiftBot',
    'img2dataset', 'omgili', 'omgilibot', 'Webzio-Extended', 'ICC-Crawler', 'PanguBot', 'Kangaroo Bot',
    'TikTokSpider', 'QwenBot', 'FirecrawlAgent', 'Crawl4AI', 'TavilyBot', 'ExaBot', 'Scrapy',
    'Googlebot', 'Bingbot', 'Applebot', 'DuckDuckBot', 'YandexBot', 'Baiduspider', 'Slurp', 'ia_archiver',
]

NUMBER_WORDS = {3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight', 9: 'Nine', 10: 'Ten',
                11: 'Eleven', 12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen', 16: 'Sixteen',
                17: 'Seventeen', 18: 'Eighteen', 19: 'Nineteen', 20: 'Twenty'}

# Posts that were merged into another post. The old address keeps working: it forwards to the new one.
REDIRECTS = {
    'audit-trail-reads': 'erasure-and-audit-trail',
    'reasoning-effort': 'ai-safeguard-fails-loud',
    'prompt-caching': 'operating-llm-calls',
    'rate-limits-and-retries': 'operating-llm-calls',
}

# The home page lists the posts in these groups, in this order; ranks run on across the groups.
GROUPS = {
    'trust': 'Trustworthy AI output',
    'build': 'How I build with AI agents',
    'compliance': 'Compliance in regulated software',
    'production': 'Running AI in production',
}

AREA_LABELS = {
    'ai': 'AI reliability', 'evals': 'Evaluation', 'honesty': 'Data honesty', 'numbers': 'Text processing',
    'architecture': 'Architecture', 'operations': 'Operations', 'security': 'Security',
    'models': 'Model behaviour', 'cost': 'Cost', 'compliance': 'Compliance',
    'factory': 'Engineering process', 'testing': 'Testing', 'delivery': 'CI/CD', 'harness': 'Harness engineering',
}


# ── Markdown subset ──────────────────────────────────────────────────────────

def slugify(text: str) -> str:
    text = re.sub(r'<[^>]+>|[`*]', '', text).lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')


def typographic(text: str) -> str:
    """Curly quotes and apostrophes in prose (never in code: callers pass prose only)."""
    text = re.sub(r'"([^"]+)"', '“\\1”', text)
    return text.replace("'", '’')


def inline(text: str) -> str:
    """Inline Markdown to HTML. Code spans are cut out first, so nothing inside them is touched."""
    parts = re.split(r'(`[^`]+`)', text)
    out = []
    for part in parts:
        if part.startswith('`') and part.endswith('`') and len(part) > 1:
            out.append(f'<code>{html.escape(part[1:-1], quote=False)}</code>')
            continue
        s = typographic(html.escape(part, quote=False))
        s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: link(m.group(1), m.group(2)), s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
        out.append(s)
    return ''.join(out)


def link(label: str, href: str) -> str:
    href = href.replace('’', "'")
    external = href.startswith('http')
    attrs = ' rel="noopener noreferrer"' if external else ''
    return f'<a href="{html.escape(href)}"{attrs}>{label}</a>'


TS_KEYWORDS = set('''as async await break case catch class const continue default delete do else enum export extends
false finally for from function if implements import in instanceof interface let new null of private protected public
readonly return static super switch this throw true try type typeof undefined var void while yield'''.split())
TS_TYPES = set('string number boolean bigint unknown never any Promise Array Record Readonly Error'.split())
TS_TOKEN = re.compile(r'''
    (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<string>'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`)
  | (?P<number>\b\d[\d_]*(?:\.\d+)?n?\b)
  | (?P<word>[A-Za-z_$][\w$]*)
''', re.S | re.X)


def highlight_ts(code: str) -> str:
    out, pos = [], 0
    for m in TS_TOKEN.finditer(code):
        out.append(html.escape(code[pos:m.start()], quote=False))
        tok = html.escape(m.group(0), quote=False)
        kind = m.lastgroup
        if kind == 'word':
            word = m.group(0)
            after = code[m.end():m.end() + 1]
            if word in TS_KEYWORDS:
                kind = 'kw'
            elif word in TS_TYPES or word[:1].isupper():
                kind = 'type'
            elif after == '(':
                kind = 'fn'
            else:
                kind = None
        out.append(f'<span class="t-{kind}">{tok}</span>' if kind else tok)
        pos = m.end()
    out.append(html.escape(code[pos:], quote=False))
    return ''.join(out)


def code_block(code: str, lang: str) -> str:
    body = highlight_ts(code) if lang in ('ts', 'typescript') else html.escape(code, quote=False)
    label = {'ts': 'TypeScript', 'typescript': 'TypeScript'}.get(lang, lang)
    head = f'<span class="code-lang">{html.escape(label)}</span>' if label else '<span></span>'
    return (f'<figure class="code"><div class="code-head">{head}'
            f'<button class="code-copy" type="button" hidden>Copy</button></div>'
            f'<pre><code>{body}</code></pre></figure>')


def table(rows: list[str]) -> str:
    cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    if len(cells) >= 2 and all(re.fullmatch(r':?-{3,}:?', c) for c in cells[1]):
        head, body = cells[0], cells[2:]
    else:
        head, body = None, cells
    out = ['<div class="table-wrap"><table>']
    if head:
        out.append('<thead><tr>' + ''.join(f'<th scope="col">{inline(c)}</th>' for c in head) + '</tr></thead>')
    out.append('<tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body) + '</tbody>')
    out.append('</table></div>')
    return ''.join(out)


BLOCK_START = re.compile(r'^(```|#{2,4} |> |\||- |\d+\. |!figure\[|!anatomy\[)')

# Interactive isometric figures (built with the MIT-licensed Anatomy kit) used by the page being built.
ANATOMY_USED: list[str] = []


def anatomy(fig_id: str) -> str:
    """Insert a built figure card and publish its script and CSS as same-origin files (the CSP allows no inline code)."""
    folder = SRC / 'anatomy' / fig_id
    for need in ('card.html', 'live.js'):
        if not (folder / need).exists():
            raise SystemExit(f'anatomy {fig_id}: no file src/anatomy/{fig_id}/{need}')
    card = (folder / 'card.html').read_text(encoding='utf-8').strip()
    if re.search(r'<script|<style|\sstyle="|\son[a-z]+="', card):
        raise SystemExit(f'anatomy {fig_id}: card.html holds inline script or style, which the CSP blocks')
    (OUT / 'assets' / 'anatomy').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(folder / 'live.js', OUT / 'assets' / 'anatomy' / f'{fig_id}.js')
    if (folder / 'extra.css').exists():
        shutil.copyfile(folder / 'extra.css', OUT / 'assets' / 'anatomy' / f'{fig_id}.css')
    ANATOMY_USED.append(fig_id)
    return card


def anatomy_head() -> str:
    if not ANATOMY_USED:
        return ''
    out = [f'<link rel="stylesheet" href="/assets/iso.css?v={asset_version("iso.css")}">']
    for fig_id in ANATOMY_USED:
        folder = SRC / 'anatomy' / fig_id
        if (folder / 'extra.css').exists():
            v = hashlib.sha256((folder / 'extra.css').read_bytes()).hexdigest()[:10]
            out.append(f'<link rel="stylesheet" href="/assets/anatomy/{fig_id}.css?v={v}">')
        v = hashlib.sha256((folder / 'live.js').read_bytes()).hexdigest()[:10]
        out.append(f'<script src="/assets/anatomy/{fig_id}.js?v={v}" defer></script>')
    return '\n'.join(out) + '\n'


def figure(fig_id: str, caption: str, number: int) -> str:
    """A figure as an editorial graphic: the !figure line holds 'Title | Subtitle | Note'; title and subtitle are required."""
    path = SRC / 'figures' / f'{fig_id}.svg'
    if not path.exists():
        raise SystemExit(f'figure {fig_id}: no file src/figures/{fig_id}.svg')
    svg = path.read_text(encoding='utf-8').strip()
    parts = [p.strip() for p in caption.split(' | ')]
    if len(parts) not in (2, 3) or not all(parts):
        raise SystemExit(f'figure {fig_id}: write the caption as "Title | Subtitle" or "Title | Subtitle | Note"')
    title, sub = parts[0], parts[1]
    note = f'<p class="fig-note">{inline(parts[2])}</p>' if len(parts) == 3 else ''
    narrow_path = SRC / 'figures' / f'{fig_id}-narrow.svg'
    if not narrow_path.exists():
        raise SystemExit(f'figure {fig_id}: no phone layout src/figures/{fig_id}-narrow.svg (draw one in tools/figures.py)')
    body = (f'<div class="fig-body fig-body--wide">{svg}</div>'
            f'<div class="fig-body fig-body--narrow">{narrow_path.read_text(encoding="utf-8").strip()}</div>')
    return (f'<figure class="fig" id="figure-{number}"><figcaption class="fig-head"><span class="fig-title">{inline(title)}</span>'
            f'<span class="fig-sub">{inline(sub)}</span></figcaption>{body}{note}</figure>')


def markdown(md: str) -> tuple[str, list[tuple[str, str]]]:
    """Markdown subset → (HTML, [(id, heading text) of each ## heading])."""
    lines = md.strip('\n').split('\n')
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    figures = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        am = re.match(r'^!anatomy\[([a-z0-9-]+)\]\s*$', line)
        if am:
            out.append(anatomy(am.group(1)))
            i += 1
            continue
        fm = re.match(r'^!figure\[([a-z0-9-]+)\]\s+(.+)$', line)
        if fm:
            figures += 1
            out.append(figure(fm.group(1), fm.group(2), figures))
            i += 1
            continue
        if line.startswith('```'):
            lang = line[3:].strip()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append(code_block('\n'.join(buf), lang))
            continue
        m = re.match(r'^(#{2,4}) (.+)$', line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            hid = slugify(text)
            if level == 2:
                toc.append((hid, text))
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>')
            i += 1
            continue
        if line.startswith('> '):
            buf = []
            while i < len(lines) and lines[i].startswith('>'):
                buf.append(lines[i][1:].strip())
                i += 1
            text = ' '.join(buf)
            cm = re.match(r'^\*\*(Note|Caution):\*\*\s*(.*)$', text)
            kind, label = ('note', 'Note') if not cm else (cm.group(1).lower(), cm.group(1))
            text = cm.group(2) if cm else text
            out.append(f'<aside class="callout callout--{kind}"><p><strong>{label}:</strong> {inline(text)}</p></aside>')
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i])
                i += 1
            out.append(table(rows))
            continue
        lm = re.match(r'^(- |\d+\. )', line)
        if lm:
            ordered = lm.group(1) != '- '
            items = []
            while i < len(lines) and re.match(r'^(- |\d+\. )', lines[i]) and (lines[i][0].isdigit() == ordered):
                item = re.sub(r'^(- |\d+\. )', '', lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith('   ') and lines[i].strip():
                    item += ' ' + lines[i].strip()
                    i += 1
                items.append(item)
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(t)}</li>' for t in items) + f'</{tag}>')
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not BLOCK_START.match(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append(f'<p>{inline(" ".join(buf))}</p>')
    return '\n'.join(out), toc


def prose_words(md: str) -> int:
    """Words a reader reads: code fences and table rows excluded."""
    text = re.sub(r'```.*?```', ' ', md, flags=re.S)
    text = '\n'.join(l for l in text.split('\n') if not l.startswith('|'))
    return len(re.findall(r"[A-Za-z0-9][\w'’.-]*", text))


# ── posts ────────────────────────────────────────────────────────────────────

def read_post(path: pathlib.Path) -> dict:
    raw = path.read_text(encoding='utf-8')
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', raw, re.S)
    if not m:
        raise SystemExit(f'{path.name}: no front matter')
    meta = {}
    for line in m.group(1).split('\n'):
        key, _, value = line.partition(':')
        meta[key.strip()] = value.strip()
    for key in ('title', 'rank', 'area', 'group', 'summary', 'date'):
        if not meta.get(key):
            raise SystemExit(f'{path.name}: front matter needs {key}')
    if meta['area'] not in AREA_LABELS:
        raise SystemExit(f'{path.name}: unknown area {meta["area"]}')
    if meta['group'] not in GROUPS:
        raise SystemExit(f'{path.name}: unknown group {meta["group"]}')
    prefix = re.match(r'^(\d+)-', path.stem)
    if prefix and int(prefix.group(1)) != int(meta['rank']):
        raise SystemExit(f'{path.name}: the file number must equal the rank ({meta["rank"]}), so the folder lists the posts in site order')
    body_html, toc = markdown(m.group(2))
    takeaways = [t.strip() for t in meta.get('takeaways', '').split(' | ') if t.strip()]
    if not 3 <= len(takeaways) <= 4:
        raise SystemExit(f'{path.name}: needs 3 or 4 takeaways, got {len(takeaways)}')
    return {
        **meta,
        'takeaways': takeaways,
        'related': [r.strip() for r in meta.get('related', '').split(',') if r.strip()],
        'rank': int(meta['rank']),
        'slug': path.stem.split('-', 1)[1] if re.match(r'^\d+-', path.stem) else path.stem,
        'html': body_html,
        'toc': toc,
        'minutes': max(1, math.ceil(prose_words(m.group(2)) / 200)),
    }


# ── frame ────────────────────────────────────────────────────────────────────

def asset_version(name: str) -> str:
    return hashlib.sha256((SRC / 'assets' / name).read_bytes()).hexdigest()[:10]


ICON_MOON = '<svg class="i-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>'
ICON_SUN = ('<svg class="i-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
            '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')


def page(title: str, description: str, body: str, current: str = '', head_extra: str = '', body_class: str = '') -> str:
    v_css, v_theme, v_site = asset_version('site.css'), asset_version('theme.js'), asset_version('site.js')
    body_attr = f' class="{body_class}"' if body_class else ''
    full_title = SITE_NAME if title == SITE_NAME else f'{title} · {SITE_NAME}'

    def nav(href: str, label: str, key: str) -> str:
        cur = ' aria-current="page"' if key == current else ''
        return f'<a class="nav-link" href="{href}"{cur}>{label}</a>'

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="robots" content="{ROBOTS_META}">
<meta name="googlebot" content="{ROBOTS_META}">
<meta name="bingbot" content="{ROBOTS_META}">
<meta name="tdm-reservation" content="1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/Inter-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/Inter-Medium.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={v_css}">
<script src="/assets/theme.js?v={v_theme}"></script>
<script src="/assets/site.js?v={v_site}" defer></script>
{head_extra}</head>
<body{body_attr}>
<a class="skip" href="#main">Skip to content</a>
<header class="header"><div class="wrap header-row">
  <a class="logo" href="/"><span class="logo-mark" aria-hidden="true">PH</span><span class="logo-word">{SITE_NAME}</span></a>
  <nav class="nav" aria-label="Main">{nav('/#posts', 'Posts', 'posts')}{nav('/about/', 'About', 'about')}</nav>
  <button class="theme-btn" type="button" data-theme-toggle aria-label="Use the dark theme">{ICON_MOON}{ICON_SUN}</button>
</div></header>
<main id="main">
{body}
</main>
<footer class="footer"><div class="wrap footer-grid">
  <div>
    <p class="footer-name">{SITE_NAME}</p>
    <p class="footer-note">{SITE_TAGLINE}.</p>
  </div>
  <nav class="footer-links" aria-label="Footer">
    <a href="/#posts">Posts</a><a href="/about/">About</a>
    <a href="https://www.linkedin.com/in/philipp-heider/" rel="noopener noreferrer">LinkedIn</a>
  </nav>
  <p class="footer-small">© 2026 {SITE_NAME}. No cookies, no tracking, no requests to other servers.</p>
</div></footer>
</body>
</html>
'''


def post_row(p: dict) -> str:
    return f'''<li class="post-row"><a href="/posts/{p['slug']}/">
  <span class="post-num">{p['rank']:02d}</span>
  <span class="post-main">
    <span class="post-area">{AREA_LABELS[p['area']]}</span>
    <span class="post-title">{inline(p['title'])}</span>
    <span class="post-sum">{inline(p['summary'])}</span>
  </span>
  <span class="post-time">{p['minutes']} min</span>
</a></li>'''


def post_group(key: str, posts: list[dict]) -> str:
    rows = '\n'.join(post_row(p) for p in posts)
    return f'''<section class="post-group" aria-labelledby="group-{key}">
  <h3 class="group-head" id="group-{key}">{html.escape(GROUPS[key])}</h3>
  <ol class="posts" start="{posts[0]['rank']}">
{rows}
  </ol>
</section>'''


def post_page(p: dict, by_slug: dict, total: int) -> str:
    takeaways = ''.join(f'<li>{inline(t)}</li>' for t in p['takeaways'])
    related = []
    for slug in p['related']:
        r = by_slug.get(slug)
        if r is None:
            raise SystemExit(f'{p["slug"]}: related post {slug} does not exist')
        related.append(f'<li><a href="/posts/{r["slug"]}/"><span class="rn-meta">{r["rank"]:02d} · {AREA_LABELS[r["area"]]}</span>'
                       f'<span class="rn-title">{inline(r["title"])}</span></a></li>')
    read_next = (f'<nav class="read-next" aria-label="Read next"><h2>Read next</h2><ul>{"".join(related)}</ul></nav>'
                 if related else '<div class="read-next"></div>')
    return f'''<article class="post">
  <header class="post-head"><div class="wrap narrow">
    <a class="back" href="/#posts">All posts</a>
    <p class="eyebrow"><span>{p['rank']:02d} / {total:02d}</span><span>{AREA_LABELS[p['area']]}</span></p>
    <h1>{inline(p['title'])}</h1>
    <p class="lead">{inline(p['summary'])}</p>
    <p class="byline"><strong>{SITE_NAME}</strong><time datetime="{p['date']}">{p['date']}</time><span>{p['minutes']} min read</span></p>
    <section class="takeaways" aria-label="Key takeaways"><h2>Key takeaways</h2><ul>{takeaways}</ul></section>
  </div></header>
  <div class="wrap narrow">
    <div class="prose">
{p['html']}
    </div>
    <aside class="author">
      <p><strong>{SITE_NAME}</strong> is an engineer who understands complex problems and finds solutions to them, with software and AI.
      <a href="/about/">More about me</a>.</p>
    </aside>
    {read_next}
  </div>
</article>'''


FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0f5d5e"/>'
           '<text x="32" y="42" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-weight="600" '
           'font-size="28" fill="#ffffff" letter-spacing="-1">PH</text></svg>')


# ── crawler files ────────────────────────────────────────────────────────────

def robots_txt() -> str:
    head = ('# This site asks every crawler, search engine and AI system to stay out:\n'
            '# no search, no AI input, no AI training. This is a request; nothing on GitHub Pages enforces it.\n\n'
            'User-agent: *\nDisallow: /\nContent-Signal: search=no, ai-input=no, ai-train=no\n\n')
    return head + ''.join(f'User-agent: {b}\n' for b in NAMED_CRAWLERS) + 'Disallow: /\n'


AI_TXT = ('# Spawning ai.txt: no use of this site\'s text, images or code for AI training or AI input.\n'
          'User-Agent: *\nDisallow: /\nDisallow: *\n')
TDMREP = json.dumps([{'location': '/*', 'tdm-reservation': 1}], indent=2) + '\n'


# ── build ────────────────────────────────────────────────────────────────────

def write(rel: str, text: str) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def main() -> None:
    posts = sorted((read_post(p) for p in (SRC / 'posts').glob('*.md')), key=lambda p: p['rank'])
    ranks = [p['rank'] for p in posts]
    if ranks != list(range(1, len(posts) + 1)):
        raise SystemExit(f'post ranks must be 1..{len(posts)} without gaps, got {ranks}')
    in_rank_order = [p['group'] for p in posts]
    in_group_order = sorted(in_rank_order, key=list(GROUPS).index)
    if in_rank_order != in_group_order:
        raise SystemExit('ranks must follow the order of GROUPS: each group numbered together, groups in order')

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / 'assets', OUT / 'assets')
    write('.nojekyll', '')
    write('favicon.svg', FAVICON + '\n')
    write('robots.txt', robots_txt())
    write('ai.txt', AI_TXT)
    write('.well-known/tdmrep.json', TDMREP)

    rows = '\n'.join(post_group(key, [p for p in posts if p['group'] == key]) for key in GROUPS if any(p['group'] == key for p in posts))
    home = (SRC / 'pages' / 'home.html').read_text(encoding='utf-8').replace('{{POSTS}}', rows).replace('{{PORTRAIT}}', '\n'.join((SRC / 'pages' / f'portrait-{m}.svg').read_text(encoding='utf-8').strip() for m in ('light', 'dark'))).replace('{{COUNT_WORD}}', NUMBER_WORDS.get(len(posts), str(len(posts))))
    write('index.html', page(SITE_NAME, SITE_TAGLINE + '.', home, current='posts', body_class='home',
                             head_extra=f'<script src="/assets/portrait.js?v={asset_version("portrait.js")}" defer></script>\n'))

    about = (SRC / 'pages' / 'about.html').read_text(encoding='utf-8')
    write('about/index.html', page('About', 'Background, earlier projects, certificates and contact.', about, current='about'))

    by_slug = {p['slug']: p for p in posts}
    for p in posts:
        ANATOMY_USED.clear()
        body = post_page(p, by_slug, len(posts))
        write(f'posts/{p["slug"]}/index.html', page(p['title'], p['summary'], body, head_extra=anatomy_head()))

    notfound = ('<section class="section"><div class="wrap narrow notfound"><p class="eyebrow"><span>404</span></p>'
                '<h1>This page does not exist</h1><p class="lead">The address can be old, or it can contain a typing error.</p>'
                '<p><a class="btn" href="/">Go to the start page</a></p></div></section>')
    write('404.html', page('Page not found', 'This page does not exist.', notfound))
    slugs = {p['slug'] for p in posts}
    for old, new in REDIRECTS.items():
        if old in slugs or new not in slugs:
            raise SystemExit(f'redirect {old} -> {new}: the old post must be gone and the new one must exist')
        target = f'/posts/{new}/'
        write(f'posts/{old}/index.html', f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Moved</title>
<meta name="robots" content="noindex, nofollow">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{target}">
</head><body><p>This post is now part of <a href="{target}">another post</a>.</p></body></html>
''')

    print(f'built {len(posts)} posts into {OUT.relative_to(ROOT)}/')


if __name__ == '__main__':
    main()
