import { describe, it, expect } from "vitest"
import router from "@/router"

// jsdom's document.cookie is append-only; override so the auth guard sees a signed-in user.
function setCookie(str) {
	Object.defineProperty(document, "cookie", { value: str, writable: true, configurable: true })
}

// Notification emails sent before the makeover used /attendance-requests/:name. Those links
// are already in people's inboxes, so navigating one must land on the request detail — not the
// "Coming soon" placeholder (reported: a Missed Punch email link landed on Coming soon).
describe("legacy email deep links", () => {
	it("redirects /attendance-requests/:name to the Attendance Request detail", async () => {
		setCookie("user_id=someone%40x.com") // pass the auth guard
		await router.push("/attendance-requests/HR-ATT-2026-00042")
		const r = router.currentRoute.value
		expect(r.name).toBe("RequestDetail")
		expect(r.params.doctype).toBe("Attendance Request")
		expect(r.params.name).toBe("HR-ATT-2026-00042")
	})
})
