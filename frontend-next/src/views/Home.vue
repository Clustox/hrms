<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-6" data-testid="home">
		<!-- Greeting + actions -->
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-2">
				<span class="text-sm text-ink-soft">{{ dateLabel }}</span>
				<h1 class="font-display text-4xl font-semibold tracking-tight" data-testid="greeting">
					{{ greeting }}, {{ firstName }}
				</h1>
				<p class="text-[15px] text-ink-soft flex flex-wrap gap-1.5 items-center">
					<span v-if="session.isManager && teamPending > 0">
						<router-link to="/approvals" class="text-ink font-medium border-b border-line-control">{{ teamPending }} team {{ teamPending === 1 ? "request" : "requests" }} to review</router-link>
					</span>
					<span v-else>Here’s your day at a glance.</span>
				</p>
			</div>
			<div class="flex items-center gap-2">
				<span
					v-if="checkin.isCheckedIn.value"
					data-testid="status-chip"
					class="flex items-center gap-2 h-[34px] px-3 rounded-full bg-accent-soft text-accent-soft-ink text-[13px] font-medium"
				>
					<span class="w-2 h-2 rounded-full bg-accent-dot" />
					On the clock · <span class="tnum">{{ clock.shortTime.value }}</span>
				</span>
				<router-link to="/leaves">
					<Button variant="solid"><template #prefix><span class="text-lg leading-none">+</span></template>New request</Button>
				</router-link>
			</div>
		</section>

		<!-- Shift card + (inbox slot, Task 11) -->
		<section class="grid gap-4" style="grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%), 1fr))">
			<Card class="p-6 bg-raised flex flex-col gap-5">
				<div class="flex justify-between items-start gap-4 flex-wrap">
					<div class="flex flex-col gap-2.5">
						<span class="text-xs font-semibold tracking-wider uppercase text-ink-soft">Today’s shift</span>
						<span class="font-display text-[52px] font-semibold leading-none tnum">{{ clock.clock.value }}</span>
						<span class="text-sm text-ink-soft">{{ shiftLine }}</span>
					</div>
					<button
						v-if="canCheckinNow"
						data-testid="checkin-btn"
						class="h-[52px] px-5 rounded-button font-semibold text-[15px] flex items-center gap-2.5 active:scale-[0.97] transition-transform disabled:opacity-60"
						:class="checkin.isCheckedIn.value ? 'border border-line-control bg-surface text-ink' : 'bg-accent text-white'"
						:disabled="checkin.pending.value"
						@click="checkin.requestToggle()"
					>
						{{ checkin.isCheckedIn.value ? "Check out" : "Check in" }}
					</button>
					<p
						v-else-if="checkinNote"
						data-testid="checkin-gate-note"
						class="max-w-[260px] text-right text-xs text-ink-soft leading-snug"
					>
						{{ checkinNote }}
					</p>
				</div>
				<div class="flex flex-col gap-2">
					<ProgressBar :pct="progress.pct" tone="accent" />
					<div class="flex justify-between text-xs text-ink-label">
						<span>{{ inLabel }}</span>
						<span>{{ progress.remainingLabel }}</span>
						<span>9h target</span>
					</div>
				</div>
				<WeekBars :days="week" />
				<router-link
					v-if="missedPunchDay"
					to="/attendance"
					class="flex items-center justify-between gap-3 px-3.5 py-3 rounded-button bg-warn-bg text-warn-ink text-[13px]"
				>
					<span>No punch recorded for {{ missedPunchDay }}</span>
					<span class="font-semibold">Fix it →</span>
				</router-link>
			</Card>

			<ApprovalInboxCard
				v-if="session.isManager"
				:rows="approvals.rows.value"
				@decide="(e) => approvals.decide(e.row, e.decision)"
			/>
		</section>

		<!-- Stat cards -->
		<section class="grid gap-4" style="grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr))">
			<StatCard
				v-for="s in stats"
				:key="s.label"
				:label="s.label"
				:value="s.value"
				:unit="s.unit"
				:tag="s.tag"
				:tagTone="s.tagTone"
				:pct="s.pct"
				:tone="s.tone"
				:foot="s.foot"
				:href="s.href"
			/>
		</section>

		<!-- Quick actions -->
		<section class="flex flex-col gap-3">
			<div class="flex justify-between items-baseline">
				<h2 class="text-base font-semibold">Quick actions</h2>
				<span class="text-[13px] text-ink-label">Tip: press a letter key to jump</span>
			</div>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(180px, 100%), 1fr))">
				<QuickActionTile v-for="q in actions" :key="q.title" v-bind="q" />
			</div>
		</section>

	</div>

	<!-- Confirm before recording a punch: the user sees the time and must confirm,
	     and a failure stays visible instead of silently reverting. -->
	<Dialog
		:open="checkin.promptOpen.value"
		:title="checkin.promptAction.value === 'out' ? 'Check out?' : 'Check in?'"
		@close="checkin.cancel()"
	>
		<div class="flex flex-col gap-4" data-testid="checkin-confirm">
			<p class="text-sm text-ink-soft">
				{{ checkin.promptAction.value === 'out' ? 'Record your check-out at' : 'Record your check-in at' }}
			</p>
			<div class="flex flex-col items-center gap-0.5 py-2">
				<span class="font-display text-4xl font-semibold tracking-tight tabular-nums" data-testid="confirm-time">{{ liveTime }}</span>
				<span class="text-[13px] text-ink-soft">{{ liveDate }}</span>
			</div>
			<p
				v-if="checkin.error.value"
				class="text-sm rounded-control px-3 py-2"
				style="background: var(--danger-bg); color: var(--danger-text)"
				data-testid="confirm-error"
			>
				{{ checkin.error.value }}
			</p>
			<div class="flex gap-3 justify-end">
				<Button variant="ghost" data-testid="confirm-cancel" :disabled="checkin.submitting.value" @click="checkin.cancel()">Cancel</Button>
				<Button variant="solid" data-testid="confirm-record" :disabled="checkin.submitting.value" @click="checkin.confirm()">
					{{ checkin.submitting.value ? "Recording…" : (checkin.promptAction.value === 'out' ? "Check out" : "Check in") }}
				</Button>
			</div>
		</div>
	</Dialog>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from "vue"
