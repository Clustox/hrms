// Tiny pub/sub so the data layer can surface errors as toasts without importing UI.
// The ToastHost (Task 5) subscribes; until then emits are harmless no-ops.
const listeners = new Set()

export const toastBus = {
	on(fn) {
		listeners.add(fn)
		return () => listeners.delete(fn)
	},
	emit(toast) {
		listeners.forEach((fn) => {
			try {
				fn(toast)
			} catch (e) {
				/* a bad listener must not break the emitter */
			}
		})
	},
}
