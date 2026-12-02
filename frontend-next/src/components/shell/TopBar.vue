<template>
	<header class="flex items-center justify-between flex-wrap gap-3 px-7 py-4 border-b border-line-divider">
		<Breadcrumb />
		<div class="flex items-center gap-2.5">
			<!-- Slot for the live "On the clock" chip (Home fills this in Task 8). -->
			<slot name="status" />
			<button
				aria-label="Toggle dark mode"
				data-testid="theme-toggle"
				class="w-[38px] h-[38px] rounded-full border border-line-control bg-surface flex items-center justify-center text-ink-nav active:scale-95 transition-transform"
				@click="theme.toggle()"
			>
				<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" /></svg>
			</button>
			<router-link
				to="/notifications"
				aria-label="Notifications"
				class="relative w-[38px] h-[38px] rounded-full border border-line-control bg-surface flex items-center justify-center text-ink-nav"
			>
				<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9zM10 20a2 2 0 0 0 4 0" /></svg>
			</router-link>
		</div>
	</header>
</template>

<script setup>
import Breadcrumb from "./Breadcrumb.vue"
import { useThemeStore } from "@/stores/theme"

const theme = useThemeStore()
</script>
