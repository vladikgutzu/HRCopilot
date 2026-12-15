import { defineConfig, devices } from "@playwright/test";
export default defineConfig({
  testDir:"./e2e", timeout:30_000, retries:0,
  use:{baseURL:process.env.E2E_BASE_URL||"http://localhost:8080",trace:"retain-on-failure"},
  projects:[{name:"chromium",use:{...devices["Desktop Chrome"]}},{name:"mobile",use:{...devices["Pixel 7"]}}],
});
