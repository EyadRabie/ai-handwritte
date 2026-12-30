#!/usr/bin/env python3
"""Write answers onto a PDF in a handwriting font.

usage: handwrite.py input.pdf answers.json out.pdf --lines lines.json [--font kalam] [--ink blue]
                    [--size 1.0] [--messiness 0.5] [--seed 7] [--dry-run]

answers.json (all y values are in points from the TOP of the page):
{
  "font": "kalam", "ink": "blue", "size": 1.0, "messiness": 0.5,          # optional; CLI flags win
  "items": [
    {"line": "p2-l1", "text": "Router"},                                  # one short answer on one line
    {"line": "p2-l1", "text": "Router", "dx": 40},                        # ...shifted right (past a label)
    {"para": ["p3-l1", "p3-l2", "p3-l3"], "text": "A long answer that wraps over these lines"},
    {"code": ["p1-l1", "p1-l2", "p1-l3"], "rows": [[0, "INPUT x"], [1, "IF x > 0 THEN"], [0, "x <- x + 1"]]},
    {"at": {"page": 2, "x": 120, "y": 300}, "text": "free text, y = baseline"},
    {"tick": {"page": 2, "x": 354, "y": 189}},                            # hand-drawn tick centred here
    {"circle": {"page": 2, "x": 200, "y": 310, "w": 60, "h": 16}}         # circle an option
  ]
}
Text that does not fit is shrunk (down to 80%); if it still does not fit the script stops and tells you which
item to shorten."""
import argparse, json, os, shutil, subprocess, sys
from reportlab.pdfgen import canvas
from pypdf import PdfReader, PdfWriter
from hw_core import Pen, FONT_INDEX

