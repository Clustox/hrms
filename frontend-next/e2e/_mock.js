// Route-interception helper: stub Frappe /api/method/<dotted> calls with fixtures so
// the frontend E2E exercises real screen assembly + interactions without a live backend.
export async function mockApi(page, handlers) {
	await page.route("**/api/method/**", async (route) => {
		const url = route.request().url()
		const method = decodeURIComponent(url.split("/api/method/")[1].split("?")[0])
		const handler = handlers[method]
		if (handler === undefined) {
			return route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ message: null }) })
		}
		let body = handler
		if (typeof handler === "function") {
			let payload = {}
			try {
				payload = route.request().postDataJSON() || {}
			} catch (e) {}
			body = handler(payload, route.request())
		}
		return route.fulfill({
			status: 200,
			contentType: "application/json",
			body: JSON.stringify({ message: body }),
		})
	})
}
