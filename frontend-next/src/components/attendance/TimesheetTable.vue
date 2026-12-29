<template>
	<Card data-testid="timesheet" class="overflow-hidden">
		<div class="flex justify-between items-center px-5 py-3 border-b border-line-divider">
			<span class="font-semibold">Timesheet</span>
			<Button variant="outline" size="sm" data-testid="export-csv" @click="exportCsv">Export CSV</Button>
		</div>
		<div class="overflow-x-auto">
			<table class="w-full text-sm min-w-[640px]">
				<thead>
					<tr class="text-ink-label text-[11px] uppercase tracking-wider">
						<th class="text-left font-semibold px-5 py-2">Date</th>
						<th class="text-left font-semibold py-2">Check-in</th>
						<th class="text-left font-semibold py-2">Check-out</th>
						<th class="text-left font-semibold py-2">Worked</th>
						<th class="text-left font-semibold py-2 pr-5">Status</th>
					</tr>
				</thead>
				<tbody>
					<tr v-for="r in rows" :key="r.attendance_date" class="border-t border-line-divider" data-testid="ts-row">
						<td class="px-5 py-2.5">{{ niceDate(r.attendance_date) }}</td>
						<td class="py-2.5">{{ timeOf(r.in_time) }}</td>
						<td class="py-2.5">{{ timeOf(r.out_time) }}</td>
						<td class="py-2.5">
							<div v-if="r.in_time" class="flex items-center gap-2">
								<span class="tnum">{{ fmtDuration((Number(r.working_hours) || 0) * 3600) }}</span>
								<span class="h-1.5 w-16 rounded-full bg-muted overflow-hidden inline-block">
									<span class="block h-full bg-accent" :style="{ width: bar(r) + '%' }" />
								</span>
							</div>
							<span v-else class="text-ink-label">—</span>
						</td>
						<td class="py-2.5 pr-5"><Pill :tone="tone(r.status)">{{ r.status || "—" }}</Pill></td>
					</tr>
					<tr v-if="!rows.length">
						<td colspan="5"><EmptyState>No entries this month.</EmptyState></td>
					</tr>
				</tbody>
			</table>
		</div>
	</Card>
</template>

<script setup>
import { timesheetCsv } from "@/utils/attendance"
import { fmtDuration, parseFrappeDateTime } from "@/utils/time"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

const props = defineProps({ rows: { type: Array, default: () => [] }, filename: { type: String, default: "attendance" } })

const timeOf = (t) => {
	const d = parseFrappeDateTime(t)
	return d ? d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : "—"
}
const niceDate = (s) => (s ? new Date(s + "T00:00:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) : "")
const bar = (r) => Math.min(100, ((Number(r.working_hours) || 0) / 9) * 100)
const tone = (s) =>
	({ Present: "success", "On Leave": "info", "Work From Home": "success", "Missing Punch": "warn", "Checked In": "warn", Holiday: "holiday", Absent: "danger" }[s] || "neutral")

function exportCsv() {
	const csv = timesheetCsv(props.rows)
	const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }))
	const a = document.createElement("a")
	a.href = url
	a.download = props.filename + ".csv"
	document.body.appendChild(a)
	a.click()
	a.remove()
	setTimeout(() => URL.revokeObjectURL(url), 10000)
}
</script>
