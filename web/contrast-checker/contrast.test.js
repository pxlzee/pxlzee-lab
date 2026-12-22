import { test } from "node:test";
import assert from "node:assert/strict";
import {
  parseHex,
  relativeLuminance,
  contrastRatio,
  verdict,
  describeContrast,
} from "./contrast.js";

const close = (actual, expected, eps = 0.01) =>
  assert.ok(Math.abs(actual - expected) < eps, `${actual} !~= ${expected}`);

test("parseHex accepts short and long forms, with or without #", () => {
  assert.deepEqual(parseHex("#fff"), { r: 255, g: 255, b: 255 });
  assert.deepEqual(parseHex("0a1B2c"), { r: 10, g: 27, b: 44 });
  assert.deepEqual(parseHex(" #123456 "), { r: 0x12, g: 0x34, b: 0x56 });
});

test("parseHex rejects invalid input", () => {
  assert.throws(() => parseHex("#12345"), RangeError);
  assert.throws(() => parseHex("not-a-colour"), RangeError);
  assert.throws(() => parseHex(0xffffff), TypeError);
});

test("luminance is 0 for black and 1 for white", () => {
  close(relativeLuminance("#000000"), 0, 1e-9);
  close(relativeLuminance("#ffffff"), 1, 1e-9);
});

test("black on white is the maximum ratio, 21:1", () => {
  close(contrastRatio("#000000", "#ffffff"), 21, 1e-9);
});

test("identical colours give 1:1 and the ratio is symmetric", () => {
  close(contrastRatio("#336699", "#336699"), 1, 1e-9);
  close(
    contrastRatio("#123456", "#fedcba"),
    contrastRatio("#fedcba", "#123456"),
    1e-12,
  );
});

test("the classic AA boundary greys on white", () => {
  // #767676 is the lightest grey that still passes AA for body text on white.
  const pass = describeContrast("#767676", "#ffffff");
  close(pass.ratio, 4.54);
  assert.equal(pass.aaNormal, true);

  // One step lighter, #777777, drops below 4.5 but still passes for large text.
  const fail = describeContrast("#777777", "#ffffff");
  close(fail.ratio, 4.48);
  assert.equal(fail.aaNormal, false);
  assert.equal(fail.aaLarge, true);
});

test("verdict thresholds follow WCAG AA/AAA", () => {
  assert.deepEqual(verdict(2.99), {
    aaNormal: false, aaLarge: false, aaaNormal: false, aaaLarge: false,
  });
  assert.deepEqual(verdict(7), {
    aaNormal: true, aaLarge: true, aaaNormal: true, aaaLarge: true,
  });
});
