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
		department: null,
		company: null,
		isManager: false,
		booted: false,
		bootFailed: false,
		authExpired: false,
	}),
	getters: {
		isValidEmployee: (s) => !!s.employee,
	},
	actions: {
		async boot() {
			let info = {}
			this.bootFailed = false
			this.authExpired = false
			try {
				info = (await call("hrms.api.get_current_employee_info")) || {}
			} catch (e) {
				// A failed boot (network / expired session) is NOT "no employee" — don't
				// bounce the user to the invalid-employee screen for a connection problem.
				info = {}
				this.bootFailed = true
				// A 401/403 means the session is gone even though the user_id cookie let the
				// guard through (the cookie outlives the server session). Flag it so the shell
				// can send the user to sign in instead of showing empty cards.
				if (e && (e.status === 401 || e.status === 403)) this.authExpired = true
			}
			this.user =
				(typeof window !== "undefined" && window.frappe && window.frappe.boot && window.frappe.boot.user) ||
				info.user_id ||
				null
			this.employee = info.name || null
			this.employeeName = info.employee_name || null
			this.designation = info.designation || null
			this.department = info.department || null
			this.company = info.company || null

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
