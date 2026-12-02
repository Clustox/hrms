import { createRouter, createWebHistory } from "vue-router"
import { useUiStore } from "@/stores/ui"

// Served at / under vite dev, and at /hrms_next by Frappe (www page name = file name).
const base = import.meta.env.DEV ? "/" : "/hrms_next"

const routes = [
	{ path: "/", redirect: "/home" },
	{ path: "/home", name: "Home", component: () => import("@/views/Home.vue"), meta: { title: "Home" } },
	{ path: "/attendance", name: "Attendance", component: () => import("@/views/Attendance.vue"), meta: { title: "Attendance" } },
	{ path: "/approvals", name: "Approvals", component: () => import("@/views/Approvals.vue"), meta: { title: "Approvals" } },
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
