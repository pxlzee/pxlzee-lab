# WCAG contrast checker

Tuesday web/UI entry, 2026-12-22.

## Goal

After fixing contrast issues found while auditing a portfolio site, I wanted
the check itself in my own toolbox instead of relying on memory or an online
tool. This is a small component that takes a text colour and a background
colour, computes the WCAG 2.x contrast ratio, and reports pass/fail for the
AA and AAA levels, for both normal and large text.

## How it works

- `contrast.js` — pure logic, no DOM. `parseHex()` accepts `#rgb` and
  `#rrggbb` (with or without `#`) and rejects anything else.
  `relativeLuminance()` linearises each sRGB channel
  (`c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4`) and weights them
  `0.2126 / 0.7152 / 0.0722`. `contrastRatio()` is
  `(lighter + 0.05) / (darker + 0.05)`, and `verdict()` applies the
  thresholds: AA normal ≥ 4.5, AA large ≥ 3, AAA normal ≥ 7, AAA large ≥ 4.5.
- `index.html` + `styles.css` — two colour fields (native colour picker kept
  in sync with a hex text input), a live preview, the ratio announced via
  `aria-live="polite"`, and pass/fail badges that say "Pass"/"Fail" in text,
  never colour alone. Invalid hex shows an error instead of breaking.

## Run it

```sh
# tests (Node 18+)
node --test contrast.test.js

# demo page — ES modules need http, not file://
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Result

7 tests pass, covering hex parsing (short/long/invalid), luminance endpoints
(black 0, white 1), the 21:1 maximum, symmetry, the classic AA boundary
greys on white (`#767676` ≈ 4.54 passes AA normal, `#777777` ≈ 4.48 fails
AA normal but passes AA large), and the verdict thresholds.

## Lesson

Contrast is not about how different two colours *look* in the picker — it is
luminance after gamma linearisation, so a single hex step (`#767676` →
`#777777`) can cross the AA line. Keeping the maths in a pure module made
that boundary testable without a browser, and the UI only has to render what
the logic already decided.
