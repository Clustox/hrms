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
		<div class="flex items-center gap-2.5 px-2 py-1.5">
			<ClustoxLogo data-testid="brand-logo" role="img" aria-label="Clustox" :height="22" class="text-ink" />
			<span class="text-xs text-ink-soft border-l border-line-control pl-2.5">People</span>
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
import ClustoxLogo from "@/components/icons/ClustoxLogo.vue"
import { useUiStore } from "@/stores/ui"
import { useSessionStore } from "@/stores/session"
import { navGroups } from "./nav"

const ui = useUiStore()
const session = useSessionStore()

// Hide manager-only items (Reports) from non-managers.
const visibleGroups = computed(() =>
	navGroups.map((g) => ({ ...g, items: g.items.filter((i) => !i.manager || session.isManager) }))
)
</script>
