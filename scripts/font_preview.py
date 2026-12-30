#!/usr/bin/env python3
"""Render a 'choose your handwriting' sheet (PNG) using the SAME engine as the final answers.
usage: font_preview.py --out fonts.png [--name "Student Name"] [--ink blue] [--all] [--fonts kalam,caveat]"""
import argparse, os, subprocess, tempfile
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from hw_core import Pen, FONTS, FONT_INDEX, DEFAULT_PREVIEW

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--name', default='Your Name')
ap.add_argument('--ink', default='blue'); ap.add_argument('--all', action='store_true')
ap.add_argument('--fonts', default=''); ap.add_argument('--messiness', type=float, default=0.5)
a = ap.parse_args()

keys = [k for k in a.fonts.split(',') if k] or ([f[0] for f in FONTS] if a.all else DEFAULT_PREVIEW)
ROW = 78; W = 595; H = 70 + ROW * len(keys) + 30
tmp = tempfile.mkdtemp(); pdf = os.path.join(tmp, 'p.pdf')
c = canvas.Canvas(pdf, pagesize=(W, H))
c.setFillColor(Color(0.99, 0.99, 0.97)); c.rect(0, 0, W, H, stroke=0, fill=1)
c.setFillColor(Color(0.17, 0.34, 0.6)); c.rect(0, H - 46, W, 46, stroke=0, fill=1)
c.setFillColor(Color(1, 1, 1)); c.setFont('Helvetica-Bold', 16); c.drawString(20, H - 30, 'Choose your handwriting')
c.setFont('Helvetica', 10); c.drawRightString(W - 20, H - 29, 'reply with the number (e.g. 3)')
sample1 = 'Validation checks that the data is reasonable.'
sample2 = f'Area = 12 \u00d7 12 = 144 cm\u00b2     {a.name}'
for i, k in enumerate(keys):
    top = 56 + i * ROW
    # ruled lines
    c.setStrokeColor(Color(0.78, 0.85, 0.93)); c.setLineWidth(0.6)
    for ly in (top + 38, top + 62): c.line(14, H - ly, W - 14, H - ly)
    c.setFillColor(Color(0.17, 0.34, 0.6)); c.circle(26, H - (top + 12), 10, stroke=0, fill=1)
    c.setFillColor(Color(1, 1, 1)); c.setFont('Helvetica-Bold', 11); c.drawCentredString(26, H - (top + 16), str(i + 1))
    c.setFillColor(Color(0.25, 0.25, 0.25)); c.setFont('Helvetica-Bold', 9.5)
    c.drawString(44, H - (top + 11), FONT_INDEX[k][2])
    c.setFont('Helvetica', 8.5); c.setFillColor(Color(0.5, 0.5, 0.5))
    c.drawString(44 + 7 + c.stringWidth(FONT_INDEX[k][2], 'Helvetica-Bold', 9.5), H - (top + 11), '\u2013 ' + FONT_INDEX[k][3])
    pen = Pen(c, k, a.ink, 1.0, a.messiness, seed=11 + i); pen.page_h = H
    pen.text(44, top + 36, sample1); pen.text(44, top + 60, sample2)
c.showPage(); c.save()
base = os.path.splitext(a.out)[0]
subprocess.run(['pdftoppm', '-png', '-r', '120', '-singlefile', pdf, base], check=True)
print('wrote', base + '.png'); print('numbering:'); [print(f'  {i+1}. {FONT_INDEX[k][2]}  ({k})') for i, k in enumerate(keys)]
