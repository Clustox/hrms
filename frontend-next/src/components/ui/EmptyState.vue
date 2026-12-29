<template>
	<div class="py-10 px-4 text-center flex flex-col items-center gap-2" data-testid="empty-state">
		<div v-if="icon" class="w-11 h-11 rounded-full bg-muted text-ink-soft flex items-center justify-center mb-0.5">
			<Icon :path="icon" :size="20" />
		</div>
		<p class="text-sm font-medium text-ink"><slot>{{ text }}</slot></p>
		<p v-if="hint" class="text-xs text-ink-soft max-w-[340px] leading-relaxed">{{ hint }}</p>
	</div>
</template>

<script setup>
import Icon from "./Icon.vue"

defineProps({
	text: { type: String, default: "" },
	icon: { type: String, default: "" }, // feather-style path; omit for a plain text empty state
	hint: { type: String, default: "" }, // optional secondary explanatory line
})
</script>
