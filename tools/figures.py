#!/usr/bin/env python3
"""Draw the post figures into src/figures/*.svg (standard library only). Run after a change here:

    python3 tools/figures.py && python3 tools/build.py

The style follows editorial news graphics: no frames and no boxes, text set directly beside what it names,
thin rules, numbered steps, one highlight colour. Title, subtitle and note are set in the page (the
!figure line of the post), so the drawing carries only what it shows. The SVGs use classes from site.css,
so they follow the light and dark theme. Teal marks the point of the figure; orange marks only
"not checked" or a failure that looks like a pass, always with a word. Monospace only for literal values.
"""
from __future__ import annotations

import html
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / 'src' / 'figures'
W = 600  # the wide layout is drawn 600 units wide; the page shows it at most 600 px wide
NW = 360  # the narrow layout, for phones: about one unit per pixel, so the text keeps its size


class Fig:
    def __init__(self, fid: str, h: int, title: str, w: int = W):
        self.fid, self.h, self.title, self.w = fid, h, title, w
        self.parts: list[str] = []

    def raw(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x: float, y: float, s: str, cls: str = '', anchor: str = '') -> None:
        a = f' text-anchor="{anchor}"' if anchor else ''
        c = f' class="{cls}"' if cls else ''
        self.parts.append(f'<text x="{x:g}" y="{y:g}"{c}{a}>{html.escape(s)}</text>')

    def node(self, x: float, y: float, label: str, *lines: tuple[str, str], label_cls: str = 't-label') -> None:
        """A label with up to three lines under it; each line is (text, class). No box: the text is the node."""
        self.text(x, y, label, label_cls)
        for n, (s, c) in enumerate(lines):
            self.text(x, y + 19 + n * 17, s, c or 't-small')

    def head(self, x: float, y: float, w: float, s: str) -> None:
        """A panel head: a short label over a thin rule, as in a table."""
        self.text(x, y, s, 't-head')
        self.raw(f'<line x1="{x:g}" y1="{y + 8:g}" x2="{x + w:g}" y2="{y + 8:g}" class="rule"/>')

    def step(self, x: float, y: float, n: str, kind: str = '') -> None:
        """A step number set in the text, centred on x; the order of the steps is the reading order."""
        self.text(x, y + 5, n, 't-stepnum', 'middle')

    def line(self, x1: float, y1: float, x2: float, y2: float, cls: str = 'ln') -> None:
        self.raw(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="{cls}"/>')

    def arrow(self, d: str, kind: str = '') -> None:
        cls = {'': 'ln', 'accent': 'ln-accent', 'signal': 'ln-signal', 'dashed': 'ln-dashed'}[kind]
        marker = {'': 'a', 'accent': 'aa', 'signal': 'as', 'dashed': 'a'}[kind]
        self.raw(f'<path d="{d}" class="{cls}" marker-end="url(#{self.fid}-{marker})"/>')

    def dot(self, x: float, y: float, r: float, cls: str) -> None:
        self.raw(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" class="{cls}"/>')

    def svg(self) -> str:
        def marker(name: str, cls: str) -> str:
            return (f'<marker id="{self.fid}-{name}" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="7" markerHeight="7" '
                    f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0.5 8 4 0 7.5z" class="{cls}"/></marker>')
        defs = marker('a', 'arrow') + marker('aa', 'arrow-accent') + marker('as', 'arrow-signal')
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="{self.fid}-t">'
                f'<title id="{self.fid}-t">{html.escape(self.title)}</title><defs>{defs}</defs>'
                + ''.join(self.parts) + '</svg>\n')


def fails_loud() -> Fig:
    f = Fig('fl', 214, 'An empty model reply, finish reason length, goes to two parsers. The old parser finds no problem and the screen shows passed: '
            'nobody checked the claim. The new parser checks the cause first, records abstained: truncated, and the screen shows not checked.')
    f.node(0, 98, 'Model reply', ('text: (empty)', 't-code'), ('finish: length', 't-code'))
    f.dot(128, 104, 3, 'dot-ink')
    f.arrow('M128 104 H140 Q148 104 148 96 V48 Q148 40 156 40 H176')
    f.arrow('M128 104 H140 Q148 104 148 112 V160 Q148 168 156 168 H176')
    f.text(184, 14, 'Old parser', 't-head')
    f.node(184, 40, 'Looks for a problem', ('finds none', ''))
    f.arrow('M358 36 H388', 'signal')
    f.node(398, 40, '✓ Passed', ('nobody checked the claim', ''), label_cls='t-label t-signal')
    f.text(184, 142, 'New parser', 't-head')
    f.node(184, 168, 'Checks the cause first', ('abstained: truncated', 't-code t-accent'))
    f.arrow('M358 164 H388', 'accent')
    f.node(398, 168, 'Not checked', ('the reply was cut (length)', ''), label_cls='t-label t-accent')
    return f


def effort_range() -> Fig:
    f = Fig('er', 222, 'Illustrative output tokens per verdict for four effort settings: no thinking setting mean 70, range 35 to 150; automatic 60, 35 to 115; '
            'automatic with low effort 45, 40 to 50; automatic with medium effort 70, 40 to 130. Every call of each setting was correct.')
    x0, scale = 190, 400 / 160
    for t in (0, 40, 80, 120, 160):
        x = x0 + t * scale
        f.line(x, 6, x, 190, 'grid' if t else 'base')
        f.text(x, 210, str(t), 't-axis', 'middle')
    rows = [('No thinking setting', 70, 35, 150), ('Automatic', 60, 35, 115), ('Automatic, low', 45, 40, 50), ('Automatic, medium', 70, 40, 130)]
    for i, (label, mean, lo, hi) in enumerate(rows):
        y = 26 + i * 46
        best = label == 'Automatic, low'
        f.text(0, y, label, 't-label t-accent' if best else 't-label')
        f.text(0, y + 18, f'mean {mean}, {lo} to {hi}', 't-small t-accent' if best else 't-small')
        f.raw(f'<line x1="{x0 + lo * scale:g}" y1="{y + 2}" x2="{x0 + hi * scale:g}" y2="{y + 2}" class="{"range-accent" if best else "range"}"/>')
        f.dot(x0 + mean * scale, y + 2, 5, 'dot-accent' if best else 'dot-muted')
    return f


def follow_vs_right() -> Fig:
    f = Fig('fr', 214, 'Illustrative values for one model and its successor. Claims with a source mark: older model 96 of 100, '
            'newer model 76 of 100. Sentences that their source fully supports: older model 70 of 100, newer model 90 of 100.')
    x0, scale = 150, 400 / 100
    for t in (0, 25, 50, 75, 100):
        x = x0 + t * scale
        f.line(x, 30, x, 184, 'grid' if t else 'base')
        f.text(x, 202, f'{t} %' if t == 100 else str(t), 't-axis', 'end' if t == 100 else 'middle')
    groups = [('Claims with a source mark', [('Older model', 96), ('Newer model', 76)], 16),
              ('Sentences fully supported', [('Older model', 70), ('Newer model', 90)], 104)]
    for title, rows, y in groups:
        f.text(x0, y, title, 't-label')
        best = max(v for _, v in rows)
        for n, (label, v) in enumerate(rows):
            yy = y + 14 + n * 26
            win = v == best
            f.text(0, yy + 13, label, 't-small')
            f.raw(f'<rect x="{x0}" y="{yy}" width="{v * scale:g}" height="18" class="{"bar-accent" if win else "bar"}"/>')
            f.text(x0 + v * scale + 6, yy + 13, str(v), 't-small t-accent' if win else 't-small')
    return f


def unseen_data() -> Fig:
    f = Fig('ud', 194, 'Each mark is one run. The tuning set is run many times: run, read the errors, change the prompt. Held-out set A is run once, '
            'and that score is reported. Held-out set B stays unread until the next change. After a change, set A is spent and becomes tuning data.')
    cols = [(0, 'Tuning set', 14, 'many runs', ('run, read the errors,', ''), ('change the prompt', '')),
            (210, 'Held-out set A', 1, 'one run', ('report this score', 't-small t-accent'),),
            (410, 'Held-out set B', 0, 'no run yet', ('unread until the next change', ''),)]
    for x, name, runs, first, *rest in cols:
        f.head(x, 14, 180 if x < 410 else 190, name)
        for r in range(runs):
            f.raw(f'<rect x="{x + r * 8}" y="38" width="3" height="20" class="{"bar-accent" if runs == 1 else "bar"}"/>')
        if not runs:
            f.line(x + 1.5, 38, x + 1.5, 58, 'mark-empty')
        f.node(x, 84, first, *rest, label_cls='t-label t-accent' if runs == 1 else 't-label')
    f.arrow('M230 132 V160 Q230 168 222 168 H48 Q40 168 40 160 V140', 'dashed')
    f.text(48, 186, 'after a change: set A is spent and becomes tuning data', 't-small')
    return f


def number_readings() -> Fig:
    f = Fig('nr', 172, 'The written form 1,250 has two readings, 1250 and 1.25. The honest result is ambiguous until context decides.')
    f.text(0, 62, 'written', 't-small')
    f.text(0, 100, '1,250', 't-big')
    f.arrow('M112 82 L206 44')
    f.arrow('M112 96 L206 132')
    f.node(214, 44, '1250', ('the comma groups thousands', ''), label_cls='t-num')
    f.node(214, 132, '1.25', ('the comma is a decimal mark', ''), label_cls='t-num')
    f.arrow('M402 44 L452 80', 'accent')
    f.arrow('M402 132 L452 96', 'accent')
    f.node(460, 82, 'Ambiguous', ('confirms nothing,', ''), ('contradicts nothing', ''), label_cls='t-label t-accent')
    return f


def unknown_states() -> Fig:
    f = Fig('us', 190, 'Three results with three shapes and three phrases, and a dashboard tile that shows not loaded instead of 0.')
    f.dot(8, 30, 7, 'dot-accent')
    f.node(28, 35, 'Checked, no problems', ('the check ran and found nothing', ''))
    f.raw('<rect x="0.5" y="80.5" width="16" height="16" class="tile"/>')
    f.text(8.5, 93, '3', 't-small t-ink', 'middle')
    f.node(28, 93, 'Checked, 3 problems', ('the check ran and found problems', ''))
    f.dot(8, 146, 7, 'mark-dashed')
    f.node(28, 151, 'Not checked', ('never green, never 0', ''), label_cls='t-label t-signal')
    f.line(318, 6, 318, 184, 'grid')
    f.text(342, 14, 'A tile that did not load', 't-head')
    for x, value, cls, note, ncls in ((342, '0', 't-big', 'invents a fact', 't-small t-signal'),
                                      (474, 'not loaded', 't-label t-signal', 'says what happened', 't-small t-accent')):
        f.raw(f'<rect x="{x + 0.5}" y="34.5" width="114" height="84" class="tile"/>')
        f.text(x + 12, 56, 'Users this week', 't-small')
        f.text(x + 12, 100 if cls == 't-big' else 96, value, cls)
        f.text(x, 142, note, ncls)
    return f


def coupling() -> Fig:
    f = Fig('cp', 198, 'Before: three callers keep three different copies of one list. After: the callers share one list and each is checked again.')
    callers = ['Sentence split', 'Fact IDs', 'Number check']
    lists = ['e.g.  i.e.  Dr.', 'e.g.  Dr.  Fig.', 'Dr.  z. B.']
    f.head(0, 14, 270, 'Before: a copy in each caller')
    f.head(320, 14, 280, 'After: one list')
    for n, (c, l) in enumerate(zip(callers, lists)):
        y = 56 + n * 52
        f.node(0, y, c, (l, 't-code'))
        f.node(320, y, c, ('✓ checked again', 't-small t-accent'))
        f.line(436, y - 5, 452, y - 5, 'ln-accent')
    f.line(452, 51, 452, 155, 'ln-accent')
    f.arrow('M452 103 H496', 'accent')
    f.node(506, 108, 'One list', ('shared by all', ''), label_cls='t-label t-accent')
    return f


def stop_flow() -> Fig:
    f = Fig('sf', 232, 'Before: the stop request reaches a web process that does not run the job. After: it goes through a shared store, and the worker that owns the job reads it.')
    f.head(0, 14, W, 'Before')
    f.node(0, 50, 'Browser', ('clicks Stop', ''))
    f.arrow('M80 46 H140')
    f.node(150, 50, 'Web process', ('map of jobs: empty', ''), ('answers: stopped', 't-small t-signal'))
    f.raw('<line x1="290" y1="46" x2="430" y2="46" class="ln-dashed"/>')
    f.text(360, 51, '×', 't-label t-signal', 'middle')
    f.node(440, 50, 'Worker process', ('job continues', 't-small t-signal'))
    f.head(0, 132, W, 'After')
    f.node(0, 168, 'Browser', ('clicks Stop', ''))
    f.arrow('M80 164 H140')
    f.node(150, 168, 'Web process', ('writes stop:job-42', ''), ('answers: stop requested', 't-small t-accent'))
    f.arrow('M266 164 H296')
    f.node(306, 168, 'Shared store', ('stop:job-42', 't-code'))
    f.arrow('M410 164 H430', 'accent')
    f.node(440, 168, 'Worker process', ('reads it, stops', 't-small t-accent'))
    return f


def tenant_flow() -> Fig:
    f = Fig('tf', 196, 'A request takes its tenant from the session, one query layer adds the tenant filter, jobs carry their tenant, and each tenant has its own key.')
    f.step(9, 32, '1')
    f.node(24, 37, 'Request', ('session: tenant A', ''))
    f.arrow('M126 32 H146')
    f.step(159, 32, '2')
    f.node(174, 37, 'Tenant rule', ('from the session', ''))
    f.arrow('M276 32 H296')
    f.step(309, 32, '3')
    f.node(324, 37, 'Query layer', ('adds tenant = A', 't-small t-accent'))
    f.arrow('M428 32 H448', 'accent')
    f.head(458, 14, 142, 'Database')
    f.raw('<rect x="458" y="34" width="10" height="10" class="bar-accent"/>')
    f.node(476, 44, 'Tenant A', ('key A', 't-small t-accent'))
    f.raw('<rect x="458.5" y="94.5" width="9" height="9" class="tile"/>')
    f.node(476, 104, 'Tenant B', ('key B', ''), label_cls='t-small t-ink')
    f.arrow('M40 60 V150 Q40 158 48 158 H146')
    f.node(174, 156, 'Job queue', ('carries tenant A', ''))
    f.arrow('M276 152 H296')
    f.node(324, 156, 'Worker', ('uses that ID only', ''))
    f.arrow('M352 134 V68')
    return f


def retry_layers() -> Fig:
    f = Fig('rl', 196, 'Before: my retry layer wrapped the library retries, so the attempts multiply: three tries in each layer send nine requests. '
            'After: one shared limit for each tenant, and only the library retries, as the server asks: up to three requests.')
    f.head(0, 14, W, 'Before')
    f.node(0, 50, 'One call', ('from a job', ''))
    f.arrow('M76 46 H122')
    f.node(132, 50, 'My retry layer', ('3 tries', ''))
    f.arrow('M250 46 H282')
    f.node(292, 50, 'Library retry', ('3 tries for each', ''))
    f.arrow('M410 46 H442', 'signal')
    for n in range(9):
        f.dot(458 + (n % 3) * 14, 36 + (n // 3) * 14, 4.5, 'dot-signal')
    f.node(508, 50, '9 requests', ('to the provider', ''), label_cls='t-label t-signal')
    f.head(0, 114, W, 'After')
    f.node(0, 150, 'Tenant A', ('all its calls', ''))
    f.arrow('M76 146 H122', 'accent')
    f.node(132, 150, 'Shared limit', ('a few in flight', 't-small t-accent'), label_cls='t-label t-accent')
    f.arrow('M250 146 H282')
    f.node(292, 150, 'Library retry', ('waits as asked', ''))
    f.arrow('M410 146 H442')
    for n in range(3):
        f.dot(458 + n * 14, 146, 4.5, 'dot-muted')
    f.node(508, 150, 'up to 3', ('requests to the provider', ''))
    return f


def cache_layout() -> Fig:
    f = Fig('cl', 206, 'Two ways to order one request. Stable parts first: the cache reads everything up to the changing state. '
            'Changing part first: the cache stops at the first message, and nothing is read.')
    parts = [('System prompt', 108), ('Tools', 58), ('History 1', 70), ('History 2', 70), ('History 3', 70), ('State, budget', 98), ('New message', 90)]
    def row(y: int, order: list, cached: int) -> int:
        x = 0
        for n, (name, w) in enumerate(order):
            if n < cached:
                cls, tcls = 'seg-accent', 't-on-accent'
            elif name == 'State, budget' and not cached:
                cls, tcls = 'seg-dashed', 't-small t-ink'
            else:
                cls, tcls = 'seg', 't-small t-ink'
            f.raw(f'<rect x="{x}" y="{y}" width="{w}" height="32" class="{cls}"/>')
            f.text(x + w / 2, y + 20, name, tcls, 'middle')
            x += w + 4
        return sum(w + 4 for _, w in order[:cached]) - 4
    f.text(0, 14, 'Stable parts first', 't-head')
    end = row(26, parts, 5)
    f.raw(f'<path d="M0.5 64 V70 H{end - 0.5} V64" class="ln-accent"/>')
    f.text(end / 2, 88, 'read from the cache', 't-small t-accent', 'middle')
    f.text(end + 4 + (W - end - 4) / 2, 88, 'sent new', 't-small', 'middle')
    f.text(0, 126, 'The part that changes first', 't-head')
    row(138, [parts[5], *parts[:5], parts[6]], 0)
    f.text(0, 196, 'the first part changed, so the cache reads nothing', 't-small')
    return f


def factory() -> Fig:
    f = Fig('sw', 220, 'I decide and approve. A coordinator plans the work and gives tasks to worker sessions. Each change gets a blind review, '
            'finished changes go out together in one release batch, and nothing reaches production without my approval.')
    f.node(0, 30, 'Me', ('decide, approve', ''))
    f.node(474, 30, 'Production', ('only with my approval', 't-small t-accent'), label_cls='t-label t-accent')
    f.raw('<path d="M120 26 H462" class="ln-dashed"/>')
    f.text(291, 18, 'my approval for each merge and deploy', 't-small t-accent', 'middle')
    f.arrow('M8 140 V70')
    f.arrow('M22 70 V140', 'accent')
    f.text(34, 100, 'questions', 't-small')
    f.text(34, 117, 'decisions', 't-small t-accent')
    flow = [(0, '1', 'Coordinator', [('plans, gives tasks,', ''), ('collects', '')]),
            (150, '2', 'Worker sessions', [('one task each,', ''), ('a handover file', '')]),
            (300, '3', 'Blind review', [('a fresh session reads', ''), ('only the change', '')]),
            (450, '4', 'Release batch', [('full test suite', ''), ('once on the batch', '')])]
    for x, n, label, lines in flow:
        f.step(x + 9, 164, n)
        f.node(x + 24, 169, label, *lines)
    f.arrow('M500 142 V60', 'accent')
    return f


def delivery() -> Fig:
    f = Fig('dl', 236, 'Check: a local runner tests each pull request merged with its target; the result is success, failure, error or no status, '
            'and no status means not checked. Deploy: only the verified head of main, and done only when production reports it.')
    f.head(0, 14, W, 'Check')
    f.node(0, 50, 'Pull request', ('from a worker session', ''))
    f.arrow('M100 46 H130')
    f.node(140, 50, 'Local runner', ('merged with its target', ''))
    f.arrow('M300 46 H330')
    results = [('success', 'dot-accent', 't-small t-accent'), ('failure: the change', 'dot-muted', 't-small t-ink'),
               ('error: the runner', 'dot-muted', 't-small t-ink'), ('no status: not checked', 'mark-dashed', 't-small t-signal')]
    for n, (label, dcls, tcls) in enumerate(results):
        y = 38 + n * 20
        f.dot(346, y - 4, 4.5, dcls)
        f.text(358, y, label, tcls)
    f.head(0, 138, W, 'Deploy')
    f.node(0, 174, 'Main branch', ('merge is not deploy', ''))
    f.arrow('M118 170 H138')
    f.node(148, 174, 'Deploy script', ('only the verified', ''), ('head of main', ''))
    f.arrow('M266 170 H296', 'accent')
    f.node(306, 174, 'Production', ('reports the new ID,', 't-small t-accent'), ('uptime climbs', 't-small t-accent'), label_cls='t-label t-accent')
    return f


# Narrow layouts for phones. Same content and words as the wide layout; rows become short chains.

def fails_loud_n() -> Fig:
    f = Fig('fln', 330, fails_loud().title, NW)
    f.node(0, 16, 'Model reply', ('text: (empty)', 't-code'), ('finish: length', 't-code'))
    f.dot(6, 66, 3, 'dot-ink')
    f.arrow('M6 66 V106 Q6 114 14 114 H20')
    f.arrow('M6 66 V234 Q6 242 14 242 H20')
    f.head(24, 92, 336, 'Old parser')
    f.node(24, 118, 'Looks for a problem', ('finds none', ''))
    f.arrow('M32 145 V159', 'signal')
    f.node(24, 176, '\u2713 Passed', ('nobody checked the claim', ''), label_cls='t-label t-signal')
    f.head(24, 220, 336, 'New parser')
    f.node(24, 246, 'Checks the cause first', ('abstained: truncated', 't-code t-accent'))
    f.arrow('M32 273 V287', 'accent')
    f.node(24, 304, 'Not checked', ('the reply was cut (length)', ''), label_cls='t-label t-accent')
    return f


def effort_range_n() -> Fig:
    f = Fig('ern', 232, effort_range().title, NW)
    x0, scale = 8, 336 / 160
    f.line(x0, 202, x0 + 336, 202, 'base')
    for t in (0, 40, 80, 120, 160):
        x = x0 + t * scale
        f.line(x, 202, x, 207, 'base')
        f.text(x, 222, str(t), 't-axis', 'middle')
    rows = [('No thinking setting', 70, 35, 150), ('Automatic', 60, 35, 115), ('Automatic, low', 45, 40, 50), ('Automatic, medium', 70, 40, 130)]
    for i, (label, mean, lo, hi) in enumerate(rows):
        y = 18 + i * 50
        best = label == 'Automatic, low'
        f.text(0, y, label, 't-label t-accent' if best else 't-label')
        f.text(NW - 8, y, f'mean {mean}, {lo} to {hi}', 't-small t-accent' if best else 't-small', 'end')
        f.raw(f'<line x1="{x0 + lo * scale:g}" y1="{y + 16}" x2="{x0 + hi * scale:g}" y2="{y + 16}" class="{"range-accent" if best else "range"}"/>')
        f.dot(x0 + mean * scale, y + 16, 5, 'dot-accent' if best else 'dot-muted')
    return f


def follow_vs_right_n() -> Fig:
    f = Fig('frn', 214, follow_vs_right().title, NW)
    x0, scale = 92, 234 / 100
    for t in (0, 25, 50, 75, 100):
        x = x0 + t * scale
        f.line(x, 30, x, 184, 'grid' if t else 'base')
        f.text(x, 202, f'{t} %' if t == 100 else str(t), 't-axis', 'middle')
    groups = [('Claims with a source mark', [('Older model', 96), ('Newer model', 76)], 16),
              ('Sentences fully supported', [('Older model', 70), ('Newer model', 90)], 104)]
    for title, rows, y in groups:
        f.text(0, y, title, 't-label')
        best = max(v for _, v in rows)
        for n, (label, v) in enumerate(rows):
            yy = y + 14 + n * 26
            win = v == best
            f.text(0, yy + 13, label, 't-small')
            f.raw(f'<rect x="{x0}" y="{yy}" width="{v * scale:g}" height="18" class="{"bar-accent" if win else "bar"}"/>')
            f.text(x0 + v * scale + 6, yy + 13, str(v), 't-small t-accent' if win else 't-small')
    return f


def unseen_data_n() -> Fig:
    f = Fig('udn', 344, unseen_data().title, NW)
    f.head(0, 14, NW, 'Tuning set')
    for r in range(14):
        f.raw(f'<rect x="{r * 8}" y="30" width="3" height="20" class="bar"/>')
    f.node(0, 76, 'many runs', ('run, read the errors, change the prompt', ''))
    f.head(0, 122, NW, 'Held-out set A')
    f.raw('<rect x="0" y="138" width="3" height="20" class="bar-accent"/>')
    f.node(0, 184, 'one run', ('report this score', 't-small t-accent'), ('after a change: spent, now tuning data', ''), label_cls='t-label t-accent')
    f.head(0, 254, NW, 'Held-out set B')
    f.line(1.5, 270, 1.5, 290, 'mark-empty')
    f.node(0, 316, 'no run yet', ('unread until the next change', ''))
    return f


def number_readings_n() -> Fig:
    f = Fig('nrn', 200, number_readings().title, NW)
    f.text(0, 16, 'written', 't-small')
    f.text(0, 56, '1,250', 't-big')
    f.dot(8, 70, 3, 'dot-ink')
    f.arrow('M8 70 V100 Q8 108 16 108 H20')
    f.arrow('M8 70 V160 Q8 168 16 168 H20')
    f.node(24, 112, '1250', ('the comma groups thousands', ''), label_cls='t-num')
    f.node(24, 172, '1.25', ('the comma is a decimal mark', ''), label_cls='t-num')
    f.arrow('M208 118 L230 140', 'accent')
    f.arrow('M208 176 L230 154', 'accent')
    f.node(238, 150, 'Ambiguous', ('confirms nothing,', ''), ('contradicts nothing', ''), label_cls='t-label t-accent')
    return f


def unknown_states_n() -> Fig:
    f = Fig('usn', 332, unknown_states().title, NW)
    f.dot(8, 30, 7, 'dot-accent')
    f.node(28, 35, 'Checked, no problems', ('the check ran and found nothing', ''))
    f.raw('<rect x="0.5" y="80.5" width="16" height="16" class="tile"/>')
    f.text(8.5, 93, '3', 't-small t-ink', 'middle')
    f.node(28, 93, 'Checked, 3 problems', ('the check ran and found problems', ''))
    f.dot(8, 146, 7, 'mark-dashed')
    f.node(28, 151, 'Not checked', ('never green, never 0', ''), label_cls='t-label t-signal')
    f.head(0, 196, NW, 'A tile that did not load')
    for x, value, cls, note, ncls in ((0, '0', 't-big', 'invents a fact', 't-small t-signal'),
                                      (186, 'not loaded', 't-label t-signal', 'says what happened', 't-small t-accent')):
        f.raw(f'<rect x="{x + 0.5}" y="214.5" width="150" height="84" class="tile"/>')
        f.text(x + 12, 236, 'Users this week', 't-small')
        f.text(x + 12, 280 if cls == 't-big' else 276, value, cls)
        f.text(x, 322, note, ncls)
    return f


def coupling_n() -> Fig:
    f = Fig('cpn', 318, coupling().title, NW)
    callers = ['Sentence split', 'Fact IDs', 'Number check']
    lists = ['e.g.  i.e.  Dr.', 'e.g.  Dr.  Fig.', 'Dr.  z. B.']
    f.head(0, 14, NW, 'Before: a copy in each caller')
    for n, (c, l) in enumerate(zip(callers, lists)):
        y = 48 + n * 38
        f.text(0, y, c, 't-label')
        f.text(150, y, l, 't-code')
    f.head(0, 170, NW, 'After: one list')
    for n, c in enumerate(callers):
        y = 206 + n * 44
        f.node(0, y, c, ('\u2713 checked again', 't-small t-accent'))
        f.line(128, y - 5, 144, y - 5, 'ln-accent')
    f.line(144, 201, 144, 289, 'ln-accent')
    f.arrow('M144 245 H226', 'accent')
    f.node(236, 250, 'One list', ('shared by all', ''), label_cls='t-label t-accent')
    return f


def stop_flow_n() -> Fig:
    f = Fig('sfn', 342, stop_flow().title, NW)
    f.head(0, 14, NW, 'Before')
    f.node(0, 48, 'Browser', ('clicks Stop', ''))
    f.arrow('M76 44 H174')
    f.node(184, 48, 'Web process', ('map of jobs: empty', ''), ('answers: stopped', 't-small t-signal'))
    f.raw('<line x1="200" y1="96" x2="200" y2="128" class="ln-dashed"/>')
    f.text(200, 117, '\u00d7', 't-label t-signal', 'middle')
    f.node(184, 148, 'Worker process', ('job continues', 't-small t-signal'))
    f.head(0, 190, NW, 'After')
    f.node(0, 224, 'Browser', ('clicks Stop', ''))
    f.arrow('M76 220 H174')
    f.node(184, 224, 'Web process', ('writes stop:job-42', ''), ('answers: stop requested', 't-small t-accent'))
    f.arrow('M200 270 V290')
    f.node(184, 310, 'Shared store', ('stop:job-42', 't-code'))
    f.arrow('M176 306 H116', 'accent')
    f.node(0, 310, 'Worker process', ('reads it, stops', 't-small t-accent'))
    return f


def tenant_flow_n() -> Fig:
    f = Fig('tfn', 292, tenant_flow().title, NW)
    f.step(9, 31, '1')
    f.node(24, 36, 'Request', ('session: tenant A', ''))
    f.arrow('M136 31 H172')
    f.step(189, 31, '2')
    f.node(204, 36, 'Tenant rule', ('from the session', ''))
    f.arrow('M40 64 V102')
    f.node(24, 122, 'Job queue', ('carries tenant A', ''))
    f.arrow('M230 62 V100')
    f.step(189, 117, '3')
    f.node(204, 122, 'Query layer', ('adds tenant = A', 't-small t-accent'))
    f.arrow('M40 150 V188')
    f.node(24, 208, 'Worker', ('uses that ID only', ''))
    f.arrow('M134 203 H160 Q168 203 168 195 V150 Q168 142 176 142 H192')
    f.arrow('M300 148 V176', 'accent')
    f.head(204, 196, 156, 'Database')
    f.raw('<rect x="204" y="210" width="10" height="10" class="bar-accent"/>')
    f.node(222, 220, 'Tenant A', ('key A', 't-small t-accent'))
    f.raw('<rect x="204.5" y="252.5" width="9" height="9" class="tile"/>')
    f.node(222, 262, 'Tenant B', ('key B', ''), label_cls='t-small t-ink')
    return f


def retry_layers_n() -> Fig:
    f = Fig('rln', 304, retry_layers().title, NW)
    f.head(0, 14, NW, 'Before')
    f.node(0, 48, 'One call', ('from a job', ''))
    f.arrow('M86 44 H174')
    f.node(184, 48, 'My retry layer', ('3 tries', ''))
    f.arrow('M200 74 V96')
    f.node(184, 116, 'Library retry', ('3 tries for each', ''))
    f.arrow('M178 112 H160', 'signal')
    for n in range(9):
        f.dot(8 + (n % 3) * 14, 102 + (n // 3) * 14, 4.5, 'dot-signal')
    f.node(54, 116, '9 requests', ('to the provider', ''), label_cls='t-label t-signal')
    f.head(0, 172, NW, 'After')
    f.node(0, 206, 'Tenant A', ('all its calls', ''))
    f.arrow('M86 202 H174', 'accent')
    f.node(184, 206, 'Shared limit', ('a few in flight', 't-small t-accent'), label_cls='t-label t-accent')
    f.arrow('M200 232 V254')
    f.node(184, 274, 'Library retry', ('waits as asked', ''))
    f.arrow('M178 270 H160')
    for n in range(3):
        f.dot(8 + n * 14, 270, 4.5, 'dot-muted')
    f.node(54, 274, 'up to 3', ('requests', ''))
    return f


def cache_layout_n() -> Fig:
    f = Fig('cln', 296, cache_layout().title, NW)
    names = ['System prompt', 'Tools', 'History 1', 'History 2', 'History 3', 'State, budget', 'New message']
    def column(x: int, title: str, order: list, cached: int) -> None:
        f.text(x, 14, title, 't-head')
        for n, name in enumerate(order):
            y = 26 + n * 31
            if n < cached:
                cls, tcls = 'seg-accent', 't-on-accent'
            elif name == 'State, budget' and not cached:
                cls, tcls = 'seg-dashed', 't-small t-ink'
            else:
                cls, tcls = 'seg', 't-small t-ink'
            f.raw(f'<rect x="{x}" y="{y}" width="170" height="28" class="{cls}"/>')
            f.text(x + 85, y + 18, name, tcls, 'middle')
    column(0, 'Stable parts first', names, 5)
    column(190, 'Changing part first', [names[5], *names[:5], names[6]], 0)
    f.node(0, 268, 'read from the cache', ('up to the changing state', ''), label_cls='t-small t-accent')
    f.node(190, 268, 'the first part changed,', ('the cache reads nothing', ''), label_cls='t-small')
    return f


def factory_n() -> Fig:
    f = Fig('swn', 330, factory().title, NW)
    f.node(0, 30, 'Me', ('decide, approve', ''))
    f.node(200, 30, 'Production', ('only with my approval', 't-small t-accent'), label_cls='t-label t-accent')
    f.raw('<path d="M110 26 H190" class="ln-dashed"/>')
    f.arrow('M8 140 V70')
    f.arrow('M22 70 V140', 'accent')
    f.text(34, 100, 'questions', 't-small')
    f.text(34, 117, 'decisions', 't-small t-accent')
    flow = [('1', 'Coordinator', 'plans, gives tasks, collects'), ('2', 'Worker sessions', 'one task each, a handover file'),
            ('3', 'Blind review', 'a fresh session reads only the change'), ('4', 'Release batch', 'full test suite once on the batch')]
    for i, (n, label, line) in enumerate(flow):
        y = 168 + i * 46
        f.step(9, y - 5, n)
        f.node(24, y, label, (line, ''))
    f.arrow('M140 301 H292 Q300 301 300 293 V60', 'accent')
    return f


def delivery_n() -> Fig:
    f = Fig('dln', 356, delivery().title, NW)
    f.head(0, 14, NW, 'Check')
    f.node(0, 48, 'Pull request', ('from a worker session', ''))
    f.arrow('M146 44 H174')
    f.node(184, 48, 'Local runner', ('merged with its target', ''))
    f.arrow('M190 74 V86')
    results = [('success', 'dot-accent', 't-small t-accent'), ('failure: the change', 'dot-muted', 't-small t-ink'),
               ('error: the runner', 'dot-muted', 't-small t-ink'), ('no status: not checked', 'mark-dashed', 't-small t-signal')]
    for n, (label, dcls, tcls) in enumerate(results):
        y = 104 + n * 20
        f.dot(190, y - 4, 4.5, dcls)
        f.text(202, y, label, tcls)
    f.head(0, 196, NW, 'Deploy')
    f.node(0, 230, 'Main branch', ('merge is not deploy', ''))
    f.arrow('M138 226 H174')
    f.node(184, 230, 'Deploy script', ('only the verified', ''), ('head of main', ''))
    f.arrow('M200 274 V292', 'accent')
    f.node(184, 312, 'Production', ('reports the new ID,', 't-small t-accent'), ('uptime climbs', 't-small t-accent'), label_cls='t-label t-accent')
    return f


VETO_ROUTES = [  # illustrative values that keep the order and the gaps of one test: F1 with styles, F1 with styles removed, cost relative to the veto route
    ('Large model alone', 'no reply for one template', 95, 89, 10, ''),
    ('Small model + veto', 'the chosen route', 93, 94, 1, 'accent'),
    ('Veto + large model', 'failed the safety bar', 94, 95, 2, 'signal'),
    ('Small model alone', '', 91, 90, 0.7, ''),
    ('Decision model alone', '', 91, 89, 0.3, ''),
]


def dumbbell(f: Fig, x0: float, scale: float, y: float, a: float, b: float, kind: str) -> None:
    """Two values on one row: an open dot for the templates with styles (a), a filled dot without styles (b), each value at its own end."""
    fill = {'accent': 'dot-accent', 'signal': 'dot-signal'}.get(kind, 'dot-muted')
    ring = {'accent': 'ring-accent', 'signal': 'ring-signal'}.get(kind, 'ring')
    xa, xb = x0 + (a - 85) * scale, x0 + (b - 85) * scale
    f.line(min(xa, xb), y, max(xa, xb), y, 'range-thin')
    f.dot(xb, y, 5, fill)
    f.dot(xa, y, 4.5, ring)
    lo, hi = (a, b) if xa <= xb else (b, a)
    f.text(x0 + (lo - 85) * scale - 9, y + 4, str(lo), 't-small', 'end')
    f.text(x0 + (hi - 85) * scale + 9, y + 4, str(hi), 't-small')


def dumbbell_key(f: Fig, x: float, y: float) -> None:
    f.dot(x + 4, y - 4, 4, 'ring')
    f.text(x + 13, y, 'with styles', 't-axis')
    f.dot(x + 90, y - 4, 4.5, 'dot-muted')
    f.text(x + 99, y, 'styles removed', 't-axis')


def veto_flow() -> Fig:
    f = Fig('vf', 208, 'A small chat model proposes the headings of a draft. The decision model answers one closed question for each: heading or content, '
            'with a probability for each answer. When content is very likely, the heading is withdrawn and the line joins the section above. '
            'Otherwise the heading is kept. The author sees each vetoed line joined to the section above and restores it with one click.')
    f.step(8, 70, '1')
    f.node(24, 75, 'Small chat model', ('proposes the headings', ''))
    f.arrow('M162 70 H190')
    f.step(206, 70, '2')
    f.node(222, 75, 'Decision model', ('heading or content?', ''), ('a probability for each', ''))
    f.dot(350, 70, 3, 'dot-ink')
    f.arrow('M350 70 H356 Q364 70 364 62 V40 Q364 32 372 32', 'accent')
    f.arrow('M350 70 H356 Q364 70 364 78 V110 Q364 118 372 118')
    f.node(380, 36, 'Veto', ('content is very likely:', ''), ('the line joins the section above', ''), label_cls='t-label t-accent')
    f.node(380, 122, 'Heading kept', ('otherwise', ''))
    f.head(0, 172, W, 'Then the author reviews the sections')
    f.text(0, 198, 'A vetoed line shows joined to the section above. One click restores it.')
    return f


def veto_flow_n() -> Fig:
    f = Fig('vfn', 320, veto_flow().title, NW)
    f.step(8, 20, '1')
    f.node(24, 25, 'Small chat model', ('proposes the headings', ''))
    f.arrow('M30 54 V72')
    f.step(8, 92, '2')
    f.node(24, 97, 'Decision model', ('heading or content?', ''), ('a probability for each', ''))
    f.dot(30, 146, 3, 'dot-ink')
    f.arrow('M30 146 V166', 'accent')
    f.arrow('M30 146 V150 Q30 156 36 156 H210 Q216 156 216 162 V166')
    f.node(24, 186, 'Veto', ('content is very likely:', ''), ('it joins the section above', ''), label_cls='t-label t-accent')
    f.node(210, 186, 'Heading kept', ('otherwise', ''))
    f.head(0, 262, NW, 'Then the author reviews the sections')
    f.text(0, 288, 'A vetoed line shows joined to the section above.')
    f.text(0, 306, 'One click restores it.')
    return f


def veto_results() -> Fig:
    f = Fig('vr', 262, 'Illustrative values. F1 against the labels with heading styles, then with styles removed, and cost relative to the veto route: '
            'large model alone 95 and 89, cost 10, it gave no usable reply for one template without styles; small model with veto 93 and 94, cost 1, the chosen route; '
            'veto with the large model on doubtful lines 94 and 95, cost 2, failed the safety bar; small model alone 91 and 90, cost 0.7; decision model alone 91 and 89, cost 0.3.')
    qx, qs = 214, 160 / 15
    cx, cs = 418, 160 / 12
    f.text(qx, 14, 'Quality, F1 %', 't-head')
    dumbbell_key(f, qx, 32)
    f.text(cx, 14, 'Cost, veto route = 1', 't-head')
    for q in (85, 90, 95, 100):
        x = qx + (q - 85) * qs
        f.line(x, 42, x, 234, 'grid')
        f.text(x, 252, str(q), 't-axis', 'middle')
    for c in (0, 5, 10):
        x = cx + c * cs
        f.line(x, 42, x, 234, 'base' if c == 0 else 'grid')
        f.text(x, 252, f'{c}\u00d7' if c else '0', 't-axis', 'middle')
    for i, (label, note, qa, qb, c, kind) in enumerate(VETO_ROUTES):
        y = 64 + i * 40
        lcls = {'accent': 't-label t-accent', 'signal': 't-label t-signal'}.get(kind, 't-label')
        f.text(0, y, label, lcls)
        if note:
            f.text(0, y + 17, note, {'accent': 't-small t-accent', 'signal': 't-small t-signal'}.get(kind, 't-small'))
        dumbbell(f, qx, qs, y - 4, qa, qb, kind)
        bar = {'accent': 'bar-accent', 'signal': 'bar-signal'}.get(kind, 'bar')
        f.raw(f'<rect x="{cx}" y="{y - 12}" width="{c * cs:g}" height="16" class="{bar}"/>')
        f.text(cx + c * cs + 6, y, f'{c:g}', 't-small')
    return f


def veto_results_n() -> Fig:
    f = Fig('vrn', 474, veto_results().title, NW)
    for top, title, axis in ((14, 'Quality, F1 %', 'q'), (270, 'Cost, veto route = 1', 'c')):
        f.head(0, top, NW, title)
        x0 = 176
        if axis == 'q':
            dumbbell_key(f, 2, top + 26)
        first = top + (52 if axis == 'q' else 34)
        for i, (label, note, qa, qb, c, kind) in enumerate(VETO_ROUTES):
            y = first + i * 36
            lcls = {'accent': 't-small t-accent', 'signal': 't-small t-signal'}.get(kind, 't-small t-ink')
            f.text(0, y, label, lcls)
            if note and (axis == 'q' or kind):
                f.text(0, y + 14, note, 't-axis')
            if axis == 'q':
                dumbbell(f, x0, 150 / 15, y - 4, qa, qb, kind)
            else:
                w = c * 12.5
                f.raw(f'<rect x="{x0}" y="{y - 12}" width="{w:g}" height="14" class="{ {"accent": "bar-accent", "signal": "bar-signal"}.get(kind, "bar")}"/>')
                f.text(x0 + w + 6, y, f'{c:g}', 't-small')
        yb = first + 5 * 36 - 8
        if axis == 'q':
            for q in (85, 100):
                f.text(x0 + (q - 85) * 10, yb, str(q), 't-axis', 'middle')
        else:
            f.line(x0, top + 18, x0, yb - 14, 'base')
            for c in (0, 10):
                f.text(x0 + c * 12.5, yb, f'{c}\u00d7' if c else '0', 't-axis', 'middle')
    return f

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {'fails-loud': fails_loud, 'unseen-data': unseen_data, 'unknown-states': unknown_states,
               'number-readings': number_readings, 'coupling': coupling, 'stop-flow': stop_flow, 'tenant-flow': tenant_flow,
               'effort-range': effort_range, 'cache-layout': cache_layout, 'retry-layers': retry_layers,
               'factory': factory, 'delivery': delivery, 'follow-vs-right': follow_vs_right,
               'veto-flow': veto_flow, 'veto-results': veto_results}
    for name, make in figures.items():
        (OUT / f'{name}.svg').write_text(make().svg(), encoding='utf-8')
        (OUT / f'{name}-narrow.svg').write_text(globals()[f'{make.__name__}_n']().svg(), encoding='utf-8')
    print(f'drew {len(figures)} figures, each wide and narrow, into {OUT}')


if __name__ == '__main__':
    main()
