<template>
	<aside
		data-testid="sidebar"
		:class="[
			'box-border p-5 px-4 flex flex-col gap-5 bg-page',
			// Desktop (lg+): a static in-flow column.
			'lg:flex-[1_1_248px] lg:max-w-full lg:static lg:translate-x-0 lg:shadow-none',
			// Below lg: an off-canvas drawer that slides in over the content.
			'max-lg:fixed max-lg:inset-y-0 max-lg:left-0 max-lg:z-50 max-lg:w-[272px] max-lg:shadow-xl max-lg:transition-transform max-lg:duration-200',
			ui.mobileNavOpen ? 'max-lg:translate-x-0' : 'max-lg:-translate-x-full',
		]"
	>
		<!-- Brand -->
		<div class="flex items-center gap-2.5 px-2 py-1">
			<div class="w-8 h-8 rounded-[9px] bg-ink text-surface flex items-center justify-center font-display font-bold text-base">C</div>
			<div class="flex flex-col leading-tight">
				<span class="font-display font-semibold text-base">Clustox</span>
				<span class="text-xs text-ink-soft">People</span>
			</div>
		</div>

		<!-- Search / command palette trigger (wired in a later phase) -->
		<button
			class="flex items-center gap-2.5 h-10 px-3 rounded-control border border-line-control bg-surface text-ink-soft text-sm"
			data-testid="command-k"
			@click="ui.cmdkOpen = true"
		>
			<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
			<span class="flex-1 text-left">Search or jump to…</span>
			<span class="text-xs border border-line-control rounded-md px-1.5 py-px">⌘K</span>
		</button>

		<nav aria-label="Main" class="flex flex-col gap-0.5">
			<template v-for="group in visibleGroups" :key="group.label">
				<span class="text-[11px] font-semibold tracking-[0.08em] uppercase text-ink-label px-3 pt-3.5 pb-1.5">{{ group.label }}</span>
				<NavItem v-for="item in group.items" :key="item.to" :item="item" />
			</template>
		</nav>

		<div class="flex-1" />
		<UserCard />
	</aside>
</template>

<script setup>
import { computed } from "vue"
import NavItem from "./NavItem.vue"
import UserCard from "./UserCard.vue"
import { useUiStore } from "@/stores/ui"
import { useSessionStore } from "@/stores/session"

const ui = useUiStore()
const session = useSessionStore()

// Nav mirrors the design's Me / Team grouping. Areas not yet built resolve to the
// placeholder route until their phase lands.
const groups = [
	{
		label: "Me",
		items: [
			{ label: "Home", to: "/home", icon: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" },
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
			{ label: "People hub", to: "/people-hub", icon: "M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M21.5 20a6.5 6.5 0 0 0-4-6", circle9: true },
		],
	},
]

// Hide manager-only items (Reports) from non-managers.
const visibleGroups = computed(() =>
	groups.map((g) => ({ ...g, items: g.items.filter((i) => !i.manager || session.isManager) }))
)
</script>
