<template>
	<div class="grid grid-cols-5 gap-2.5">
		<div v-for="(d, i) in days" :key="i" class="flex flex-col gap-2">
			<div class="h-16 rounded-control bg-muted flex items-end overflow-hidden" :style="d.ring ? { outline: d.ring } : null">
				<div data-testid="weekbar" :data-hatched="String(!!d.hatched)" class="w-full rounded-control" :style="barStyle(d)" />
			</div>
			<div class="flex flex-col gap-0.5">
				<span class="text-xs font-semibold">{{ d.day }}</span>
				<span class="text-xs text-ink-soft">{{ d.val }}</span>
			</div>
		</div>
	</div>
</template>

<script setup>
defineProps({ days: { type: Array, default: () => [] } })

function barStyle(d) {
	const height = (d.heightPct ?? 0) + "%"
	if (d.hatched) {
		return { height, background: "repeating-linear-gradient(-45deg,#F6D9A8 0 4px,#FFF7EB 4px 8px)" }
	}
	const tone = { ink: "var(--text-primary)", accent: "var(--accent)" }[d.tone] || "var(--text-primary)"
	return { height, background: tone }
}
</script>
