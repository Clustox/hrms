import { computed } from "vue"
import { useResource } from "@/data/useResource"

// The current employee's recent Attendance Requests (WFH / On Duty / Missed Punch),
// newest first — for the "Recent requests" list on the Attendance screen.
export function useAttendanceRequests(employeeRef) {
	const resource = useResource({ url: "frappe.client.get_list" })

	function load() {
		const emp = employeeRef.value
		if (!emp) return
		resource.fetch({
			doctype: "Attendance Request",
			filters: JSON.stringify({ employee: emp }),
			fields: JSON.stringify(["name", "reason", "from_date", "to_date", "status", "docstatus"]),
			order_by: "creation desc",
			limit_page_length: 5,
		})
	}

	const rows = computed(() => resource.data.value || [])
	return { rows, load, reload: load, loading: resource.loading }
}
