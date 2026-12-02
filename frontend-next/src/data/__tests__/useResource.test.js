import { describe, it, expect, vi, beforeEach } from "vitest"
import { useResource } from "@/data/useResource"
import { toastBus } from "@/data/toastBus"

beforeEach(() => {
	vi.restoreAllMocks()
})

describe("useResource error handling", () => {
	it("surfaces a non-JSON (HTML) response as error + toast, without throwing", async () => {
		global.fetch = vi.fn().mockResolvedValue({
			ok: false,
			status: 403,
			headers: { get: () => "text/html" },
			text: async () => "<!DOCTYPE html><html>login</html>",
		})
		const toasts = []
		const off = toastBus.on((t) => toasts.push(t))

		const r = useResource({ url: "hrms.api.whatever" })
		const result = await r.fetch() // must resolve, never throw

		expect(result).toBeUndefined()
		expect(r.data.value).toBeNull()
		expect(r.error.value).toBeTruthy()
		expect(toasts.length).toBe(1)
		expect(toasts[0].type).toBe("error")
		off()
	})
})
