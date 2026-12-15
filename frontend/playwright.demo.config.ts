import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./demo",
  timeout: 118_000,
  workers: 1,
  retries: 0,
  reporter: "line",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: process.env.E2E_BASE_URL || "http://localhost:8080",
    launchOptions: { slowMo: 280 },
    video: { mode: "on", size: { width: 1440, height: 900 } },
    viewport: { width: 1440, height: 900 },
  },
  outputDir: "demo-video-output",
});
