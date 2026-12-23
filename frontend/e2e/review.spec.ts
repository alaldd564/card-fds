import { expect, test } from "@playwright/test";

const PHONE = { width: 375, height: 812 };

test("경보를 열면 확률, 의심 사유, 지난 거래가 보인다", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "왼쪽에서 거래를 고르세요" })).toBeVisible();
  await page.locator(".rows button").first().click();
  await expect(page).toHaveURL(/\?tx=/);
  await expect(page.getByRole("region", { name: "판정" })).toContainText("경보");
  await expect(page.locator(".reasons li").first()).toBeVisible();
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("heading", { name: "왼쪽에서 거래를 고르세요" })).toBeVisible();
});

test("방향키로 다음 거래를 연다", async ({ page }) => {
  await page.goto("/");
  const rows = page.locator(".rows button");
  await rows.nth(0).click();
  await page.keyboard.press("ArrowDown");
  await expect(rows.nth(1)).toBeFocused();
  await expect(rows.nth(1)).toHaveAttribute("aria-current", "true");
});

test("직접 입력한 거래를 평가하고, 값을 고치면 이전 결과를 지운다", async ({ page }) => {
  await page.goto("/?tx=new");
  await page.getByRole("button", { name: "확률 계산" }).click();
  await expect(page.getByRole("region", { name: "판정" })).toContainText("경보");
  await page.getByLabel("금액(달러)").fill("5");
  await expect(page.getByRole("region", { name: "판정" })).toHaveCount(0);
  await page.getByRole("button", { name: "확률 계산" }).click();
  await expect(page.getByRole("region", { name: "판정" })).toContainText("통과");
});

test("API가 멈추면 이유를 알리고 다시 시도할 수 있다", async ({ page }) => {
  await page.route("**/api/transactions/*", (route) => route.fulfill({ status: 502, json: {} }));
  await page.goto("/");
  await page.locator(".rows button").first().click();
  await expect(page.locator(".failure")).toContainText("점수 API가 응답하지 않습니다");
  await page.unroute("**/api/transactions/*");
  await page.getByRole("button", { name: "다시 시도" }).click();
  await expect(page.getByRole("region", { name: "판정" })).toBeVisible();
});

test("없는 거래는 찾을 수 없다고 알린다", async ({ page }) => {
  await page.goto("/?tx=nope");
  await expect(page.locator(".failure")).toContainText("거래를 찾을 수 없습니다");
});

test("휴대폰에서 가로로 넘치지 않고, 목록으로 돌아오면 보던 자리다", async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.goto("/");
  await page.locator(".rows button").nth(20).scrollIntoViewIfNeeded();
  const before = await page.evaluate(() => window.scrollY);
  await page.locator(".rows button").nth(20).click();
  await expect(page.locator(".map")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(PHONE.width);
  await page.getByRole("button", { name: "목록으로" }).click();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBe(before);
});
