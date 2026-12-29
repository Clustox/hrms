// Dev-only mount counter so E2E can prove views remount on revisit (no stale page).
// In a production build `import.meta.env.DEV` is statically false, so this is dead-code
// eliminated — zero shipped footprint.
export function mountProbe(name) {
	if (!import.meta.env.DEV) return
	try {
		window.__mounts = window.__mounts || {}
		window.__mounts[name] = (window.__mounts[name] || 0) + 1
	} catch (e) {}
}
