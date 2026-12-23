import { defineConfig } from "@playwright/test";

// 화면과 API를 먼저 띄운 뒤 실행한다. 설치된 Chrome을 쓰므로 브라우저를 따로 받지 않는다
export default defineConfig({
  testDir: "e2e",
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: process.env.BASE_URL ?? "http://127.0.0.1:3000",
    channel: "chrome",
    trace: "retain-on-failure",
  },
});
