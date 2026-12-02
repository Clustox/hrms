import { defineStore } from "pinia"

const KEY = "people-theme"

function apply(theme) {
	try {
		document.documentElement.setAttribute("data-theme", theme)
	} catch (e) {
		/* no document (SSR/test without jsdom) */
	}
}

function prefersDark() {
	try {
		return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches)
	} catch (e) {
		return false
	}
}

export const useThemeStore = defineStore("theme", {
	state: () => ({ theme: "light" }),
	actions: {
		// Resolve initial theme: saved preference, else OS preference, else light.
		// Every storage/matchMedia access is guarded so a locked-down browser never crashes boot.
		init() {
			let theme = "light"
			try {
				const saved = localStorage.getItem(KEY)
				if (saved === "light" || saved === "dark") {
					theme = saved
				} else if (prefersDark()) {
					theme = "dark"
				}
			} catch (e) {
				if (prefersDark()) theme = "dark"
			}
			this.theme = theme
			apply(theme)
		},
		set(theme) {
			this.theme = theme === "dark" ? "dark" : "light"
			try {
				localStorage.setItem(KEY, this.theme)
			} catch (e) {}
			apply(this.theme)
		},
		toggle() {
			this.set(this.theme === "dark" ? "light" : "dark")
		},
	},
})
