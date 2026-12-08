<template>
	<div data-testid="team-attendance" class="flex flex-col gap-4">
		<template v-if="!session.isManager">
			<Card class="p-2"><EmptyState>You don't have a team to review.</EmptyState></Card>
		</template>

		<template v-else-if="drill">
			<button class="text-sm text-accent self-start" @click="drill = null">← Back to team</button>
			<TimesheetTable :rows="memberRows.data.value || []" :filename="`team-${drill}`" />
		</template>

		<template v-else>
			<Card class="p-2">
				<div
					v-for="m in list"
					:key="m.employee"
					data-testid="team-row"
					class="flex items-center justify-between gap-3 px-4 py-3 border-b border-line-divider last:border-0 cursor-pointer hover:bg-muted rounded-control"
					@click="openMember(m)"
				>
					<div class="flex items-center gap-3 min-w-0">
						<Avatar :name="m.employee_name" size="sm" />
						<div class="flex flex-col min-w-0">
							<span class="text-sm font-medium truncate">{{ m.employee_name }}</span>
							<span v-if="m.designation" class="text-xs text-ink-soft truncate">{{ m.designation }}</span>
						</div>
					</div>
					<div class="flex items-center gap-4 shrink-0">
						<!-- present / absent / leave for the selected month -->
						<div class="hidden sm:flex items-center gap-2.5 text-xs">
							<span class="text-info-ink" :title="`${m.present ?? 0} present`">{{ m.present ?? 0 }}P</span>
							<span class="text-warn-ink" :title="`${m.absent ?? 0} absent`">{{ m.absent ?? 0 }}A</span>
							<span class="text-ink-soft" :title="`${m.leave ?? 0} on leave`">{{ m.leave ?? 0 }}L</span>
						</div>
						<div class="flex flex-col items-end gap-1 w-[92px]">
							<span class="text-xs font-medium tabular-nums">{{ hrs(m.worked_hours) }} / {{ hrs(m.expected_hours) }}h</span>
							<div class="h-1.5 w-full rounded-full bg-muted overflow-hidden">
								<div class="h-full bg-ink/80 rounded-full" :style="{ width: pct(m) + '%' }" />
							</div>
						</div>
					</div>
				</div>
				<EmptyState v-if="!list.length">No team attendance to show.</EmptyState>
			</Card>
		</template>
	</div>
</template>

<script setup>
import { ref, computed, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import TimesheetTable from "./TimesheetTable.vue"

const props = defineProps({ fromDate: { type: String, default: "" }, toDate: { type: String, default: "" } })
const session = useSessionStore()

const overview = useResource({ url: "hrms.api.get_timesheet_overview" })
const memberRows = useResource({ url: "hrms.api.get_team_member_attendance_timesheet" })
const drill = ref(null)

// get_timesheet_overview requires from_date/to_date and returns a { rows: [...] } envelope.
const list = computed(() => (overview.data.value && overview.data.value.rows) || [])

watch(
	() => [session.isManager, props.fromDate, props.toDate],
	([mgr, from, to]) => {
		// get_timesheet_overview defaults to page_length=10 (it's shared with the
		// paginated HR dashboard). This view shows a manager's DIRECT reports, which
		// is bounded, so request them all in one page — otherwise a manager with more
		// than 10 reports only ever sees the first 10 (alphabetical).
		if (mgr && from && to) overview.fetch({ scope: "subordinates", from_date: from, to_date: to, page_length: 500 })
	},
	{ immediate: true }
)

// Round hours for a compact "worked / expected" readout.
const hrs = (n) => (Math.round((Number(n) || 0) * 10) / 10).toString()
// Worked-vs-expected fill; prefer the backend percent, fall back to the ratio.
const pct = (m) => {
	if (m.percent != null) return Math.max(0, Math.min(100, Number(m.percent)))
	const exp = Number(m.expected_hours) || 0
	return exp ? Math.max(0, Math.min(100, (Number(m.worked_hours || 0) / exp) * 100)) : 0
}

function openMember(m) {
	drill.value = m.employee
	memberRows.fetch({ employee: m.employee, from_date: props.fromDate, to_date: props.toDate })
}
</script>
