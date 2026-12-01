import { createResource } from "frappe-ui"
import { employeeResource } from "./employee"

import dayjs from "@/utils/dayjs"

const transformLeaveData = (data) => {
	return data.map((leave) => {
		leave.leave_dates = getLeaveDates(leave)
		leave.doctype = "Leave Application"
		return leave
	})
}

export const getLeaveDates = (leave) => {
	if (leave.from_date == leave.to_date)
		return dayjs(leave.from_date).format("D MMM")
	else
		return `${dayjs(leave.from_date).format("D MMM")} - ${dayjs(
			leave.to_date
		).format("D MMM")}`
}

export const myLeaves = createResource({
	url: "hrms.api.get_leave_applications",
	params: {
		employee: employeeResource.data.name,
		limit: 10,
	},
	auto: true,
	cache: "hrms:my_leaves",
	transform(data) {
		return transformLeaveData(data)
	},
	onSuccess() {
		leaveBalance.reload()
	},
})

export const teamLeaves = createResource({
	url: "hrms.api.get_leave_applications",
	params: {
		employee: employeeResource.data.name,
		approver_id: employeeResource.data.user_id,
		for_approval: 1,
		limit: 10,
	},
	auto: true,
	cache: "hrms:team_leaves",
	transform(data) {
		return transformLeaveData(data)
	},
})

export const leaveBalance = createResource({
	url: "hrms.api.get_leave_balance_map",
	auto: true,
	cache: "hrms:leave_balance",
	transform: (data) => {
		// Calculate balance/availed percentage for each leave type. Availed
		// isn't in the API response -- it's just allocated minus remaining,
		// cheaper to derive here than add another field server-side.
		return Object.fromEntries(
			Object.entries(data).map(([leave_type, allocation]) => {
				allocation.balance_percentage =
					(allocation.balance_leaves / allocation.allocated_leaves) * 100
				allocation.availed_leaves = allocation.allocated_leaves - allocation.balance_leaves
				return [leave_type, allocation]
			})
		)
	},
})

// True when the current user is a reporting manager (has direct reports) --
// gates the "Export team leaves" button on the Leaves page.
export const isReportingManager = createResource({
	url: "hrms.api.has_subordinates",
	auto: true,
	cache: "hrms:has_subordinates",
})

// A manager's direct reports' Approved leaves for a chosen month, fetched on
// demand (params: { month: "YYYY-MM" }) and turned into a CSV client-side.
export const teamLeaveExport = createResource({
	url: "hrms.api.get_team_leaves_for_export",
})
