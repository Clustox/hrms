import { onBeforeUnmount } from "vue"

const SELECTOR =
	'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'

// Only the most-recently-activated trap steals focus. Without this, two open overlays
// ping-pong focus between their containers → infinite recursion / stack overflow.
const stack = []

// A focus trap that keeps focus INSIDE the container but never fights focus that is
// already inside — so a native <input type=date>/<select> can open its own picker
// (the QA #3 fix).
export function useFocusTrap(getContainer) {
	let active = false

	function focusables() {
		const c = getContainer()
		return c ? Array.from(c.querySelectorAll(SELECTOR)) : []
	}

	function onFocusIn(e) {
		if (!active || stack[stack.length - 1] !== api) return // only the topmost trap acts
		const c = getContainer()
		if (!c || c.contains(e.target)) return // focus inside is fine, including native inputs
		const f = focusables()
		if (f.length) f[0].focus()
	}

	function activate() {
		active = true
		if (!stack.includes(api)) stack.push(api)
		document.addEventListener("focusin", onFocusIn, true)
		const f = focusables()
		if (f.length) f[0].focus()
	}

	function deactivate() {
		active = false
		const i = stack.indexOf(api)
		if (i >= 0) stack.splice(i, 1)
		document.removeEventListener("focusin", onFocusIn, true)
	}

	const api = { activate, deactivate }
	onBeforeUnmount(deactivate)
	return api
}