RAISE = 1.6      # pt the baseline sits above the dotted line
LEFT_PAD, RIGHT_PAD = 3.0, 5.0
INDENT = 16.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf'); ap.add_argument('answers'); ap.add_argument('out')
    ap.add_argument('--lines', default=''); ap.add_argument('--font'); ap.add_argument('--ink')
    ap.add_argument('--size', type=float); ap.add_argument('--messiness', type=float)
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    spec = json.load(open(a.answers))
    font = a.font or spec.get('font', 'kalam'); ink = a.ink or spec.get('ink', 'blue')
    size = a.size if a.size is not None else spec.get('size', 1.0)
    mess = a.messiness if a.messiness is not None else spec.get('messiness', 0.5)
    if font not in FONT_INDEX: sys.exit(f'unknown font {font!r}: {list(FONT_INDEX)}')

    lines = {}
    if a.lines:
        for pg in json.load(open(a.lines))['pages']:
            for l in pg['lines']: lines[l['id']] = dict(l, page=pg['page'])
    def L(i):
        if i not in lines: sys.exit(f'unknown line id {i!r} (see lines.json / preview images)')
        return lines[i]

    base = PdfReader(a.pdf)
    sizes = [(float(p.mediabox.width), float(p.mediabox.height)) for p in base.pages]
    by_page = {}   # page -> list of draw closures
    problems = []

    def add(page, fn): by_page.setdefault(page, []).append(fn)

    def fit(pen, text, spans):
        """wrap text over spans [(x0, x1)...]; shrink if needed. returns (lines, mult)"""
        for mult in (1.0, 0.95, 0.9, 0.85, 0.8):
            words = text.split(); rows, cur = [], ''
            for w in words:
                trial = (cur + ' ' + w).strip(); k = min(len(rows), len(spans) - 1)
                if pen.width(trial, size * mult) <= spans[k][1] - spans[k][0]: cur = trial
                else:
                    if cur: rows.append(cur)
                    cur = w
            if cur: rows.append(cur)
            if len(rows) <= len(spans): return rows, size * mult
        return None, None

    for n, it in enumerate(spec['items']):
        if 'line' in it:
            l = L(it['line']); page = l['page']; txt = it['text']; dx = it.get('dx', 0)
            def fn(pen, l=l, txt=txt, dx=dx, n=n):
                x = l['x0'] + LEFT_PAD + dx; avail = l['x1'] - RIGHT_PAD - x
                m = size
                while pen.width(txt, m) > avail and m > size * 0.8: m -= size * 0.05
                if pen.width(txt, m) > avail: problems.append(f'item {n}: "{txt[:40]}" is too long for line {l["id"]}')
                pen.text(x, l['y'] - RAISE, txt, m)
            add(page, fn)
        elif 'para' in it:
            ls = [L(i) for i in it['para']]; page = ls[0]['page']; txt = it['text']
            first = it.get('dx', 0)
            def fn(pen, ls=ls, txt=txt, first=first, n=n):
                spans = [(l['x0'] + LEFT_PAD + (first if k == 0 else 0), l['x1'] - RIGHT_PAD) for k, l in enumerate(ls)]
                rows, m = fit(pen, txt, spans)
                if rows is None:
                    problems.append(f'item {n}: paragraph "{txt[:40]}..." does not fit in {len(ls)} lines - shorten it'); return
                slope = pen.rnd.uniform(-0.003, 0.003)
                for row, l, sp in zip(rows, ls, spans): pen.text(sp[0] + pen.rnd.uniform(-1, 1.5), l['y'] - RAISE, row, m, slope)
                print(f'  para {ls[0]["id"]}: {len(rows)}/{len(ls)} lines used')
            add(page, fn)
        elif 'code' in it:
            ls = [L(i) for i in it['code']]; rows = it['rows']; page = ls[0]['page']
            if len(rows) > len(ls): problems.append(f'item {n}: {len(rows)} code rows but only {len(ls)} lines'); continue
            def fn(pen, ls=ls, rows=rows, n=n):
                slope = pen.rnd.uniform(-0.004, 0.004)
                for (lvl, txt), l in zip(rows, ls):
                    x = l['x0'] + LEFT_PAD + lvl * INDENT + pen.rnd.uniform(-1.5, 1.5)
                    if pen.width(txt, size) > l['x1'] - RIGHT_PAD - x: problems.append(f'item {n}: code row "{txt}" too wide')
                    pen.text(x, l['y'] - RAISE, txt, size, slope + pen.rnd.uniform(-0.001, 0.001))
            add(page, fn)
        elif 'at' in it:
            p = it['at']; txt = it['text']
            add(p['page'], lambda pen, p=p, txt=txt: pen.text(p['x'], p['y'], txt, size))
        elif 'tick' in it:
            p = it['tick']; add(p['page'], lambda pen, p=p: pen.tick(p['x'], p['y'], p.get('size', 12)))
        elif 'circle' in it:
            p = it['circle']; add(p['page'], lambda pen, p=p: pen.circle(p['x'], p['y'], p['w'], p['h']))
        else:
            problems.append(f'item {n}: unknown item type {list(it)}')

    import tempfile
    overlay = os.path.join(tempfile.mkdtemp(), 'overlay.pdf')
    c = canvas.Canvas(overlay, pagesize=sizes[0])
    for pn, (w, h) in enumerate(sizes, 1):
        c.setPageSize((w, h))
        pen = Pen(c, font, ink, size, mess, seed=a.seed + pn); pen.page_h = h
        for fn in by_page.get(pn, []): fn(pen)
        c.showPage()
    c.save()
    if problems:
        print('PROBLEMS:'); [print(' -', p) for p in problems]
        if not a.dry_run: sys.exit(1)
    if a.dry_run: print('dry run ok'); return
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if shutil.which('qpdf'):
        r = subprocess.run(['qpdf', a.pdf, '--overlay', overlay, '--', a.out], capture_output=True, text=True)
        if r.returncode in (0, 3): print('merged with qpdf ->', a.out); return
        print('qpdf failed, falling back to pypdf:', r.stderr[:200])
    w = PdfWriter(); ov = PdfReader(overlay)
    for pg, o in zip(PdfReader(a.pdf).pages, ov.pages): pg.merge_page(o); w.add_page(pg)
    w.write(a.out); print('merged with pypdf ->', a.out)

if __name__ == '__main__': main()
