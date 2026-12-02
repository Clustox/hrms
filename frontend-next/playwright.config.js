import { defineConfig, devices } from "@playwright/test"

// Task 4 E2E runs against `vite dev` (no backend) — the behaviors under test are
// pure client-side. Authenticated, backend-backed specs (Home/approvals) add a
// storage-state global-setup in a later task.
export default defineConfig({
	testDir: "./e2e",
	timeout: 30000,
	expect: { timeout: 7000 },
	fullyParallel: false,
	retries: 0,
	reporter: [["list"]],
	use: {
		baseURL: "http://localhost:8081",
		headless: true,
		trace: "off",
	},
	projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
	webServer: {
		command: "npm run dev",
		url: "http://localhost:8081",
		reuseExistingServer: true,
		timeout: 60000,
	},
})
