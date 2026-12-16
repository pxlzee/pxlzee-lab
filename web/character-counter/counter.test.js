import { test } from "node:test";
import assert from "node:assert/strict";
import { countGraphemes, describeCount } from "./counter.js";

test("counts plain ASCII", () => {
  assert.equal(countGraphemes("hello"), 5);
  assert.equal(countGraphemes(""), 0);
});

test("counts emoji as one visible character, not UTF-16 units", () => {
  assert.equal("👨‍👩‍👧‍👦".length, 11); // the naive count
  assert.equal(countGraphemes("👨‍👩‍👧‍👦"), 1); // family emoji, ZWJ sequence
  assert.equal(countGraphemes("🇮🇩"), 1); // flag: two regional indicators
  assert.equal(countGraphemes("a👍🏽b"), 3); // skin-tone modifier joins its emoji
});

test("counts combining accents with their base letter", () => {
  assert.equal(countGraphemes("e\u0301"), 1); // e + combining acute
  assert.equal(countGraphemes("café"), 4);
});

test("describeCount reports remaining and status thresholds", () => {
  assert.deepEqual(describeCount("hi", 10), {
    count: 2, limit: 10, remaining: 8, status: "ok",
  });
  assert.equal(describeCount("123456789", 10).status, "warning"); // 90%
  assert.equal(describeCount("12345678901", 10).status, "over");
  assert.equal(describeCount("12345678901", 10).remaining, -1);
});

test("describeCount rejects a nonsense limit", () => {
  assert.throws(() => describeCount("x", 0), RangeError);
  assert.throws(() => describeCount("x", 2.5), RangeError);
});
