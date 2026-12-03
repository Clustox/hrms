<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="reports">
		<section class="flex flex-col gap-1.5">
			<h1 class="font-display text-4xl font-semibold tracking-tight">Reports</h1>
			<p class="text-[15px] text-ink-soft">Attendance, leave, expense and approval reports for your team</p>
		</section>

		<!-- Date range filter -->
		<Card class="p-5 flex flex-wrap items-end gap-4">
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">From</span>
				<input v-model="from" type="date" data-testid="rep-from" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">To</span>
				<input v-model="to" type="date" data-testid="rep-to" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
			<div class="flex gap-1.5">
				<button v-for="p in presets" :key="p.label" class="h-9 px-3 rounded-full border border-line-control text-sm hover:bg-muted" :data-testid="`rep-preset-${p.key}`" @click="applyPreset(p)">{{ p.label }}</button>
			</div>
			<Button variant="solid" data-testid="rep-apply" :disabled="loading" @click="load">{{ loading ? "Loading…" : "Apply" }}</Button>
			<span class="text-sm text-ink-soft ml-auto">{{ rangeLabel }}</span>
		</Card>

		<div v-if="loading && !data" class="flex flex-col gap-3">
			<Skeleton v-for="i in 3" :key="i" class="h-28" />
		</div>

		<EmptyState v-else-if="data && data.empty">
			Reports are for managers with direct reports. You don't have any team members reporting to you.
		</EmptyState>

		<template v-else-if="data">
			<!-- 1. Attendance summary -->
			<Card class="p-5 flex flex-col gap-4">
				<div class="flex items-center justify-between gap-3 flex-wrap">
					<span class="font-semibold">Attendance summary</span>
					<div class="flex gap-2">
						<Button variant="subtle" size="sm" data-testid="rep-hours-csv" :disabled="downloading === 'hours'" @click="exportReport('hours')">
							<template #prefix><Icon :path="ICON_DL" :size="15" /></template>Hours CSV
						</Button>
						<Button variant="subtle" size="sm" data-testid="rep-leaves-csv" :disabled="downloading === 'leaves'" @click="exportReport('leaves')">
							<template #prefix><Icon :path="ICON_DL" :size="15" /></template>Leaves CSV
						</Button>
					</div>
				</div>
				<div class="overflow-x-auto">
					<table class="w-full text-sm">
						<thead>
							<tr class="text-ink-label text-xs uppercase tracking-wide text-left">
								<th class="font-medium py-2 pr-3">Employee</th>
								<th v-for="h in ['Present', 'Absent', 'Leave', 'Late', 'Early']" :key="h" class="font-medium py-2 px-3 text-right">{{ h }}</th>
								<th class="font-medium py-2 pl-3 text-right">Worked / Expected</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="r in data.attendance" :key="r.employee" class="border-t border-line-divider" data-testid="rep-att-row">
								<td class="py-2.5 pr-3 font-medium">{{ r.employee_name }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ r.present }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ r.absent }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ r.leave }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ r.late_arrival }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ r.early_left }}</td>
								<td class="py-2.5 pl-3 text-right tnum">{{ r.worked_hours }} / {{ r.expected_hours }}</td>
							</tr>
							<tr v-if="!data.attendance.length"><td colspan="7" class="py-4 text-ink-soft">No attendance in this period.</td></tr>
						</tbody>
					</table>
				</div>
			</Card>

			<!-- 2. Leave usage & balance -->
			<Card class="p-5 flex flex-col gap-4">
				<span class="font-semibold">Leave usage &amp; balance</span>
				<div class="overflow-x-auto">
					<table class="w-full text-sm">
						<thead>
							<tr class="text-ink-label text-xs uppercase tracking-wide text-left">
								<th class="font-medium py-2 pr-3">Employee</th>
								<th v-for="t in data.leave_usage.types" :key="t" class="font-medium py-2 px-3 text-right">{{ t }}</th>
								<th class="font-medium py-2 px-3 text-right">Taken</th>
								<th class="font-medium py-2 pl-3 text-right">Remaining</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="r in data.leave_usage.rows" :key="r.employee" class="border-t border-line-divider" data-testid="rep-leave-row">
								<td class="py-2.5 pr-3 font-medium">{{ r.employee_name }}</td>
								<td v-for="t in data.leave_usage.types" :key="t" class="py-2.5 px-3 text-right tnum">{{ r.by_type[t] || 0 }}</td>
								<td class="py-2.5 px-3 text-right tnum font-semibold">{{ r.total }}</td>
								<td class="py-2.5 pl-3 text-right tnum">{{ r.remaining }}</td>
							</tr>
							<tr v-if="!data.leave_usage.rows.length"><td colspan="99" class="py-4 text-ink-soft">No team members.</td></tr>
						</tbody>
					</table>
				</div>
				<p class="text-xs text-ink-soft">Taken = leave days in the selected range. Remaining = approximate annual balance (allocated − approved this year).</p>
			</Card>

			<!-- 3. Who's off -->
			<Card class="p-5 flex flex-col gap-3">
				<div class="flex items-center justify-between gap-3 flex-wrap">
					<span class="font-semibold">Who's off</span>
					<Button variant="subtle" size="sm" data-testid="rep-export-leaves" :disabled="downloading === 'teamleaves'" @click="exportTeamLeaves">
						<template #prefix><Icon :path="ICON_DL" :size="15" /></template>Export leaves
					</Button>
				</div>
				<div class="flex flex-col">
					<div v-for="(l, i) in data.leaves_calendar" :key="i" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider first:border-t-0" data-testid="rep-off-row">
						<div class="flex flex-col min-w-0">
							<span class="text-sm font-medium truncate">{{ l.employee_name }}</span>
							<span class="text-xs text-ink-soft">{{ l.leave_type }}</span>
						</div>
						<div class="text-sm text-right">
							<div>{{ l.label }}</div>
							<div class="text-xs text-ink-soft">{{ l.days }} day{{ l.days === 1 ? "" : "s" }}</div>
						</div>
					</div>
					<EmptyState v-if="!data.leaves_calendar.length">No approved leaves in this period.</EmptyState>
				</div>
			</Card>

			<!-- 4. Expense claims summary -->
			<Card class="p-5 flex flex-col gap-4">
				<span class="font-semibold">Expense claims</span>
				<div class="overflow-x-auto">
					<table class="w-full text-sm">
						<thead>
							<tr class="text-ink-label text-xs uppercase tracking-wide text-left">
								<th class="font-medium py-2 pr-3">Employee</th>
								<th class="font-medium py-2 px-3 text-right">Pending</th>
								<th class="font-medium py-2 px-3 text-right">Approved</th>
								<th class="font-medium py-2 px-3 text-right">Rejected</th>
								<th class="font-medium py-2 pl-3 text-right">Total (PKR)</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="r in data.expense_summary" :key="r.employee" class="border-t border-line-divider" data-testid="rep-exp-row">
								<td class="py-2.5 pr-3 font-medium">{{ r.employee_name }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ cell(r.pending) }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ cell(r.approved) }}</td>
								<td class="py-2.5 px-3 text-right tnum">{{ cell(r.rejected) }}</td>
								<td class="py-2.5 pl-3 text-right tnum font-semibold">{{ money(r.total_amount) }}</td>
							</tr>
							<tr v-if="!data.expense_summary.length"><td colspan="5" class="py-4 text-ink-soft">No team members.</td></tr>
						</tbody>
					</table>
				</div>
			</Card>

			<!-- 5. Pending approvals (aging) -->
			<Card class="p-5 flex flex-col gap-3">
				<div class="flex items-center justify-between gap-3">
					<span class="font-semibold">Pending approvals</span>
					<RouterLink to="/approvals" class="text-sm text-accent font-medium">Open approvals →</RouterLink>
				</div>
				<div class="flex flex-col">
					<div v-for="p in data.pending_aging" :key="p.id" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider first:border-t-0" data-testid="rep-pending-row">
						<div class="flex flex-col min-w-0">
							<span class="text-sm font-medium truncate">{{ p.employee_name }} · {{ p.title }}</span>
							<span class="text-xs text-ink-soft">{{ p.type }} · {{ p.detail }}</span>
						</div>
						<Pill :tone="p.waiting_days >= 3 ? 'warn' : 'neutral'">
							{{ p.waiting_days === 0 ? "Today" : `${p.waiting_days}d waiting` }}
						</Pill>
					</div>
					<EmptyState v-if="!data.pending_aging.length">Nothing pending — you're all caught up.</EmptyState>
				</div>
			</Card>
		</template>
	</div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { teamOverview, downloadTeamReport, downloadTeamLeaves } from "@/data/reports"
