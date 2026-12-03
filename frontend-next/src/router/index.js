import { createRouter, createWebHistory } from "vue-router"
import { useUiStore } from "@/stores/ui"

// Served at / under vite dev, and at a Frappe www page in prod — the mount path
// matches the www page name (hrms_next.html -> /hrms_next on dev; the prod cutover
// builds with VITE_ROUTER_BASE=/hrms to serve the makeover at the canonical /hrms).
const base = import.meta.env.DEV ? "/" : (import.meta.env.VITE_ROUTER_BASE || "/hrms_next")

const routes = [
	{ path: "/", redirect: "/home" },
	{ path: "/home", name: "Home", component: () => import("@/views/Home.vue"), meta: { title: "Home" } },
	{ path: "/attendance", name: "Attendance", component: () => import("@/views/Attendance.vue"), meta: { title: "Attendance" } },
	{ path: "/leaves", name: "Leaves", component: () => import("@/views/Leave.vue"), meta: { title: "Leaves" } },
	{ path: "/wfh", name: "WFH", component: () => import("@/views/Wfh.vue"), meta: { title: "Work from home" } },
	{ path: "/expenses", name: "Expenses", component: () => import("@/views/Expenses.vue"), meta: { title: "Expenses" } },
	{ path: "/salary", name: "Salary", component: () => import("@/views/Salary.vue"), meta: { title: "Salary" } },
	{ path: "/people-hub", name: "PeopleHub", component: () => import("@/views/PeopleHub.vue"), meta: { title: "People Hub" } },
	{ path: "/profile", name: "Profile", component: () => import("@/views/Profile.vue"), meta: { title: "Profile" } },
	{ path: "/notifications", name: "Notifications", component: () => import("@/views/Notifications.vue"), meta: { title: "Notifications" } },
	{ path: "/approvals", name: "Approvals", component: () => import("@/views/Approvals.vue"), meta: { title: "Approvals" } },
	{ path: "/reports", name: "Reports", component: () => import("@/views/Reports.vue"), meta: { title: "Reports" } },
	{
		path: "/requests/:doctype/:name",
		name: "RequestDetail",
		component: () => import("@/views/RequestDetail.vue"),
		meta: { title: "Request" },
	},
	{
		path: "/invalid-employee",
		name: "InvalidEmployee",
		component: () => import("@/views/InvalidEmployee.vue"),
		meta: { title: "Account", bare: true },
	},
	{ path: "/login", name: "Login", component: () => import("@/views/Login.vue"), meta: { title: "Sign in", bare: true } },
	// Not-yet-built areas render a placeholder so the full nav works end-to-end.
	{ path: "/:pathMatch(.*)*", name: "Placeholder", component: () => import("@/views/Placeholder.vue"), meta: { title: "Coming soon" } },
]

const router = createRouter({
	history: createWebHistory(base),
	routes,
})

// Root fix for the stuck-modal bug: dismiss every overlay on each navigation.
router.afterEach(() => {
	try {
		useUiStore().closeAllOverlays()
	} catch (e) {
		/* store not ready during very first navigation */
	}
})

export default router
