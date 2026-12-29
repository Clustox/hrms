// Sidebar nav config. Mirrors the design's Me / Team grouping. Extracted from
// Sidebar.vue so the ordering is unit-testable. Manager-only items carry
// `manager: true` and are filtered for non-managers in Sidebar.vue.
export const navGroups = [
	{
		label: "Me",
		items: [
			{ label: "Home", to: "/home", icon: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" },
			{ label: "People hub", to: "/people-hub", icon: "M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M21.5 20a6.5 6.5 0 0 0-4-6", circle9: true },
			{ label: "Attendance", to: "/attendance", icon: "M12 7v5l3 2", circle: true },
			{ label: "Leaves", to: "/leaves", icon: "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4", badge: "leaves" },
			{ label: "Work from home", to: "/wfh", icon: "M3 4h18v12H3zM8 20h8M12 16v4" },
			{ label: "Expenses", to: "/expenses", icon: "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6" },
			{ label: "Salary & payslips", to: "/salary", icon: "M3 10 12 4l9 6M5 10v8M19 10v8M9 10v8M15 10v8M3 20h18" },
		],
	},
	{
		label: "Team",
		items: [
			{ label: "Approvals", to: "/approvals", icon: "M5 5h14l1 8v6H4v-6zM4 13h4l2 3h4l2-3h4", badge: "approvals" },
			// Reports is a manager-only area (gated by has_subordinates below).
			{ label: "Reports", to: "/reports", icon: "M4 20V9M10 20V4M16 20v-7M22 20H2", manager: true },
		],
	},
]
