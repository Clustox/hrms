<template>
	<div class="flex gap-1.5 flex-wrap" role="tablist" data-testid="filter-tabs">
		<button
			v-for="o in options"
			:key="o.key"
			type="button"
			role="tab"
			:data-testid="`filter-${o.key}`"
			:aria-pressed="modelValue === o.key ? 'true' : 'false'"
			class="h-8 px-3 rounded-full text-sm border transition-colors"
			:class="modelValue === o.key ? 'bg-ink text-surface border-ink' : 'border-line-control text-ink-nav hover:bg-surface-muted'"
			@click="$emit('update:modelValue', o.key)"
		>
			{{ o.label }}<span v-if="o.count != null" class="ml-1 tnum opacity-70">{{ o.count }}</span>
		</button>
	</div>
</template>

<script setup>
defineProps({
	modelValue: { type: String, default: "all" },
	options: { type: Array, default: () => [] },
})
defineEmits(["update:modelValue"])
</script>
