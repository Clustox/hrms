<template>
	<Card class="p-5 flex flex-col gap-4" data-testid="selected-day">
		<div class="flex justify-between items-center">
			<span class="font-semibold">{{ niceDate }}</span>
			<Pill v-if="statusTone" :tone="statusTone">{{ row.status }}</Pill>
		</div>

		<template v-if="hasRecord">
			<div class="relative h-9 rounded-control bg-muted overflow-hidden">
				<div class="absolute top-0 bottom-0 bg-ink/80 rounded" :style="blockStyle" />
			</div>
			<div class="flex justify-between text-[11px] text-ink-label">
				<span>8 AM</span><span>4 PM</span><span>8 PM</span><span>12 AM</span>
			</div>
			<div class="flex flex-wrap gap-8 text-sm">
				<div>
					<span class="text-ink-label text-xs">Check-in</span>
					<div class="font-medium flex items-center gap-1">{{ inLabel }}<LocationTag :value="row.in_location" /></div>
				</div>
				<div>
					<span class="text-ink-label text-xs">Check-out</span>
					<div class="font-medium flex items-center gap-1">{{ outLabel }}<LocationTag :value="row.out_location" /></div>
				</div>
			</div>
		</template>

		<template v-else>
			<p class="text-sm text-ink-soft">No attendance recorded for this day.</p>
			<Button variant="outline" data-testid="request-day-btn" @click="emit('request-day', date)">Request attendance for this day</Button>
		</template>
	</Card>
</template>

<script setup>
import { computed } from "vue"
import { dayTimeline } from "@/utils/attendance"
import { parseFrappeDateTime } from "@/utils/time"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import LocationTag from "./LocationTag.vue"

const props = defineProps({ date: { type: String, default: "" }, row: { type: Object, default: null } })
const emit = defineEmits(["request-day"])

const hasRecord = computed(() => !!(props.row && (props.row.in_time || props.row.out_time)))
const tl = computed(() => dayTimeline(props.row || {}))
const blockStyle = computed(() => {
	const start = tl.value.hasIn ? tl.value.inPct : 0
	const end = tl.value.hasOut ? tl.value.outPct : Math.min(100, (tl.value.hasIn ? tl.value.inPct : 0) + 4)
	return { left: start + "%", width: Math.max(2, end - start) + "%" }
})

const timeOf = (t) => {
	const d = parseFrappeDateTime(t)
	return d ? d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : "—"
}
const inLabel = computed(() => (props.row && props.row.in_time ? timeOf(props.row.in_time) : "—"))
const outLabel = computed(() => (props.row && props.row.out_time ? timeOf(props.row.out_time) : "—"))
const niceDate = computed(() =>
	props.date ? new Date(props.date + "T00:00:00").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }) : ""
)
const statusTone = computed(() => {
	if (!props.row) return null
	const m = { Present: "success", "On Leave": "info", "Work From Home": "success", "Missing Punch": "warn", "Checked In": "warn", Absent: "neutral" }
	return m[props.row.status] || null
})
</script>
