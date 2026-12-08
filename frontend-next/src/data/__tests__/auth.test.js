import { describe, it, expect, afterEach, vi } from "vitest"
import { currentUserId, isAuthenticated, guardRoute, login } from "@/data/auth"

// jsdom's document.cookie is an append-only jar; override it so each case is deterministic.
function setCookie(str) {
	Object.defineProperty(document, "cookie", { value: str, writable: true, configurable: true })
}

afterEach(() => {
	setCookie("")
	vi.restoreAllMocks()
	vi.unstubAllGlobals()
})

describe("session state from cookies", () => {
	it("currentUserId reads and decodes the user_id cookie", () => {
		setCookie("user_lang=en; user_id=jane%40x.com; full_name=Jane")
		expect(currentUserId()).toBe("jane@x.com")
	})

	it("isAuthenticated is false for Guest and when the cookie is absent", () => {
		setCookie("user_id=Guest")
		expect(isAuthenticated()).toBe(false)
		setCookie("")
		expect(isAuthenticated()).toBe(false)
	})

	it("isAuthenticated is true for a real signed-in user", () => {
		setCookie("user_id=jane%40x.com")
		expect(isAuthenticated()).toBe(true)
	})
})

describe("guardRoute", () => {
	it("lets guests reach bare routes (login, invalid-employee)", () => {
		setCookie("user_id=Guest")
		expect(guardRoute({ meta: { bare: true } })).toBe(true)
	})

	it("redirects guests away from protected routes to Login", () => {
		setCookie("user_id=Guest")
		expect(guardRoute({ meta: {} })).toEqual({ name: "Login" })
	})

	it("lets authenticated users through protected routes", () => {
		setCookie("user_id=jane%40x.com")
		expect(guardRoute({ meta: {} })).toBe(true)
	})
})

describe("login", () => {
	it("POSTs credentials to /api/method/login and returns the body on success", async () => {
		const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ message: "Logged In", full_name: "Jane" }) })
		vi.stubGlobal("fetch", fetchMock)
		const data = await login("jane@x.com", "secret")
		expect(fetchMock).toHaveBeenCalledWith("/api/method/login", expect.objectContaining({ method: "POST", credentials: "same-origin" }))
		expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ usr: "jane@x.com", pwd: "secret" })
		expect(data.message).toBe("Logged In")
	})

	it("throws the server's message on bad credentials", async () => {
		const body = { _server_messages: JSON.stringify([JSON.stringify({ message: "Invalid login credentials" })]) }
		vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 401, json: async () => body }))
		await expect(login("jane@x.com", "bad")).rejects.toThrow("Invalid login credentials")
	})
})
