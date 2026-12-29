import { useUiStore } from "@/stores/ui"

// Registers an overlay id with the ui store so router.afterEach can dismiss it on
// navigation. Declarative overlays (Dialog/SideSheet) call this via their lifecycle.
let seq = 0

export function useOverlay() {
	let ui = null
	try {
		ui = useUiStore()
	} catch (e) {
		ui = null
	}
	return {
		register: (id = `ov-${++seq}`) => {
			ui?.open(id)
			return id
		},
		release: (id) => ui?.close(id),
	}
}
