"""Shared handwriting engine: font registry, ink colours and the 'Pen' that draws
slightly imperfect letters with reportlab. Used by font_preview.py and handwrite.py."""
import os, math, random
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fontTools.ttLib import TTFont as FT
from fontTools.pens.boundsPen import BoundsPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, '..', 'assets', 'fonts'))

# key, file, display name, short description
FONTS = [
    ('kalam',               'Kalam-Regular.ttf',            'Kalam',                 'neat everyday handwriting'),
    ('patrick-hand',        'PatrickHand-Regular.ttf',      'Patrick Hand',          'tidy school print'),
    ('caveat',              'Caveat-Regular.ttf',           'Caveat',                'quick, slanted, joined-up'),
    ('indie-flower',        'IndieFlower-Regular.ttf',      'Indie Flower',          'round and friendly'),
    ('architects-daughter', 'ArchitectsDaughter-Regular.ttf', 'Architects Daughter', 'engineer-style print'),
    ('reenie-beanie',       'ReenieBeanie.ttf',             'Reenie Beanie',         'fast, messy pen'),
    ('nanum-pen',           'NanumPenScript-Regular.ttf',   'Nanum Pen',             'thin, rushed scribble'),
    ('zeyada',              'Zeyada.ttf',                   'Zeyada',                'flowing cursive'),
    ('handlee',             'Handlee-Regular.ttf',          'Handlee',               'relaxed, slightly bold'),
    ('shadows-into-light',  'ShadowsIntoLight.ttf',         'Shadows Into Light',    'thin marker print'),
    ('covered-by-your-grace','CoveredByYourGrace.ttf',      'Covered By Your Grace', 'loose pen scrawl'),
]
DEFAULT_PREVIEW = [f[0] for f in FONTS[:8]]
FONT_INDEX = {f[0]: f for f in FONTS}

INKS = {
    'blue':      (0.08, 0.13, 0.45),
    'dark-blue': (0.05, 0.08, 0.30),
    'black':     (0.10, 0.10, 0.14),
    'pencil':    (0.33, 0.33, 0.36),
    'red':       (0.70, 0.08, 0.08),
}
TARGET_XH = 6.6   # pt: x-height used for size 1.0, so every font looks equally big

_registered = {}
_metrics = {}

def ink_rgb(ink):
    if isinstance(ink, (tuple, list)): return tuple(ink)
    if ink in INKS: return INKS[ink]
    if isinstance(ink, str) and ink.startswith('#') and len(ink) == 7:
        return tuple(int(ink[i:i+2], 16) / 255 for i in (1, 3, 5))
    raise ValueError(f'unknown ink {ink!r}; use one of {list(INKS)} or #rrggbb')

def register(key):
    if key not in FONT_INDEX:
        raise ValueError(f'unknown font {key!r}; choose from {[f[0] for f in FONTS]}')
    if key in _registered: return _registered[key]
    path = os.path.join(FONT_DIR, FONT_INDEX[key][1])
    name = 'HW_' + key
    pdfmetrics.registerFont(TTFont(name, path))
    ft = FT(path); cmap = ft.getBestCmap(); upm = ft['head'].unitsPerEm
    gs = ft.getGlyphSet(); bp = BoundsPen(gs); gs[cmap[ord('x')]].draw(bp)
    _metrics[key] = {'xh': bp.bounds[3] / upm, 'cmap': set(cmap.keys())}
    _registered[key] = name
    return name

FALLBACK = {'×': 'x', '÷': '/', '≤': '<=', '≥': '>=', '≠': '!=', '≈': '~', '−': '-', '–': '-', '—': '-',
            '’': "'", '‘': "'", '“': '"', '”': '"', '…': '...', '•': '-', '→': '->', '✓': 'v', '²': '^2', '³': '^3', '°': ' deg', '½': '1/2', '£': 'GBP ', '€': 'EUR '}

