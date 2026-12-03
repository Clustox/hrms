<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="attendance">
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-1.5">
				<h1 class="font-display text-4xl font-semibold tracking-tight">Attendance</h1>
				<p class="text-[15px] text-ink-soft">Your month at a glance</p>
			</div>
			<div class="flex items-center gap-2">
				<div class="flex rounded-full border border-line-control p-0.5 bg-surface">
					<button
						v-for="seg in ['Mine', 'Team']"
						:key="seg"
						class="h-8 px-4 rounded-full text-sm font-medium transition-colors"
						:class="scope === seg ? 'bg-ink text-surface' : 'text-ink-nav'"
						:disabled="seg === 'Team' && !session.isManager"
						@click="scope = seg"
					>
						{{ seg }}
					</button>
				</div>
				<Button variant="solid" @click="emitFix">Fix a punch</Button>
			</div>
		</section>

		<!-- month switcher: shared by Mine + Team so a manager can page months in both -->
		<div class="flex items-center gap-3">
			<button data-testid="prev-month" aria-label="Previous month" class="w-9 h-9 rounded-control border border-line-control bg-surface flex items-center justify-center active:scale-95" @click="shift(-1)">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="m15 6-6 6 6 6" /></svg>
			</button>
			<span data-testid="month-label" class="font-display text-lg font-semibold w-44 text-center">{{ monthLabel }}</span>
			<button data-testid="next-month" aria-label="Next month" class="w-9 h-9 rounded-control border border-line-control bg-surface flex items-center justify-center active:scale-95" @click="shift(1)">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="m9 6 6 6-6 6" /></svg>
			</button>
		</div>

		<template v-if="scope === 'Mine'">
		<!-- KPI strip (one bordered row) -->
		<div data-testid="kpi-strip" class="flex flex-wrap items-stretch border border-line rounded-card divide-x divide-line-divider bg-surface">
			<div v-for="k in kpis" :key="k.label" class="flex-1 min-w-[120px] px-5 py-4 flex flex-col gap-1">
				<span class="text-xs font-semibold uppercase tracking-wider text-ink-soft">{{ k.label }}</span>
				<span class="font-display text-2xl font-semibold tnum">{{ k.value }}</span>
			</div>
		</div>

		<MonthCalendar
			:year="viewYear"
			:month0="viewMonth0"
			:todayISO="todayISO"
			:holidays="holidayDates"
			:rowsByDate="rowsByDate"
			:selected="selectedDate"
			@select="selectedDate = $event"
		/>

		<SelectedDayPanel
			v-if="selectedDate"
			:date="selectedDate"
			:row="rowsByDate[selectedDate] || null"
			@request-day="onRequestDay"
		/>

		<TimesheetTable :rows="rows" :filename="csvName" />

		<RecentRequests :rows="recentReq.rows.value" />
		</template>

		<TeamAttendance v-else :fromDate="monthFrom" :toDate="monthTo" />

		<SideSheet :open="sheetOpen" :title="sheetMode === 'punch' ? 'Fix a punch' : 'New request'" @close="sheetOpen = false">
			<PunchRequestForm v-if="sheetMode === 'punch'" @submitted="onSubmitted" />
			<RequestForm v-else :employee="session.employee" :date="sheetDate" @submitted="onSubmitted" />
		</SideSheet>
	</div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { attendanceSummary } from "@/utils/attendance"
import { workingDaysBetween } from "@/utils/workingDays"
import { fmtDuration } from "@/utils/time"
import { mountProbe } from "@/dev/mountProbe"
import MonthCalendar from "@/components/attendance/MonthCalendar.vue"
import SelectedDayPanel from "@/components/attendance/SelectedDayPanel.vue"
import TimesheetTable from "@/components/attendance/TimesheetTable.vue"
import RecentRequests from "@/components/attendance/RecentRequests.vue"
import { useAttendanceRequests } from "@/data/attendanceRequests"
import SideSheet from "@/components/overlay/SideSheet.vue"
import RequestForm from "@/components/attendance/RequestForm.vue"
import PunchRequestForm from "@/components/attendance/PunchRequestForm.vue"
import TeamAttendance from "@/components/attendance/TeamAttendance.vue"
import Button from "@/components/ui/Button.vue"

const session = useSessionStore()
const scope = ref("Mine")
const selectedDate = ref("")

function iso(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}
const now = new Date()
const todayISO = iso(now)
const viewYear = ref(now.getFullYear())
const viewMonth0 = ref(now.getMonth())

const monthLabel = computed(() =>
	new Date(viewYear.value, viewMonth0.value, 1).toLocaleDateString("en-GB", { month: "long", year: "numeric" })
)

const timesheet = useResource({ url: "hrms.api.get_attendance_timesheet" })
const holidays = useResource({ url: "hrms.api.get_holidays_for_employee" })
const recentReq = useAttendanceRequests(computed(() => session.employee))

function loadMonth() {
	const from = iso(new Date(viewYear.value, viewMonth0.value, 1))
	const to = iso(new Date(viewYear.value, viewMonth0.value + 1, 0))
	timesheet.fetch({ from_date: from, to_date: to })
}
onMounted(() => {
	mountProbe("attendance")
	loadMonth()
})
watch([viewYear, viewMonth0], loadMonth)
watch(
	() => session.employee,
	(e) => {
		if (e) {
			holidays.fetch({ employee: e })
			recentReq.load()
		}
	},
	{ immediate: true }
)

function shift(n) {
	let m = viewMonth0.value + n
	let y = viewYear.value
	if (m < 0) {
		m = 11
		y -= 1
	} else if (m > 11) {
		m = 0
		y += 1
	}
	viewMonth0.value = m
	viewYear.value = y
	selectedDate.value = ""
}

const rows = computed(() => timesheet.data.value || [])
const rowsByDate = computed(() => Object.fromEntries(rows.value.map((r) => [r.attendance_date, r])))
const holidayDates = computed(() => (holidays.data.value || []).map((h) => h.holiday_date))

const summary = computed(() => {
	const from = iso(new Date(viewYear.value, viewMonth0.value, 1))
	const to = viewYear.value === now.getFullYear() && viewMonth0.value === now.getMonth() ? todayISO : iso(new Date(viewYear.value, viewMonth0.value + 1, 0))
	return attendanceSummary(rows.value, workingDaysBetween(from, to, holidayDates.value))
})
const csvName = computed(() => `attendance-${viewYear.value}-${String(viewMonth0.value + 1).padStart(2, "0")}`)
const monthFrom = computed(() => iso(new Date(viewYear.value, viewMonth0.value, 1)))
const monthTo = computed(() => iso(new Date(viewYear.value, viewMonth0.value + 1, 0)))
const kpis = computed(() => [
	{ label: "Present", value: summary.value.present },
	{ label: "Absent", value: summary.value.absent },
	{ label: "Leave", value: summary.value.leave },
	{ label: "Avg hours", value: fmtDuration(summary.value.avgHours * 3600) },
])

// Request side-sheet (fix-a-punch / request-this-day).
const sheetOpen = ref(false)
const sheetDate = ref("")
const sheetMode = ref("punch") // 'punch' = fix-a-punch (IN/OUT), 'day' = WFH/On-Duty request
function emitFix() {
	sheetMode.value = "punch"
	sheetDate.value = ""
	sheetOpen.value = true
}
function onRequestDay(date) {
	sheetMode.value = "day"
	sheetDate.value = date
	sheetOpen.value = true
}
function onSubmitted() {
	sheetOpen.value = false
	recentReq.reload()
}
</script>