import { useRouter } from "vue-router"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { useShiftClock } from "@/composables/useShiftClock"
import { useCheckin } from "@/composables/useCheckin"
import { useApprovals } from "@/data/approvals"
import ApprovalInboxCard from "@/components/approvals/ApprovalInboxCard.vue"
import { shiftProgress, fmtDuration, parseFrappeDateTime } from "@/utils/time"
import { missedPunchDay as findMissedPunchDay, weekStart } from "@/utils/attendance"
import { workingDaysBetween } from "@/utils/workingDays"
import { canCheckin, checkinGateNote } from "@/utils/checkinGate"
import { mountProbe } from "@/dev/mountProbe"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Dialog from "@/components/overlay/Dialog.vue"
import StatCard from "@/components/ui/StatCard.vue"
import WeekBars from "@/components/ui/WeekBars.vue"
import QuickActionTile from "@/components/ui/QuickActionTile.vue"

const router = useRouter()
const session = useSessionStore()

const TARGET = 9 * 3600

// --- date helpers ---
function iso(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}
const now = new Date()
const todayISO = iso(now)
const monthStart = iso(new Date(now.getFullYear(), now.getMonth(), 1))
// The week strip shows Mon–Fri of THIS week, whose Monday can fall in the previous
// month (e.g. Mon 30 Nov while viewing December). Fetch from whichever is earlier so
// those days carry their real attendance instead of a false "No record".
const weekStartISO = iso(weekStart(now))
const fetchFrom = weekStartISO < monthStart ? weekStartISO : monthStart

