import { defineStore } from "pinia"

// Tracks open overlays (dialogs/side-sheets) and sidebar badge counts.
// `closeAllOverlays` is called from router.afterEach so navigation can never
// leave a modal stranded over the next screen (the QA #1 root-cause fix).
export const useUiStore = defineStore("ui", {
	state: () => ({
		openOverlays: [],
		badges: { leaves: 0, approvals: 0 },
		cmdkOpen: false,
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
		},
		setBadge(key, n) {
			this.badges[key] = Number(n) || 0
		},
	},
})