class Pen:
    def __init__(self, canvas, font='kalam', ink='blue', size=1.0, messiness=0.5, seed=7):
        self.c = canvas; self.key = font; self.fname = register(font)
        self.rgb = ink_rgb(ink); self.mult = size; self.m = max(0.0, min(1.0, messiness))
        self.rnd = random.Random(seed); self.page_h = 842.0
        self.cmap = _metrics[font]['cmap']; self.xh = _metrics[font]['xh']

    # ---- sizes / measuring
    def base_size(self, mult=None):
        return TARGET_XH * (mult if mult is not None else self.mult) / self.xh

    def clean(self, text):
        out = []
        for ch in text:
            if ord(ch) in self.cmap or ch == ' ': out.append(ch)
            else: out.append(FALLBACK.get(ch, '?'))
        return ''.join(out)

    def width(self, text, mult=None):
        s = self.base_size(mult); text = self.clean(text)
        return sum(pdfmetrics.stringWidth(ch, self.fname, s) * 1.01 + 0.12 for ch in text.replace('<-', 'XX'))

    # ---- drawing (y values are measured from the TOP of the page, in points)
    def text(self, x, base_top, text, mult=None, slope=0.0):
        """Draw text with its baseline at base_top; returns the x where it ended."""
        c = self.c; s = self.base_size(mult); text = self.clean(text)
        base = self.page_h - base_top; x0 = x; r = self.rnd; m = self.m
        i = 0
        while i < len(text):
            if text.startswith('<-', i):
                x += 1.5 + self.arrow(x, base, s) + 1.5; i += 2; continue
            ch = text[i]; w = pdfmetrics.stringWidth(ch, self.fname, s)
            if ch != ' ':
                c.saveState()
                c.translate(x, base + r.uniform(-0.9, 0.9) * m + slope * (x - x0))
                c.rotate(r.uniform(-4.5, 4.5) * m)
                t = c.beginText(0, 0); t.setFont(self.fname, s * r.uniform(1 - 0.09 * m, 1 + 0.11 * m))
                t.setTextRenderMode(2); c.setLineWidth(0.12 + 0.07 * s / 13)
                sh = r.uniform(0, 0.22) * m
                col = tuple(min(1, v + sh) for v in self.rgb)
                c.setFillColorRGB(*col); c.setStrokeColorRGB(*col)
                t.textOut(ch); c.drawText(t); c.restoreState()
            x += w * r.uniform(1 - 0.06 * m, 1 + 0.1 * m) + r.uniform(-0.3, 0.8) * m
            i += 1
        return x

    def _stroke(self, width=1.1):
        self.c.setStrokeColorRGB(*self.rgb); self.c.setLineWidth(width)
        self.c.setLineCap(1); self.c.setLineJoin(1)

    def arrow(self, x, base, s):
        w = s * 0.95; r = self.rnd; m = self.m; j = lambda: r.uniform(-0.4, 0.4) * m
        c = self.c; c.saveState(); self._stroke(0.9)
        y = base + s * 0.28
        c.line(x + w, y + j(), x + 1, y + j())
        c.line(x + 1, y, x + s * 0.36, y + s * 0.2 + j()); c.line(x + 1, y, x + s * 0.36, y - s * 0.2 + j())
        c.restoreState(); return w + 2

    def tick(self, cx, cy_top, size=12):
        r = self.rnd; m = self.m; j = lambda a=0.7: r.uniform(-a, a) * m
        x, y = cx - size / 2 + j(), self.page_h - cy_top + 1 + j()
        c = self.c; c.saveState(); self._stroke(1.3)
        p = c.beginPath(); p.moveTo(x, y + 1.5)
        p.lineTo(x + size * 0.3 + j(0.4), y - size * 0.38 + j(0.4))
        p.lineTo(x + size * 1.04 + j(0.8), y + size * 0.75 + j(0.8))
        c.drawPath(p, stroke=1, fill=0); c.restoreState()

    def circle(self, cx, cy_top, w, h):
        """Wobbly hand-drawn ellipse (for circling a multiple-choice option)."""
        r = self.rnd; m = self.m; c = self.c; cy = self.page_h - cy_top
        c.saveState(); self._stroke(1.1)
        p = c.beginPath(); n = 40; start = r.uniform(0, 6.28)
        for k in range(n + 6):
            a = start + 2 * math.pi * k / n
            rad = 1 + r.uniform(-0.03, 0.03) * (1 + m) + 0.025 * (k / n)
            px, py = cx + (w / 2) * rad * math.cos(a), cy + (h / 2) * rad * math.sin(a)
            p.moveTo(px, py) if k == 0 else p.lineTo(px, py)
        c.drawPath(p, stroke=1, fill=0); c.restoreState()
