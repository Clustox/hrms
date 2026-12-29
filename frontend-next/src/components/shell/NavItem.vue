<template>
	<router-link
		:to="item.to"
		:data-testid="`nav-${item.label.toLowerCase().replace(/[^a-z]+/g, '-')}`"
		class="flex items-center gap-3 h-10 px-3 rounded-control text-sm transition-colors"
		:class="active ? 'bg-surface font-semibold text-ink shadow-[0_1px_2px_rgba(14,17,22,.06),0_0_0_1px_var(--border-control)]' : 'text-ink-nav hover:bg-muted'"
	>
		<svg width="18" height="18" viewBox="0 0 24 24" fill="none" :stroke="active ? 'var(--accent)' : 'currentColor'" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
			<circle v-if="item.circle" cx="12" cy="12" r="9" />
			<circle v-if="item.circle9" cx="9" cy="8" r="3.5" />
			<path :d="item.icon" />
		</svg>
		<span class="flex-1">{{ item.label }}</span>
		<span
			v-if="item.badge && badgeCount > 0"
			class="text-[11px] font-semibold rounded-full px-1.5 py-0.5"
			:class="item.badge === 'approvals' ? 'bg-ink text-surface' : 'bg-warn-bg text-warn-ink'"
		>{{ badgeCount }}</span>
	</router-link>
</template>

<script setup>
import { computed } from "vue"
import { useRoute } from "vue-router"
import { useUiStore } from "@/stores/ui"

const props = defineProps({ item: { type: Object, required: true } })
const route = useRoute()
const ui = useUiStore()

const active = computed(() => route.path === props.item.to || route.path.startsWith(props.item.to + "/"))
const badgeCount = computed(() => (props.item.badge ? ui.badges[props.item.badge] || 0 : 0))
</script>
