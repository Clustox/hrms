import { call } from "@/data/call"

// Frappe sets a non-HttpOnly `user_id` cookie: the signed-in user's email, or "Guest" when
// logged out. That makes the auth check synchronous — no round-trip needed to gate routes.
export function currentUserId() {
	const c = (typeof document !== "undefined" && document.cookie) || ""
	const m = c.match(/(?:^|;\s*)user_id=([^;]+)/)
	return m ? decodeURIComponent(m[1]) : null
}

export function isAuthenticated() {
	const u = currentUserId()
	return !!u && u !== "Guest"
}

// Router guard: bare routes (login, invalid-employee) are always reachable; everything else
// requires a signed-in session, else we send the browser to the in-app Login.
export function guardRoute(to) {
	if (to && to.meta && to.meta.bare) return true
	return isAuthenticated() ? true : { name: "Login" }
}

// Frappe wraps user-facing errors as _server_messages: a JSON array of JSON strings.
function firstServerMessage(raw) {
	try {
		return JSON.parse(JSON.parse(raw)[0]).message || null
	} catch (e) {
		return null
	}
}

// POST credentials to Frappe's login endpoint. Returns the full body so the caller can detect
// 2FA (`verification`) / password-expiry; throws an ApiError-shaped Error with a readable
// message on failure. We don't route this through call() because we need the whole response,
// not just data.message.
export async function login(usr, pwd) {
	let res
	try {
		res = await fetch("/api/method/login", {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				Accept: "application/json",
				"X-Frappe-CSRF-Token": (typeof window !== "undefined" && window.csrf_token) || "",
			},
			credentials: "same-origin",
			body: JSON.stringify({ usr, pwd }),
		})
	} catch (e) {
		throw new Error("Network error — check your connection")
	}
	const data = await res.json().catch(() => ({}))
	if (!res.ok) {
		const err = new Error(firstServerMessage(data._server_messages) || data.message || "Invalid email or password")
		err.status = res.status
		throw err
	}
	return data
}

// Clear the server session. A failed logout must never trap the user, so swallow errors — the
// caller force-navigates to the login screen regardless.
export async function logout() {
	try {
		await call("logout")
	} catch (e) {
		/* ignore — caller redirects to login anyway */
	}
}

// Trigger Frappe's forgot-password email. Resolves quietly whether or not the user exists, so
// the UI never reveals which emails are registered.
export async function requestPasswordReset(user) {
	try {
		await call("frappe.core.doctype.user.user.reset_password", { user })
	} catch (e) {
		/* never surface whether the account exists */
	}
}
