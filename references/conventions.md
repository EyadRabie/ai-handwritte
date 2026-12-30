# Conventions and examples

## Contents
1. Cambridge IGCSE pseudocode cheat-sheet
2. Answer-writing patterns by command word
3. answers.json recipes
4. Troubleshooting

## 1. Cambridge IGCSE pseudocode (0478 / 0417 style)
```
INPUT Name                  OUTPUT "text", Value       Total <- Total + Number     (assignment is an arrow, write <-)
IF Mark >= 50 THEN          WHILE Count < 10 DO        REPEAT                       CASE OF Choice
   OUTPUT "Pass"               Count <- Count + 1         INPUT x                      1 : OUTPUT "One"
ELSE                        ENDWHILE                   UNTIL x > 0                     2 : OUTPUT "Two"
   OUTPUT "Fail"                                                                       OTHERWISE OUTPUT "Invalid"
ENDIF                                                                               ENDCASE
```
- Keywords in CAPITALS, variables in CamelCase, indent bodies by one level (code rows use `[level, text]`).
- Validation loop pattern: input first, `WHILE bad DO OUTPUT "Invalid"  INPUT again ENDWHILE` (or REPEAT ... UNTIL good).
- Count/total/average: initialise to 0 before the loop, update inside, output after; guard division by zero.
- Use the exact strings the question gives ("Far Away", "Invalid Side") and the exact variable names it names.
- Comparison operators: `=  <>  <  >  <=  >=`; boolean: `AND  OR  NOT`.

## 2. Answer-writing patterns
- State / Give / Name / Identify (1 mark each): the term only, no explanation.
- Describe: what it is or does, 1 point per mark. Explain: point + "because/so that" reason.
- Compare / Discuss: cover BOTH sides (advantages and disadvantages; similarities and differences) and use the scenario.
- Calculations: formula, substitution, result with units, e.g. `15000 x 16 = 240000 bits`, `240000 / 8 = 30000 bytes`.
- Validation checks: range, length, type, format, presence, lookup, check digit. Verification: double entry, visual check.
- Tick tables: one tick per row unless told otherwise.

## 3. answers.json recipes
Short answer on a labelled line (skip the label with `dx`):
`{"line": "p5-l8", "text": "Format check", "dx": 90}`

Two items sharing a line block (1. ... 2. ...): give each its own `para` with its own line ids.

Tick table: read cell centres from the `--grid` preview; each tick `{"tick": {"page": 2, "x": 354.5, "y": 189.4}}`.

Pseudocode block: one `code` item, ids in order, rows `[indent_level, "text"]`; max 8 levels of 16 pt.

## 4. Troubleshooting
- "does not fit": shorten the text or use more lines; do not lower `--size` below ~0.85.
- Writing sits too high/low on image pages: check the preview; lines are detected within 0.3 pt, so a mismatch means
  the wrong id was used.
- Missing line ids: some pages draw lines as vector rules, not dots - run `find_lines.py --solid` and use those ids,
  or place by coordinates with `at`.
- Output looks blank except handwriting: the background was dropped by a merge; re-run `handwrite.py` with qpdf installed.
