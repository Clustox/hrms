// The router mount path: "/" under vite dev, and the Frappe www page name in prod
// (the cutover builds with VITE_ROUTER_BASE=/hrms). Single source of truth, shared by the
// router's history base and by full-page redirects below.
export const APP_BASE = import.meta.env.DEV ? "/" : (import.meta.env.VITE_ROUTER_BASE || "/hrms_next")

// Compose an absolute URL for an in-app route, under the app base. Pure — testable without
// touching window.
export function appUrl(routePath = "/") {
	const base = APP_BASE === "/" ? "" : APP_BASE.replace(/\/$/, "")
	const path = routePath.startsWith("/") ? routePath : "/" + routePath
	return base + path || "/"
}

// Full-page navigation to an in-app route. Unlike router.push this reloads the document, so
// the page picks up a fresh server-rendered CSRF token — required after login and logout,
// since the token is bound to the session that just changed.
export function hardRedirect(routePath = "/") {
	try {
		window.location.href = appUrl(routePath)
	} catch (e) {
		/* non-browser / test env */
	}
}
