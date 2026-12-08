import { defineStore } from "pinia"

// Tracks open overlays (dialogs/side-sheets) and sidebar badge counts.
// `closeAllOverlays` is called from router.afterEach so navigation can never
// leave a modal stranded over the next screen (the QA #1 root-cause fix).
export const useUiStore = defineStore("ui", {
	state: () => ({
		openOverlays: [],
		badges: { leaves: 0, approvals: 0 },
		cmdkOpen: false,
		// Mobile nav drawer (below lg): the sidebar slides in over the content
		// instead of stacking above it. Closed on every navigation.
		mobileNavOpen: false,
	}),
	getters: {
		hasOverlay: (s) => s.openOverlays.length > 0,
	},
	actions: {
		open(id) {
			if (!this.openOverlays.includes(id)) this.openOverlays.push(id)
			return id
		},
		close(id) {
			this.openOverlays = this.openOverlays.filter((x) => x !== id)
		},
		closeAllOverlays() {
			this.openOverlays = []
			this.mobileNavOpen = false
		},
		toggleMobileNav() {
			this.mobileNavOpen = !this.mobileNavOpen
		},
		setBadge(key, n) {
			this.badges[key] = Number(n) || 0
		},
	},
})
