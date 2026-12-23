import assert from "node:assert/strict";
import { test } from "node:test";

import { formatMoney, formatRisk, formatTime, quantile } from "./format.ts";

test("확률은 0%나 100%로 보이지 않는다", () => {
  assert.equal(formatRisk(0.00001), "0.1% 미만");
  assert.equal(formatRisk(0.99999), "99.9% 초과");
  assert.equal(formatRisk(0.0136), "1.4%");
  assert.equal(formatRisk(0.876), "88%");
  assert.equal(formatRisk(0.996), "99.6%");
});

test("시각은 받은 그대로 보여준다", () => {
  assert.equal(formatTime("2025-12-30T23:40:00"), "12월 30일 23:40");
});

test("금액은 센트까지 보여준다", () => {
  assert.equal(formatMoney(1234.5), "$1,234.50");
});

test("분위수", () => {
  assert.equal(quantile([3, 1, 2], 0.5), 2);
  assert.equal(quantile([0, 10], 0.1), 1);
  assert.equal(quantile([7], 0.9), 7);
});
