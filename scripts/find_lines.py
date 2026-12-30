#!/usr/bin/env python3
"""Find the places where answers should be written on a PDF.

Detects dotted answer lines ('.........') and underscores in the text layer, AND dotted lines that are
part of scanned/image pages (pixel analysis). Writes lines.json and (optionally) numbered preview PNGs so
you can see which line id is which.

usage: find_lines.py input.pdf --json lines.json [--preview outdir] [--grid] [--solid]
Coordinates are PDF points measured from the TOP-LEFT of each page. 'y' is the height of the dots/underline."""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pdfplumber

DOT_DROP = 0.30      # dots sit ~0.30 x font-size above a text char's 'bottom'
SCALE = 2.0          # 144 dpi for pixel analysis

def text_layer_lines(page):
    rows = []
    for ch in sorted(page.chars, key=lambda c: (round(c['top']), c['x0'])):
        if rows and abs(rows[-1][0] - ch['top']) < 2.5: rows[-1][1].append(ch)
        else: rows.append([ch['top'], [ch]])
    out = []
    for _, chars in rows:
        chars.sort(key=lambda c: c['x0'])
        i = 0
        while i < len(chars):
            if chars[i]['text'] in '.\u2026_':
                j = i
                while j + 1 < len(chars) and chars[j + 1]['text'] in '.\u2026_' and chars[j + 1]['x0'] - chars[j]['x1'] < 3: j += 1
                if j - i + 1 >= 8:
                    seg = chars[i:j + 1]; size = seg[0]['size']
                    under = seg[0]['text'] == '_'
                    label = ''.join(c['text'] for c in chars[:i]).strip()[-40:]
                    after = ''.join(c['text'] for c in chars[j + 1:]).strip()[:12]
                    out.append({'x0': round(seg[0]['x0'], 1), 'x1': round(seg[-1]['x1'], 1),
                                'y': round(seg[0]['bottom'] - (0.22 if under else DOT_DROP) * size, 1),
                                'src': 'text', 'label': label, 'after': after})
                i = j + 1
            else: i += 1
    return out

def render(pdf, pageno, dpi):
    d = tempfile.mkdtemp(); base = os.path.join(d, 'pg')
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(pageno), '-l', str(pageno), '-gray', '-png', '-singlefile', pdf, base], check=True)
    return np.array(Image.open(base + '.png').convert('L'))

def runs_of(row):
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))

def pixel_lines(img, solid=False):
    dark = img < 170; H, W = dark.shape; found = []
    for y in range(H):
        row = dark[y]
        if row.sum() < 60: continue
        rs = runs_of(row)
        if solid:
            for a, b in rs:
                if b - a > 150: found.append((y, a, b, 'solid'))
            continue
        chain = []; best = []
        for k, (a, b) in enumerate(rs):
            if b - a > 5: chain = []; continue
            if chain and 2 <= a - chain[-1][1] <= 9: chain.append((a, b))
            else: chain = [(a, b)]
            if len(chain) > len(best): best = list(chain)
        if len(best) >= 25:
            gaps = np.array([best[i + 1][0] - best[i][1] for i in range(len(best) - 1)])
            if gaps.std() <= 1.3: found.append((y, best[0][0], best[-1][1], 'dotted'))
    # merge adjacent rows
    found.sort(); merged = []
    for y, a, b, t in found:
        if merged and y - merged[-1]['y1'] <= 2 and abs(a - merged[-1]['a']) < 12 and merged[-1]['t'] == t:
            merged[-1]['y1'] = y
        else: merged.append({'y0': y, 'y1': y, 'a': a, 'b': b, 't': t})
    return [{'x0': round(m['a'] / SCALE, 1), 'x1': round(m['b'] / SCALE, 1),
             'y': round((m['y0'] + m['y1']) / 2 / SCALE, 1), 'src': 'pixel' if m['t'] == 'dotted' else 'solid',
             'label': '', 'after': ''} for m in merged if (m['y1'] - m['y0']) <= 7]

def dedupe(text_lines, pix):
    keep = list(text_lines)
    for p in pix:
        dup = any(abs(t['y'] - p['y']) < 5 and min(t['x1'], p['x1']) - max(t['x0'], p['x0']) > 0.5 * (p['x1'] - p['x0']) for t in text_lines)
        if not dup: keep.append(p)
    return keep

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf'); ap.add_argument('--json', required=True)
    ap.add_argument('--preview', default=''); ap.add_argument('--grid', action='store_true')
    ap.add_argument('--solid', action='store_true', help='also list long solid rules (table borders etc.)')
    ap.add_argument('--no-pixel', action='store_true', help='skip image analysis (text-layer only)')
    a = ap.parse_args()
    result = {'pdf': os.path.abspath(a.pdf), 'pages': []}
    with pdfplumber.open(a.pdf) as pdf:
        for pn, page in enumerate(pdf.pages, 1):
            lines = text_layer_lines(page)
            if not a.no_pixel:
                img = render(a.pdf, pn, int(72 * SCALE))
                lines = dedupe(lines, pixel_lines(img))
                if a.solid:
                    lines += [s for s in pixel_lines(img, solid=True)]
            lines.sort(key=lambda l: (round(l['y'] / 3), l['x0']))
            for n, l in enumerate(lines, 1): l['id'] = f'p{pn}-l{n}'
            result['pages'].append({'page': pn, 'width': round(float(page.width), 1), 'height': round(float(page.height), 1),
                                    'text_chars': len(page.chars), 'images': len(page.images), 'lines': lines})
            print(f'page {pn}: {len(lines)} lines ({sum(l["src"]=="text" for l in lines)} text-layer, {sum(l["src"]=="pixel" for l in lines)} image)')
    json.dump(result, open(a.json, 'w'), indent=1)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
        except Exception: f = ImageFont.load_default()
        for pg in result['pages']:
            sc = 1.6; tmp = tempfile.mkdtemp(); base = os.path.join(tmp, 'p')
            subprocess.run(['pdftoppm', '-r', str(int(72 * sc)), '-f', str(pg['page']), '-l', str(pg['page']), '-png', '-singlefile', a.pdf, base], check=True)
            im = Image.open(base + '.png').convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
            if a.grid:
                for g in range(0, int(pg['width']), 50):
                    d.line([g * sc, 0, g * sc, im.height], fill=(0, 140, 255, 70)); d.text((g * sc + 2, 2), str(g), fill=(0, 90, 200), font=f)
                for g in range(0, int(pg['height']), 50):
                    d.line([0, g * sc, im.width, g * sc], fill=(0, 140, 255, 70)); d.text((2, g * sc + 2), str(g), fill=(0, 90, 200), font=f)
            for l in pg['lines']:
                col = (220, 40, 40) if l['src'] != 'solid' else (40, 160, 60)
                d.rectangle([l['x0'] * sc, l['y'] * sc - 2, l['x1'] * sc, l['y'] * sc + 2], fill=col + (140,))
                tag = l['id'].split('-')[1]; d.text((l['x0'] * sc, l['y'] * sc - 18), tag, fill=col, font=f)
            out = os.path.join(a.preview, f'lines_page{pg["page"]}.png'); im.save(out); print('preview', out)
    print('wrote', a.json)

if __name__ == '__main__': main()
