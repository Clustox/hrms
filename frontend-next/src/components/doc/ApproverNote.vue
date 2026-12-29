<template>
	<div class="rounded-card border border-line bg-muted/40 p-3 text-sm flex flex-col gap-1" data-testid="approver-note">
		<span class="text-xs text-ink-soft uppercase tracking-wide">Who approves this</span>
		<div v-if="people.length" class="flex flex-col gap-0.5">
			<div v-for="p in people" :key="p.label" class="flex justify-between gap-3">
				<span class="text-ink-soft">{{ p.label }}</span>
				<span class="font-medium">{{ p.name }}</span>
			</div>
		</div>
		<span v-else class="text-ink-soft">No approver is set yet — your request will route to HR.</span>
	</div>
</template>

<script setup>
import { computed } from "vue"

// `approvers`: an ordered list of { label, name }. Entries with no name are dropped.
const props = defineProps({ approvers: { type: Array, default: () => [] } })
const people = computed(() => props.approvers.filter((p) => p && p.name))
</script>
