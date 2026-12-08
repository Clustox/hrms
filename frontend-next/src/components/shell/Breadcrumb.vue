<template>
	<div class="flex items-center gap-2 text-sm text-ink-soft" data-testid="breadcrumb">
		<span>Clustox People</span>
		<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m9 6 6 6-6 6" /></svg>
		<span class="text-ink font-semibold">{{ title }}</span>
	</div>
</template>

<script setup>
import { computed } from "vue"
import { useRoute } from "vue-router"

const route = useRoute()
// Human page names only — never the product/internal name "Frappe HR".
const title = computed(() => route.meta?.title || "Home")
</script>