// --- resources ---
const leaveBalance = useResource({ url: "hrms.api.get_leave_balance_map", auto: true })
const approvals = useApprovals()
const timesheet = useResource({ url: "hrms.api.get_attendance_timesheet" })
const holidays = useResource({ url: "hrms.api.get_holidays_for_employee" })
// Whether the app's manual Check-in/out is available today. Office attendance is
// recorded by the biometric device; the portal button is only for an approved
// work-from-home day (or the per-employee exemption). The server enforces this on
// insert — this just gates the button so a blocked punch never gets attempted.
const checkinGate = useResource({ url: "hrms.portal_checkin_guard.portal_checkin_status", auto: true })
const canCheckinNow = computed(() => canCheckin(checkinGate.data.value))
const checkinNote = computed(() => checkinGateNote(checkinGate.data.value))

onMounted(() => {
	mountProbe("home")
	timesheet.fetch({ from_date: fetchFrom, to_date: todayISO })
})
watch(
	() => session.employee,
	(emp) => {
		if (emp) holidays.fetch({ employee: emp })
	},
	{ immediate: true }
)

// --- greeting ---
const firstName = computed(() => (session.employeeName || "there").split(" ")[0])
const hr = now.getHours()
const greeting = hr < 12 ? "Good morning" : hr < 17 ? "Good afternoon" : "Good evening"
const dateLabel = now.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" })

// --- shift (today's check-in) ---
const rows = computed(() => timesheet.data.value || [])
const checkin = useCheckin({
	timesheet,
	employee: computed(() => session.employee),
	todayISO: ref(todayISO),
	reload: () => timesheet.fetch({ from_date: fetchFrom, to_date: todayISO }),
})
const clock = useShiftClock(checkin.clockSource)
const progress = computed(() => shiftProgress(clock.elapsed.value, TARGET))

// Live clock shown in the check-in/out confirmation dialog (ticks only while open).
const liveClock = ref(new Date())
let clockTimer = null
watch(
	() => checkin.promptOpen.value,
	(open) => {
		clearInterval(clockTimer)
		if (open) {
			liveClock.value = new Date()
			clockTimer = setInterval(() => (liveClock.value = new Date()), 1000)
		}
	}
)
onBeforeUnmount(() => clearInterval(clockTimer))
const liveTime = computed(() => liveClock.value.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", second: "2-digit" }))
const liveDate = computed(() => liveClock.value.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }))
const inLabel = computed(() => {
	const t = checkin.currentTime.value
	if (!t) return "Not checked in"
	const d = parseFrappeDateTime(t)
	return d ? "In " + d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : ""
})
const shiftLine = computed(() =>
	clock.checkedIn.value ? "Checked in today" : rows.value.length ? "Not on the clock" : "No shift logged yet"
)

// --- week strip (Mon–Fri this week) ---
const holidayDates = computed(() => (holidays.data.value || []).map((h) => h.holiday_date))
const week = computed(() => {
	const holidaySet = new Set(holidayDates.value)
	const monday = new Date(now)
	const dow = (monday.getDay() + 6) % 7 // 0 = Monday
	monday.setDate(monday.getDate() - dow)
	const byDate = Object.fromEntries(rows.value.map((r) => [r.attendance_date, r]))
	const out = []
	for (let i = 0; i < 5; i++) {
		const d = new Date(monday)
		d.setDate(monday.getDate() + i)
		const key = iso(d)
		const r = byDate[key]
		const hours = r ? Number(r.working_hours) || 0 : 0
		const isPast = key < todayISO
		const isHoliday = holidaySet.has(key)
		// A check-in, a worked/leave status, or a holiday all count as "covered" —
		// only a genuinely empty past workday is hatched (a missed punch to fix).
		const covered = r && (r.in_time || ["Present", "Work From Home", "Half Day", "On Leave"].includes(r.status))
		const hatched = isPast && !covered && !isHoliday
		out.push({
			day: d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric" }),
			val: key === todayISO && clock.checkedIn.value ? "In progress" : hours ? fmtDuration(hours * 3600) : isHoliday ? "Holiday" : isPast ? "No record" : "—",
			heightPct: Math.min(100, (hours / 9) * 100) || (key === todayISO && clock.checkedIn.value ? 40 : hatched ? 100 : 0),
			tone: key === todayISO ? "accent" : "ink",
			hatched,
			ring: key === todayISO ? "2px solid var(--accent)" : null,
		})
	}
	return out
})
// Only a real employee can have a missed punch (admin / no-Employee users have no
// attendance, which would otherwise flag every past weekday and look hard-coded).
const missedPunchDay = computed(() =>
	session.employee ? findMissedPunchDay(rows.value, holidayDates.value, now, todayISO) : null
)

