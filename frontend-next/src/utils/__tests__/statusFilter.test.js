import { describe, it, expect } from "vitest"
import { normalizeStatus, matchesStatus, STATUS_TABS, countByStatus } from "@/utils/statusFilter"

describe("statusFilter", () => {
	it("normalizes the many backend status spellings into four buckets", () => {
		expect(normalizeStatus("Approved")).toBe("approved")
		expect(normalizeStatus("Paid")).toBe("approved")
		expect(normalizeStatus("Rejected")).toBe("rejected")
		expect(normalizeStatus("Open")).toBe("pending")
		expect(normalizeStatus("Draft")).toBe("pending")
		expect(normalizeStatus("Submitted")).toBe("pending")
		expect(normalizeStatus("")).toBe("pending")
		expect(normalizeStatus("Cancelled")).toBe("cancelled")
	})

	it("matchesStatus passes everything for the 'all' tab", () => {
		expect(matchesStatus("all", "Rejected")).toBe(true)
		expect(matchesStatus("", "Rejected")).toBe(true)
	})

	it("matchesStatus compares against the normalized bucket", () => {
		expect(matchesStatus("approved", "Paid")).toBe(true)
		expect(matchesStatus("pending", "Open")).toBe(true)
		expect(matchesStatus("rejected", "Approved")).toBe(false)
	})

	it("countByStatus tallies rows per tab, with 'all' = total", () => {
		const rows = [{ status: "Open" }, { status: "Approved" }, { status: "Paid" }, { status: "Rejected" }]
		const counts = countByStatus(rows, (r) => r.status)
		expect(counts.all).toBe(4)
		expect(counts.pending).toBe(1)
		expect(counts.approved).toBe(2)
		expect(counts.rejected).toBe(1)
	})

	it("exposes the default tab set", () => {
		expect(STATUS_TABS.map((t) => t.key)).toEqual(["all", "pending", "approved", "rejected"])
	})
})
