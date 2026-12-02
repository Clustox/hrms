import { onBeforeUnmount } from "vue"

const SELECTOR =
	'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'

// A focus trap that keeps focus INSIDE the container but never fights focus that is
// already inside — so a native <input type=date>/<select> can open its own picker.
// (The old Ionic modal re-stole focus here, which is why pickers wouldn't open: QA #3.)
export function useFocusTrap(getContainer) {
	let active = false

	function focusables() {
		const c = getContainer()
		return c ? Array.from(c.querySelectorAll(SELECTOR)) : []
	}

	function onFocusIn(e) {
		const c = getContainer()
		if (!active || !c) return
		if (c.contains(e.target)) return // focus inside is fine, including native inputs
		const f = focusables()
		if (f.length) f[0].focus()
	}

	function activate() {
		active = true
		document.addEventListener("focusin", onFocusIn, true)
		const f = focusables()
		if (f.length) f[0].focus()
	}

	function deactivate() {
		active = false
		document.removeEventListener("focusin", onFocusIn, true)
	}

	onBeforeUnmount(deactivate)
	return { activate, deactivate }
}
