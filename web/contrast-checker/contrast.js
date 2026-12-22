// Pure WCAG 2.x contrast logic — no DOM, so it can be unit-tested in Node.

/** Parse "#rgb", "rgb", "#rrggbb" or "rrggbb" into { r, g, b } (0-255). */
export function parseHex(input) {
  if (typeof input !== "string") {
    throw new TypeError(`hex colour must be a string, got ${typeof input}`);
  }
  const hex = input.trim().replace(/^#/, "");
  if (/^[0-9a-fA-F]{3}$/.test(hex)) {
    const [r, g, b] = [...hex].map((ch) => parseInt(ch + ch, 16));
    return { r, g, b };
  }
  if (/^[0-9a-fA-F]{6}$/.test(hex)) {
    return {
      r: parseInt(hex.slice(0, 2), 16),
      g: parseInt(hex.slice(2, 4), 16),
      b: parseInt(hex.slice(4, 6), 16),
    };
  }
  throw new RangeError(`invalid hex colour: ${JSON.stringify(input)}`);
}

// sRGB channel (0-255) -> linear-light value, per the WCAG definition.
function linearise(channel) {
  const c = channel / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

/** Relative luminance of a hex colour, 0 (black) to 1 (white). */
export function relativeLuminance(hex) {
  const { r, g, b } = parseHex(hex);
  return 0.2126 * linearise(r) + 0.7152 * linearise(g) + 0.0722 * linearise(b);
}

/** Contrast ratio between two hex colours, from 1 (identical) to 21. */
export function contrastRatio(foreground, background) {
  const a = relativeLuminance(foreground);
  const b = relativeLuminance(background);
  const [lighter, darker] = a >= b ? [a, b] : [b, a];
  return (lighter + 0.05) / (darker + 0.05);
}

/** WCAG pass/fail verdicts for a contrast ratio. */
export function verdict(ratio) {
  return {
    aaNormal: ratio >= 4.5, // body text
    aaLarge: ratio >= 3, // >= 18pt, or 14pt bold
    aaaNormal: ratio >= 7,
    aaaLarge: ratio >= 4.5,
  };
}

/** One-call summary used by the demo page. */
export function describeContrast(foreground, background) {
  const ratio = contrastRatio(foreground, background);
  return { ratio, rounded: Math.round(ratio * 100) / 100, ...verdict(ratio) };
}
