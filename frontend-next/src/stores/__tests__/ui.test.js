import { setActivePinia, createPinia } from "pinia"
import { describe, it, expect, beforeEach } from "vitest"
import { useUiStore } from "@/stores/ui"

beforeEach(() => setActivePinia(createPinia()))

describe("ui store — mobile nav drawer", () => {
	it("starts closed", () => {
		expect(useUiStore().mobileNavOpen).toBe(false)
	})

	it("toggleMobileNav flips the drawer open and shut", () => {
		const ui = useUiStore()
		ui.toggleMobileNav()
		expect(ui.mobileNavOpen).toBe(true)
		ui.toggleMobileNav()
		expect(ui.mobileNavOpen).toBe(false)
	})

	it("closeAllOverlays also closes the mobile drawer (so navigation dismisses it)", () => {
		const ui = useUiStore()
		ui.toggleMobileNav()
		ui.open("some-sheet")
		ui.closeAllOverlays()
		expect(ui.mobileNavOpen).toBe(false)
		expect(ui.hasOverlay).toBe(false)
	})
})
