import assert from "node:assert/strict";
import { test } from "node:test";

import { formatClock, formatDay, formatMoney, formatRisk, formatTime, logitPosition } from "./format.ts";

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

test("목록에는 날짜와 시각을 따로 쓴다", () => {
  assert.equal(formatDay("2025-12-03T05:04:00"), "12/3");
  assert.equal(formatClock("2025-12-03T05:04:00"), "05:04");
});

test("확률 눈금은 가운데가 50%이고 끝을 벗어나지 않는다", () => {
  assert.equal(Math.round(logitPosition(0.5)), 50);
  assert.equal(logitPosition(0), 0);
  assert.equal(Math.round(logitPosition(1)), 100);
  assert.ok(logitPosition(0.999) - logitPosition(0.99) > 5);
});
