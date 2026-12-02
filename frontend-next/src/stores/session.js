import { defineStore } from "pinia"
import { call } from "@/data/call"

// Resolves the signed-in user to an Employee. A user with no Employee record is NOT an
// error — the app routes them to /invalid-employee (spec). Guards every call so a flaky
// boot never crashes the shell.
export const useSessionStore = defineStore("session", {
	state: () => ({
		user: null,
		employee: null,
		employeeName: null,
		designation: null,
		isManager: false,
		booted: false,
	}),
	getters: {
		isValidEmployee: (s) => !!s.employee,
	},
	actions: {
		async boot() {
			let info = {}
			try {
				info = (await call("hrms.api.get_current_employee_info")) || {}
			} catch (e) {
				info = {}
			}
			this.user =
				(typeof window !== "undefined" && window.frappe && window.frappe.boot && window.frappe.boot.user) ||
				info.user_id ||
				null
			this.employee = info.name || null
			this.employeeName = info.employee_name || null
			this.designation = info.designation || null

			this.isManager = false
			if (this.employee) {
				try {
					this.isManager = !!(await call("hrms.api.has_subordinates"))
				} catch (e) {
					this.isManager = false
				}
			}
			this.booted = true
			return { user: this.user, employee: this.employee, isManager: this.isManager }
		},
	},
})
