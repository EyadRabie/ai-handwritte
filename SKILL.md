---
name: "ai-handwritte"
description: Solve homework, worksheets, quizzes, practice exams and past-paper questions from an uploaded PDF, screenshot/image or Word file, then write the answers onto the file itself in a realistic human handwriting font (not typed text). ALWAYS shows the user a preview sheet of several handwriting fonts to choose from BEFORE solving anything. Use this whenever the user uploads questions or an answer sheet and asks to solve / answer / complete it, "write the answers on the pdf", "handwritten", "human font", "realistic handwriting", "fill in the lines", "do my homework by hand" - even if they never say the word skill.
---

# Handwritten Homework Solver

Solve the questions in an uploaded file like a good subject teacher, then write the answers on the file in
handwriting that looks real: slightly wobbly baseline, letter size/tilt variation, ink-shade variation, hand-drawn
ticks and arrows. Everything runs from the scripts in `scripts/`; fonts are bundled in `assets/fonts/`.

## The workflow (do the steps in order)

### 1. Look at what was uploaded
- Find the files in `/mnt/user-data/uploads`. Read every question: PDF text, scanned pages, screenshots (the user
  may send questions as images and a separate blank answer-sheet PDF - match them by question number).
- Not a PDF? `python scripts/to_pdf.py input [output.pdf]` (images, docx, pptx, rtf).
- If the PDF has no usable questions at all (blank sheet and no screenshots), ask the user for them.

### 2. Font choice FIRST - never solve before this
Make the preview sheet (it is drawn with the same engine as the final answers, so it is exactly what they will get):

```bash
python scripts/font_preview.py --out /mnt/user-data/outputs/font_choices.png --name "<student name if known>"
```
It shows 8 numbered fonts (add `--all` for 11, `--fonts kalam,caveat` for a custom set). Present the PNG with
`present_files`, then ask in ONE short message: which number, ink colour (blue / black / pencil, default blue),
and neat vs messy (default medium). Then stop and wait - do not solve or write anything until they reply.
If the user already picked a font earlier in this same conversation, reuse it and say so in one line instead of asking again.
Font keys: kalam, patrick-hand, caveat, indie-flower, architects-daughter, reenie-beanie, nanum-pen, zeyada,
handlee, shadows-into-light, covered-by-your-grace.

### 3. Find where answers go
```bash
python scripts/find_lines.py input.pdf --json /tmp/lines.json --preview /tmp/prev --grid
```
- Finds dotted lines and underscores, in the text layer AND on scanned/image pages. Every line gets an id like
  `p3-l5` (page 3, 5th line from the top) with `x0, x1, y`, plus `label` (e.g. "1" or "Validation check") and
  `after` (e.g. "[3]" marks) when the PDF has a text layer.
- **Look at the preview PNGs** (red bars + ids; blue grid in points) to map each question to its line ids.
  Ignore stray detections (header rules, extra lines below the marks). Use `--solid` to also list solid rules.
- Answer spots that are not lines (tick boxes, table cells, circles, blank areas) are placed by coordinates read
  off the grid: `y` is measured from the top of the page in points.

### 4. Solve like a teacher
- Match depth to the marks: roughly one distinct point per mark; 1 mark = a word or short phrase, 3-4 marks = 2-3
  sentences, 6 marks = a short structured paragraph covering both sides if asked to "discuss/compare".
- Use the exam board's wording and conventions (IGCSE/Cambridge pseudocode, command words) - see
  `references/conventions.md`. Show working for calculations (one step per line, units on the answer).
- Fit the space: count the lines available (and the mark brackets at the end of the last line). Shorten instead of
  squeezing. Never write over the printed marks like `[3]`.
- Where a question is ambiguous or the mark scheme could accept two answers, pick the standard one and mention it
  briefly in your final message. Never invent facts to look sure.
- Be honest about what cannot be done by hand: questions that ask for screenshots of software, running code,
  reading an unreadable scan. Say so; do not fabricate evidence.
- Only write the student's name where the paper asks for it, and only if the user has told you their name.

### 5. Write the answers
Create `answers.json` (full schema in the docstring of `scripts/handwrite.py`, examples in `references/conventions.md`):
```json
{"items": [
  {"line": "p2-l1", "text": "Router"},
  {"para": ["p3-l1","p3-l2","p3-l3"], "text": "A longer answer that wraps over these lines..."},
  {"code": ["p4-l1","p4-l2","p4-l3"], "rows": [[0,"INPUT x"],[1,"IF x > 0 THEN"],[0,"ENDIF"]]},
  {"tick": {"page": 2, "x": 413.3, "y": 189.4}},
  {"circle": {"page": 5, "x": 300, "y": 270, "w": 70, "h": 18}},
  {"at": {"page": 1, "x": 130, "y": 470}, "text": "free text, y = baseline"}
]}
```
```bash
python scripts/handwrite.py input.pdf answers.json /mnt/user-data/outputs/<name>_Answered.pdf \
    --lines /tmp/lines.json --font <key> --ink <blue|black|pencil|#rrggbb> --messiness 0.5
```
Add `--dry-run` first if unsure: it reports any answer that does not fit before anything is written. `dx` shifts an
answer to the right past a printed label. The script shrinks text up to 20% to fit, then refuses and names the item
to shorten.

### 6. Check every page with your own eyes, then deliver
`pdftoppm -r 80 -png out.pdf /tmp/check`, view each page that has writing. Look for: answer on the wrong line,
text running into `[n]` marks or margins, ticks outside their cell, pseudocode indentation, anything unreadable.
Fix and re-run until clean, then `present_files` the PDF. Final message: short list of the answers by question, any
judgement calls, and an offer to change font/ink/neatness (re-running is quick). Mention anything left blank and why.

## Gotchas learned the hard way
- Merge with `qpdf --overlay` (done by `handwrite.py`). `pypdf.merge_page` silently drops the page background on
  some scanned/image PDFs and leaves only the handwriting on blank paper; it is only a fallback.
- Pages made of a flattened image have no text layer: `find_lines.py` handles them by pixel analysis, which also
  catches dotted lines inside a mixed page (text layer + embedded picture).
- Several fonts lack symbols (x-multiplication sign, squared, arrows, <=). The engine substitutes safely and
  draws `<-` as a hand-drawn arrow; write assignment as `<-` in pseudocode.
- Dotted lines with a label ("1 ......", "Reason ......") start after the label; `x0` already skips it.
- Answer lines in one question may continue on the next page (ids differ per page) - split the text yourself.
- Keep `font`, `ink` and `messiness` the same across all pages of one document so it looks like one writer.
