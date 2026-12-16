# Character counter (grapheme-aware)

Tuesday web/UI entry, 2026-12-15.

## Goal

Build a small, accessible character counter that counts what a person
actually sees. JavaScript's `string.length` counts UTF-16 code units, so
`"👨‍👩‍👧‍👦".length` is 11 and `"🇮🇩".length` is 4 — both are one visible
character. Counting that way makes limits feel broken the moment someone
types emoji.

## How it works

- `counter.js` — pure logic, no DOM. `countGraphemes()` uses
  `Intl.Segmenter` with `granularity: "grapheme"` (with a code-point
  fallback), and `describeCount(text, limit)` returns
  `{ count, limit, remaining, status }` where status is `ok`,
  `warning` (≥ 90% used), or `over`.
- `index.html` + `styles.css` — a textarea wired to that logic. The count
  is announced via `aria-live="polite"`, the field gets
  `aria-invalid="true"` past the limit, and colours are never the only
  signal (the text says how many characters are left or over).

## Run it

```sh
# tests (Node 18+)
node --test counter.test.js

# demo page — ES modules need http, not file://
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Result

5 tests pass, covering ASCII, ZWJ family emoji, flag emoji, skin-tone
modifiers, combining accents (`e` + U+0301 counts as one), the 90%
warning threshold, over-limit state, and invalid limits.

## Lesson

"Character" is a user-facing concept, not a storage unit. `.length`,
code points (`[...str].length`), and grapheme clusters give three
different answers for the same emoji — pick the one that matches what
the user sees, and keep that logic in a pure function so it can be
tested without a browser.
