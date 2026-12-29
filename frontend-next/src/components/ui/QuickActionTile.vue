<template>
	<router-link
		:to="href"
		class="group border border-line rounded-button p-3.5 bg-surface text-ink flex flex-col gap-3.5 transition-all hover:-translate-y-0.5 hover:shadow-[0_14px_30px_-18px_rgba(14,17,22,.35)]"
	>
		<div class="flex justify-between items-center">
			<span class="w-[34px] h-[34px] rounded-control bg-muted flex items-center justify-center">
				<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path :d="icon" /></svg>
			</span>
			<span v-if="shortcut" class="text-[11px] font-semibold text-ink-soft border border-line-control rounded-md px-1.5 py-px">{{ shortcut }}</span>
		</div>
		<div class="flex justify-between items-center gap-2">
			<span class="flex flex-col gap-0.5">
				<span class="text-sm font-semibold">{{ title }}</span>
				<span class="text-xs text-ink-soft">{{ sub }}</span>
			</span>
			<svg class="opacity-50 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
		</div>
	</router-link>
</template>

<script setup>
defineProps({
	title: String,
	sub: String,
	shortcut: String,
	icon: String,
	href: { type: String, default: "#" },
})
</script>