import { toastBus } from "@/data/toastBus"
import { mountProbe } from "@/dev/mountProbe"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import Icon from "@/components/ui/Icon.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import Skeleton from "@/components/ui/Skeleton.vue"

const ICON_DL = "M12 3v12m0 0 4-4m-4 4-4-4M4 21h16"

const data = ref(null)
const loading = ref(false)
const downloading = ref("")

const iso = (d) => d.toISOString().slice(0, 10)
function monthStart(d = new Date()) {
	return new Date(d.getFullYear(), d.getMonth(), 1)
}
const from = ref(iso(monthStart()))
const to = ref(iso(new Date()))

const presets = [
	{ key: "this-month", label: "This month", range: () => [monthStart(), new Date()] },
	{
		key: "last-month",
		label: "Last month",
		range: () => {
			const now = new Date()
			const s = new Date(now.getFullYear(), now.getMonth() - 1, 1)
			const e = new Date(now.getFullYear(), now.getMonth(), 0)
			return [s, e]
		},
	},
	{ key: "this-year", label: "This year", range: () => [new Date(new Date().getFullYear(), 0, 1), new Date()] },
]

function applyPreset(p) {
	const [s, e] = p.range()
	from.value = iso(s)
	to.value = iso(e)
	load()
}

const rangeLabel = computed(() => {
	const f = new Date(from.value), t = new Date(to.value)
	const opt = { day: "numeric", month: "short", year: "numeric" }
	return isNaN(f) || isNaN(t) ? "" : `${f.toLocaleDateString("en-US", opt)} – ${t.toLocaleDateString("en-US", opt)}`
})

async function load() {
	if (!from.value || !to.value) return
	loading.value = true
	try {
		data.value = await teamOverview(from.value, to.value)
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't load reports" })
	} finally {
		loading.value = false
	}
}

async function exportReport(kind) {
	downloading.value = kind
	try {
		const res = await downloadTeamReport(from.value, to.value, kind)
		if (res.empty) toastBus.emit({ type: "info", message: `No ${kind} data for this period.` })
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Download failed" })
	} finally {
		downloading.value = ""
	}
}

async function exportTeamLeaves() {
	downloading.value = "teamleaves"
	try {
		const month = from.value.slice(0, 7)
		const res = await downloadTeamLeaves(month)
		if (res.empty) toastBus.emit({ type: "info", message: "No approved leaves for that month." })
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Download failed" })
	} finally {
		downloading.value = ""
	}
}

const cell = (b) => (b && b.count ? `${b.count} · ${money(b.amount)}` : "—")
const money = (n) => (Number(n) || 0).toLocaleString("en-US")

onMounted(() => {
	mountProbe("reports")
	load()
})
</script>