// --- stat cards ---
function card(type, label, href) {
	const b = (leaveBalance.data.value || {})[type]
	if (!b) return null
	const total = Number(b.allocated_leaves) || 0
	const left = Number(b.balance_leaves) || 0
	const low = total > 0 && left / total <= 0.15
	return {
		label,
		value: left,
		unit: `of ${total} days left`,
		tag: low ? "Low" : "OK",
		tagTone: low ? "low" : "ok",
		pct: total ? ((total - left) / total) * 100 : 0,
		tone: low ? "warn" : "ink",
		foot: `${(total - left).toFixed(0)} used`,
		href,
	}
}
const attendancePct = computed(() => {
	const workdays = workingDaysBetween(monthStart, todayISO, holidayDates.value)
	// rows can now reach back into the previous month (week strip) — keep this month-scoped.
	const present = rows.value.filter(
		(r) => r.attendance_date >= monthStart && ["Present", "Checked In", "Missing Punch", "Half Day", "Work From Home"].includes(r.status)
	).length
	return workdays ? Math.round((present / workdays) * 100) : 100
})
const teamPending = computed(() => approvals.rows.value.length)
const stats = computed(() => {
	const list = []
	const annual = card("Annual Leave", "Annual leave", "/leaves")
	const sick = card("Sick Leave", "Sick leave", "/leaves")
	if (annual) list.push(annual)
	if (sick) list.push(sick)
	list.push({
		label: `Attendance · ${now.toLocaleDateString("en-GB", { month: "short" })}`,
		value: attendancePct.value,
		unit: "%",
		tag: attendancePct.value >= 90 ? "On track" : "Low",
		tagTone: attendancePct.value >= 90 ? "ok" : "low",
		pct: attendancePct.value,
		tone: "accent",
		foot: "this month",
		href: "/attendance",
	})
	list.push({
		label: "To review",
		value: teamPending.value,
		unit: teamPending.value === 1 ? "request" : "requests",
		tag: teamPending.value ? "Pending" : "Clear",
		tagTone: teamPending.value ? "pending" : "ok",
		pct: teamPending.value ? 60 : 0,
		tone: "info",
		foot: session.isManager ? "from your team" : "nothing to review",
		href: "/approvals",
	})
	return list
})

// --- quick actions + keyboard shortcuts ---
const actions = [
	{ title: "Request leave", sub: "Shows your balance live", shortcut: "L", icon: "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4", href: "/leaves" },
	{ title: "Fix a missed punch", sub: "Attendance & timesheet", shortcut: "P", icon: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2", href: "/attendance" },
	{ title: "Claim expense", sub: "Tools, courses, medical", shortcut: "E", icon: "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6", href: "/expenses" },
	{ title: "Work from home", sub: "Request a WFH day", shortcut: "W", icon: "M3 4h18v12H3zM8 20h8M12 16v4", href: "/wfh" },
	{ title: "Payslips", sub: "Download & tax", shortcut: "Y", icon: "M3 10 12 4l9 6M5 10v8M19 10v8M9 10v8M15 10v8M3 20h18", href: "/salary" },
	{ title: "People hub", sub: "Policies & contacts", shortcut: "H", icon: "M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7", href: "/people-hub" },
]
const shortcutMap = Object.fromEntries(actions.map((a) => [a.shortcut.toLowerCase(), a.href]))
function onKey(e) {
	const el = document.activeElement
	if (el && ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName)) return
	if (e.metaKey || e.ctrlKey || e.altKey) return
	const to = shortcutMap[e.key.toLowerCase()]
	if (to) router.push(to)
}
onMounted(() => document.addEventListener("keydown", onKey))
onBeforeUnmount(() => document.removeEventListener("keydown", onKey))
</script>
