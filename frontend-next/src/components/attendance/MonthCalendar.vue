<template>
	<!-- Capped width + compact fixed-height cells: at full content width the old
	     aspect-square cells grew to ~160px squares, making the calendar ~900px tall. -->
	<div class="max-w-[520px]">
		<div class="grid grid-cols-7 gap-1 mb-1">
			<span v-for="d in weekdays" :key="d" class="text-center text-[11px] font-semibold uppercase tracking-wider text-ink-label py-1">{{ d }}</span>
		</div>
		<div class="grid grid-cols-7 gap-1">
			<template v-for="(week, wi) in weeks" :key="wi">
				<template v-for="(cell, ci) in week" :key="ci">
					<button
						v-if="cell"
						type="button"
						data-testid="day"
						:data-date="cell.date"
						:data-status="cell.status"
						class="relative h-12 sm:h-14 rounded-control text-sm flex flex-col items-center justify-center transition-colors"
						:class="cellClass(cell)"
						@click="emit('select', cell.date)"
					>
						<span>{{ cell.dayNum }}</span>
						<span
							v-if="cell.isToday"
							class="text-[8px] font-semibold uppercase px-1 rounded-full bg-accent text-white leading-tight mt-0.5"
							>Live</span
						>
					</button>
					<div v-else class="h-12 sm:h-14" />
				</template>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed } from "vue"
import { buildMonthGrid } from "@/utils/calendar"

const props = defineProps({
	year: { type: Number, required: true },
	month0: { type: Number, required: true },
	todayISO: { type: String, default: "" },
	holidays: { type: Array, default: () => [] },
	rowsByDate: { type: Object, default: () => ({}) },
	selected: { type: String, default: "" },
})
const emit = defineEmits(["select"])

const weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
const weeks = computed(() =>
	buildMonthGrid(props.year, props.month0, { todayISO: props.todayISO, holidays: props.holidays, rowsByDate: props.rowsByDate })
)

function cellClass(c) {
	const base = []
	if (c.date === props.selected) base.push("ring-2 ring-accent")
	else if (c.isToday) base.push("ring-1 ring-accent")
	const byStatus = {
		present: "bg-ink text-surface font-semibold",
		missing: "bg-warn-bg text-warn-ink",
		leave: "bg-info-bg text-info-ink",
		wfh: "bg-accent-soft text-accent-soft-ink",
		holiday: "bg-holiday-bg text-holiday-ink",
		absent: "bg-muted text-ink-soft",
		none: c.isWeekend ? "text-ink-label hatched" : "text-ink hover:bg-muted",
	}
	base.push(byStatus[c.status] || byStatus.none)
	if (c.isWeekend && c.status === "none") base.push("opacity-70")
	return base.join(" ")
}
</script>

<style scoped>
.hatched {
	background-image: repeating-linear-gradient(-45deg, var(--fill-muted) 0 4px, transparent 4px 8px);
}
</style>
