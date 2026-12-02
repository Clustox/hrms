// Single entry point for backend calls. Normalizes every failure into a thrown
// ApiError with a human message — including the case that bit the old app (QA #5):
// a 403/redirect that returns an HTML login page where JSON was expected.

function apiError(message, status) {
	const e = new Error(message)
	e.isApiError = true
	e.status = status ?? null
	return e
}

// Frappe wraps user-facing errors as _server_messages: a JSON array of JSON strings.
function firstServerMessage(raw) {
	try {
		const arr = JSON.parse(raw)
		const first = JSON.parse(arr[0])
		return first.message || null
	} catch (e) {
		return null
	}
}

export async function call(method, args = {}, { type = "POST" } = {}) {
	const headers = {
		"Content-Type": "application/json",
		Accept: "application/json",
		"X-Frappe-CSRF-Token": (typeof window !== "undefined" && window.csrf_token) || "",
	}

	let res
	try {
		res = await fetch(`/api/method/${method}`, {
			method: type,
			headers,
			credentials: "same-origin",
			body: type === "GET" ? undefined : JSON.stringify(args),
		})
	} catch (e) {
		throw apiError("Network error — check your connection", null)
	}

	const text = await res.text()
	const contentType = (res.headers.get && res.headers.get("content-type")) || ""

	// HTML / non-JSON body (login redirect, gateway error page) → never JSON.parse it.
	if (!contentType.includes("application/json") || /^\s*</.test(text)) {
		if (res.status === 401 || res.status === 403) {
			throw apiError("Your session has expired — please sign in again", res.status)
		}
		throw apiError(`The server returned an unexpected response (${res.status})`, res.status)
	}

	let data
	try {
		data = JSON.parse(text)
	} catch (e) {
		throw apiError("Could not read the server response", res.status)
	}

	if (!res.ok) {
		const msg =
			firstServerMessage(data._server_messages) ||
			data.message ||
			data.exc_type ||
			`Request failed (${res.status})`
		throw apiError(msg, res.status)
	}

	return data.message
}
