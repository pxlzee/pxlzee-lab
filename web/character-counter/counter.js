// Count what a person sees, not UTF-16 code units.
// "👨‍👩‍👧‍👦".length is 11, but it is one visible character (a grapheme cluster).
// Intl.Segmenter with grapheme granularity gives the human count.

const segmenter =
  typeof Intl !== "undefined" && Intl.Segmenter
    ? new Intl.Segmenter(undefined, { granularity: "grapheme" })
    : null;

export function countGraphemes(text) {
  if (!text) return 0;
  if (segmenter) return [...segmenter.segment(text)].length;
  // Fallback for very old runtimes: code points (still better than .length,
  // though ZWJ emoji sequences will count as more than one).
  return [...text].length;
}

/**
 * Describe a text against a character limit.
 * Status: "ok" | "warning" (>= 90% used) | "over" (past the limit).
 */
export function describeCount(text, limit) {
  if (!Number.isInteger(limit) || limit <= 0) {
    throw new RangeError("limit must be a positive integer");
  }
  const count = countGraphemes(text ?? "");
  const remaining = limit - count;
  const status = remaining < 0 ? "over" : count >= limit * 0.9 ? "warning" : "ok";
  return { count, limit, remaining, status };
}
