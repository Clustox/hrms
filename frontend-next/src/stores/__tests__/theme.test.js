import { setActivePinia, createPinia } from "pinia"
import { describe, it, expect, beforeEach, vi } from "vitest"
import { useThemeStore } from "@/stores/theme"

beforeEach(() => {
	setActivePinia(createPinia())
	try {
		localStorage.clear()
	} catch (e) {}
})

describe("theme store", () => {
	it("toggle flips light<->dark and persists to localStorage", () => {
		const t = useThemeStore()
		t.theme = "light"
		t.toggle()
		expect(t.theme).toBe("dark")
		expect(localStorage.getItem("people-theme")).toBe("dark")
		t.toggle()
		expect(t.theme).toBe("light")
		expect(localStorage.getItem("people-theme")).toBe("light")
	})

	it("init falls back to prefers-color-scheme when storage throws, without throwing", () => {
		vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
			throw new Error("storage blocked")
		})
		window.matchMedia = vi.fn().mockReturnValue({ matches: true }) // prefers dark
		const t = useThemeStore()
		expect(() => t.init()).not.toThrow()
		expect(t.theme).toBe("dark")
		vi.restoreAllMocks()
	})
})
