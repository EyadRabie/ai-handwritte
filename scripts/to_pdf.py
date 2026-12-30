#!/usr/bin/env python3
"""Turn an uploaded worksheet that is not a PDF into a PDF (images -> PDF, docx/pptx/rtf -> PDF via LibreOffice).
usage: to_pdf.py input [output.pdf]"""
import os, subprocess, sys, shutil
from PIL import Image
src = sys.argv[1]; ext = os.path.splitext(src)[1].lower()
out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + '.pdf'
if ext in ('.png', '.jpg', '.jpeg', '.webp', '.bmp'):
    im = Image.open(src).convert('RGB'); w, h = im.size; scale = 595.0 / w
    im = im.resize((595, int(h * scale))); im.save(out, 'PDF', resolution=72.0)
elif ext in ('.docx', '.doc', '.pptx', '.rtf', '.odt'):
    soffice = '/mnt/skills/public/docx/scripts/office/soffice.py'
    cmd = ['python', soffice] if os.path.exists(soffice) else [shutil.which('soffice') or 'soffice']
    d = os.path.dirname(os.path.abspath(out))
    subprocess.run(cmd + ['--headless', '--convert-to', 'pdf', '--outdir', d, src], check=True)
    produced = os.path.join(d, os.path.splitext(os.path.basename(src))[0] + '.pdf')
    if produced != os.path.abspath(out): shutil.move(produced, out)
else: sys.exit('unsupported file type: ' + ext)
print('wrote', out)
