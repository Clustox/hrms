<template>
	<router-link to="/profile" class="flex items-center gap-3 px-3 py-2.5 rounded-button hover:bg-muted transition-colors">
		<span class="w-9 h-9 rounded-full bg-accent-soft text-accent-soft-ink flex items-center justify-center font-semibold text-sm">{{ initials }}</span>
		<span class="flex flex-col min-w-0">
			<span class="text-sm font-semibold truncate">{{ session.employeeName || "You" }}</span>
			<span class="text-xs text-ink-soft truncate">{{ session.designation || "" }}</span>
		</span>
	</router-link>
</template>

<script setup>
import { computed } from "vue"
import { useSessionStore } from "@/stores/session"

const session = useSessionStore()
const initials = computed(() => {
	const n = session.employeeName || ""
	const parts = n.trim().split(/\s+/).filter(Boolean)
	if (!parts.length) return "U"
	return (parts[0][0] + (parts[1]?.[0] || "")).toUpperCase()
})
</script>
