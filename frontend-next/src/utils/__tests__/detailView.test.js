import { describe, it, expect } from "vitest"
import { detailView, formatValue } from "@/utils/detailView"

const LEAVE_FIELDS = [
	{ fieldname: "naming_series", fieldtype: "Select", label: "Series" },
	{ fieldname: "employee", fieldtype: "Link", label: "Employee" },
	{ fieldname: "leave_type", fieldtype: "Link", label: "Leave Type" },
	{ fieldname: "from_date", fieldtype: "Date", label: "From Date" },
	{ fieldname: "to_date", fieldtype: "Date", label: "To Date" },
	{ fieldname: "total_leave_days", fieldtype: "Float", label: "Total Leave Days" },
	{ fieldname: "description", fieldtype: "Small Text", label: "Reason" },
	{ fieldname: "follow_via_email", fieldtype: "Check", label: "Follow via Email" },
	{ fieldname: "letter_head", fieldtype: "Link", label: "Letter Head" },
]

describe("detailView — curated request presentation", () => {
	it("keeps only the allowlisted fields that have a value, in order, dropping Desk noise", () => {
		const { rows } = detailView("Leave Application", LEAVE_FIELDS, {
			naming_series: "HR-LAP-.YYYY.-",
			employee: "HR-EMP-1",
			leave_type: "Casual Leave",
			from_date: "2026-12-02",
			to_date: "2026-12-02",
			total_leave_days: 1,
			description: "Family event",
			follow_via_email: 0,
			letter_head: "Default",
		})
		const names = rows.map((r) => r.fieldname)
		expect(names).toEqual(["leave_type", "from_date", "to_date", "total_leave_days", "description"])
		// noise never appears even when it has a value
		expect(names).not.toContain("naming_series")
		expect(names).not.toContain("letter_head")
		expect(names).not.toContain("employee")
	})

	it("omits allowlisted fields that are empty", () => {
		const { rows } = detailView("Leave Application", LEAVE_FIELDS, {
			leave_type: "Casual Leave",
			from_date: "2026-12-02",
			to_date: "",
			description: null,
		})
		expect(rows.map((r) => r.fieldname)).toEqual(["leave_type", "from_date"])
	})

	it("formats dates and numbers for display", () => {
		const { rows } = detailView("Leave Application", LEAVE_FIELDS, {
			from_date: "2026-12-02",
			total_leave_days: 1.5,
		})
		const byName = Object.fromEntries(rows.map((r) => [r.fieldname, r.value]))
		expect(byName.from_date).toBe("2 Dec 2026")
		expect(byName.total_leave_days).toBe("1.5")
	})

	it("renders the Expense Claim child table as rows with formatted cells", () => {
		const fields = [{ fieldname: "expenses", fieldtype: "Table", label: "Expenses" }]
		const { tables } = detailView("Expense Claim", fields, {
			expenses: [
				{ expense_type: "Travel", expense_date: "2026-12-01", amount: 2500, description: "Taxi" },
				{ expense_type: "Food", expense_date: "2026-12-02", amount: 800, description: "" },
			],
		})
		expect(tables).toHaveLength(1)
		expect(tables[0].fieldname).toBe("expenses")
		expect(tables[0].rows).toHaveLength(2)
		const first = tables[0].rows[0]
		expect(first.expense_type).toBe("Travel")
		expect(first.expense_date).toBe("1 Dec 2026")
		expect(first.amount).toBe("2,500")
	})

	it("returns no tables when the child table is empty", () => {
		const fields = [{ fieldname: "expenses", fieldtype: "Table", label: "Expenses" }]
		expect(detailView("Expense Claim", fields, { expenses: [] }).tables).toEqual([])
	})
})

describe("formatValue", () => {
	it("Check -> Yes/No", () => {
		expect(formatValue({ fieldtype: "Check" }, 1)).toBe("Yes")
		expect(formatValue({ fieldtype: "Check" }, 0)).toBe("No")
	})
	it("Currency -> grouped", () => {
		expect(formatValue({ fieldtype: "Currency" }, 12500)).toBe("12,500")
	})
	it("Date -> d MMM yyyy", () => {
		expect(formatValue({ fieldtype: "Date" }, "2026-01-09")).toBe("9 Jan 2026")
	})
})
