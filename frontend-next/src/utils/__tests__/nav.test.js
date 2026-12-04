import { describe, it, expect } from "vitest"
import { appUrl } from "@/utils/nav"

// Under Vitest, import.meta.env.DEV is true, so APP_BASE resolves to "/" (the dev base).
// These assertions pin the path-composition logic; the prod base ("/hrms") is injected at
// build time via VITE_ROUTER_BASE and shares this same code path.
describe("appUrl", () => {
	it("returns an absolute in-app path for a leading-slash route", () => {
		expect(appUrl("/home")).toBe("/home")
	})
	it("adds a leading slash when the route omits it", () => {
		expect(appUrl("home")).toBe("/home")
	})
	it("maps the root route to /", () => {
		expect(appUrl("/")).toBe("/")
	})
	it("defaults to / when given nothing", () => {
		expect(appUrl()).toBe("/")
	})
})
