// Icon-key -> 24x24 stroke SVG path for the People Hub tiles. HR picks the key
// (the `icon` Select on People Hub Policy / Process); the page renders it through
// the shared Icon.vue component (which strokes a single `:path`). Unknown or empty
// keys fall back to DEFAULT_ICON so legacy rows never show a blank tile.

export const DEFAULT_ICON = "M7 3h7l4 4v14H7zM14 3v4h4M9 13h6M9 16h6"

const ICONS = {
	Medical: "M3 12h4l2-5 3 9 2-4h7",
	Leave: "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4",
	Meal: "M5 3v7a2 2 0 0 0 4 0V3M7 10v11M16 3c-1.5 0-2.5 2-2.5 5s1 3 2.5 3v10",
	Loan: "M3 6h18v12H3zM3 10h18M7 15h4",
	Onboarding: "M4 20a6 6 0 0 1 12 0M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M18 8v6M15 11h6",
	Exit: "M14 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2v-2M9 12h11M17 9l3 3-3 3",
	Reimbursement: "M6 3h12v18l-2-1-2 1-2-1-2 1-2-1-2 1zM9 8h6M9 12h6",
	Probation: "M9 4h6v3H9zM8 4H6v16h12V4h-2M9 14l2 2 4-4",
	Document: "M7 3h7l4 4v14H7zM14 3v4h4M9 13h6M9 16h6",
	Insurance: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z",
	Handbook: "M5 4h11v16H7a2 2 0 0 1-2-2zM16 4h3v16",
	Travel: "M21 3L3 10l7 3 3 7z",
	Training: "M3 8l9-4 9 4-9 4zM7 11v5c0 1 2.5 2 5 2s5-1 5-2v-5",
	Wellbeing: "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2 4 4 0 0 1 7 2c0 5.5-7 10-7 10z",
	Attendance: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 7v5l3 2",
	Benefits: "M4 10h16v10H4zM3 7h18v3H3M12 7v13M9 7c-2-3 2-5 3 0M15 7c2-3-2-5-3 0",
	General: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
}

export function iconPath(key) {
	return ICONS[key] || DEFAULT_ICON
}
