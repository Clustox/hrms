<template>
	<div data-testid="team-attendance" class="flex flex-col gap-4">
		<template v-if="!session.isManager">
			<Card class="p-2"><EmptyState>You don't have a team to review.</EmptyState></Card>
		</template>

		<template v-else-if="drill">
			<button class="text-sm text-accent self-start" @click="drill = null">← Back to team</button>
			<!-- whose attendance this is: the member drilled into from the team list -->
			<div v-if="drillMember" class="flex items-center gap-3">
				<Avatar :name="drillMember.employee_name" size="sm" />
				<div class="min-w-0">
					<h2 class="text-lg font-semibold leading-tight truncate">{{ drillMember.employee_name }}</h2>
					<p v-if="drillMember.designation" class="text-xs text-ink-soft truncate">{{ drillMember.designation }}</p>
				</div>
			</div>
			<TimesheetTable :rows="memberRows.data.value || []" :filename="`team-${drill}`" />
		</template>

		<template v-else>
			<!-- search narrows the whole team server-side, not just the current page -->
			<label class="relative block">
				<input
					v-model="searchInput"
					type="search"
					data-testid="team-search"
					placeholder="Search team members…"
					class="w-full h-10 pl-3 pr-3 rounded-control border border-line-control bg-surface text-sm"
				/>
			</label>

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
				<EmptyState v-if="!list.length">{{ search ? "No team members match your search." : "No team attendance to show." }}</EmptyState>
			</Card>

			<!-- paged navigation keeps the list short (no endless scroll) -->
			<div v-if="total > PAGE_LENGTH" data-testid="team-pager" class="flex items-center justify-between gap-3">
				<span class="text-[13px] text-ink-soft">Showing {{ rangeLabel }} of {{ total }}</span>
				<div class="flex items-center gap-2">
					<Button variant="outline" size="sm" data-testid="team-prev" :disabled="start === 0" @click="prev">Previous</Button>
					<Button variant="outline" size="sm" data-testid="team-next" :disabled="start + PAGE_LENGTH >= total" @click="next">Next</Button>
				</div>
			</div>
		</template>
	</div>
</template>

<script setup>
import { ref, computed, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Button from "@/components/ui/Button.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import TimesheetTable from "./TimesheetTable.vue"

const props = defineProps({ fromDate: { type: String, default: "" }, toDate: { type: String, default: "" } })
const session = useSessionStore()

const overview = useResource({ url: "hrms.api.get_timesheet_overview" })
const memberRows = useResource({ url: "hrms.api.get_team_member_attendance_timesheet" })
const drill = ref(null)
const drillMember = ref(null) // selected member {employee, employee_name, designation} for the detail header

// get_timesheet_overview returns a { total, start, page_length, rows } envelope and
// supports server-side `start`/`page_length`/`search`. We page it (rather than load
// the whole team in one long scroll) and search the WHOLE team, not just the page.
const PAGE_LENGTH = 10
const start = ref(0)
const searchInput = ref("") // bound to the box
const search = ref("") // debounced value actually sent

const list = computed(() => (overview.data.value && overview.data.value.rows) || [])
const total = computed(() => (overview.data.value && overview.data.value.total) || 0)
const rangeLabel = computed(() => `${total.value ? start.value + 1 : 0}–${Math.min(start.value + PAGE_LENGTH, total.value)}`)

function fetchPage() {
	if (!(session.isManager && props.fromDate && props.toDate)) return
	overview.fetch({
		scope: "subordinates",
		from_date: props.fromDate,
		to_date: props.toDate,
		start: start.value,
		page_length: PAGE_LENGTH,
		search: search.value || undefined,
	})
}

// Debounce typing into the actual `search` value, and jump back to page 1 whenever
// the query changes (the old page offset is meaningless against a new result set).
let searchTimer = null
watch(searchInput, (v) => {
	clearTimeout(searchTimer)
	searchTimer = setTimeout(() => {
		start.value = 0
		search.value = (v || "").trim()
	}, 300)
})

// A new month is a new result set too — reset to the first page.
watch(() => [props.fromDate, props.toDate], () => (start.value = 0))

// Any change to the inputs that define the page refetches it.
watch(() => [session.isManager, props.fromDate, props.toDate, start.value, search.value], fetchPage, { immediate: true })

function prev() {
	if (start.value > 0) start.value = Math.max(0, start.value - PAGE_LENGTH)
}
function next() {
	if (start.value + PAGE_LENGTH < total.value) start.value += PAGE_LENGTH
}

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
	drillMember.value = m
	memberRows.fetch({ employee: m.employee, from_date: props.fromDate, to_date: props.toDate })
}
</script>
