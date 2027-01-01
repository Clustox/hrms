<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="leaves">
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-1.5">
				<h1 class="font-display text-4xl font-semibold tracking-tight">Leaves</h1>
				<p class="text-[15px] text-ink-soft">Your balances and requests</p>
			</div>
			<Button variant="solid" @click="sheetOpen = true">
				<template #prefix><span class="text-lg leading-none">+</span></template>Request leave
			</Button>
		</section>

		<!-- balance cards -->
		<section class="grid gap-4" style="grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr))" data-testid="balance-cards">
			<Card
				v-for="(b, type) in balanceMap"
				:key="type"
				class="p-5 flex flex-col gap-3"
				:class="{ 'opacity-60': b.eligible === false }"
				:data-testid="b.eligible === false ? 'balance-card-locked' : 'balance-card'"
			>
				<span class="text-[13px] font-medium text-ink-soft">{{ type }}</span>
				<div class="flex items-baseline gap-1.5">
					<span class="font-display text-3xl font-semibold tnum">{{ b.balance_leaves }}</span>
					<span class="text-sm text-ink-soft">of {{ b.allocated_leaves }} left</span>
				</div>
				<!-- A type gated by applicable_after (e.g. Annual after 182 days, Hajj/Maternity
				     after 365): the allocation exists but you can't apply yet, so show it locked
				     rather than as a usable balance. It unlocks on its own on eligible_from. -->
				<span v-if="b.eligible === false" class="text-xs text-ink-soft flex items-center gap-1.5" data-testid="locked">
					<span aria-hidden="true">🔒</span>
					<span>Eligible from {{ fmtDateDisplay(b.eligible_from) }}</span>
				</span>
				<ProgressBar v-else :pct="pct(b)" :tone="pct(b) < 15 ? 'warn' : 'accent'" />
			</Card>
			<Card v-if="!Object.keys(balanceMap).length" class="p-5"><EmptyState>No leave balances yet.</EmptyState></Card>
		</section>

		<!-- my leaves -->
		<Card class="p-5 flex flex-col gap-3">
			<div class="flex items-center justify-between gap-3 flex-wrap">
				<span class="font-semibold">Your leaves</span>
				<FilterTabs v-model="status" :options="tabs" />
			</div>
			<div class="flex flex-col">
				<div v-for="l in filteredLeaves" :key="l.name" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider" data-testid="leave-item">
					<RouterLink :to="{ name: 'RequestDetail', params: { doctype: 'Leave Application', name: l.name } }" class="flex flex-col min-w-0 hover:opacity-80" data-testid="leave-open">
						<span class="text-sm font-medium truncate">{{ l.leave_type }}</span>
						<span class="text-xs text-ink-soft">{{ l.from_date }}<span v-if="l.to_date !== l.from_date"> – {{ l.to_date }}</span> · {{ l.total_leave_days }} day{{ l.total_leave_days === 1 ? "" : "s" }}</span>
					</RouterLink>
					<Pill :tone="tone(l.status)">{{ l.status }}</Pill>
				</div>
				<EmptyState v-if="!filteredLeaves.length">{{ allLeaves.length ? "No leaves match this filter." : "No leaves yet." }}</EmptyState>
				<LoadMore :show="hasMore" :loading="loadingMore" @more="loadMore" />
			</div>
		</Card>

		<SideSheet :open="sheetOpen" title="Request leave" @close="sheetOpen = false">
			<LeaveRequestForm :employee="session.employee" :balanceMap="balanceMap" :holidays="holidayDates" @submitted="onSubmitted" />
		</SideSheet>
	</div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { mountProbe } from "@/dev/mountProbe"
import { useOpenOnNew } from "@/composables/useOpenOnNew"
import { useLoadMore } from "@/composables/useLoadMore"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import ProgressBar from "@/components/ui/ProgressBar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import LoadMore from "@/components/ui/LoadMore.vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import FilterTabs from "@/components/ui/FilterTabs.vue"
import LeaveRequestForm from "@/components/leave/LeaveRequestForm.vue"
import { STATUS_TABS, matchesStatus, countByStatus } from "@/utils/statusFilter"
import { fmtDateDisplay } from "@/utils/pickers"

const session = useSessionStore()
const sheetOpen = ref(false)
const status = ref("all")

const leaveBalance = useResource({ url: "hrms.api.get_leave_balance_map", auto: true })
const myLeaves = useResource({ url: "hrms.api.get_leave_applications" })
const holidays = useResource({ url: "hrms.api.get_holidays_for_employee" })

const balanceMap = computed(() => leaveBalance.data.value || {})
const holidayDates = computed(() => (holidays.data.value || []).map((h) => h.holiday_date))

const allLeaves = computed(() => myLeaves.data.value || [])
const filteredLeaves = computed(() => allLeaves.value.filter((l) => matchesStatus(status.value, l.status)))
const tabs = computed(() => {
	const c = countByStatus(allLeaves.value, (l) => l.status)
	return STATUS_TABS.map((t) => ({ ...t, count: c[t.key] }))
})

function load() {
	if (!session.employee) return
	return myLeaves.fetch({ employee: session.employee, limit: limit.value })
}
const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => allLeaves.value, 50)

onMounted(() => mountProbe("leaves"))
useOpenOnNew(sheetOpen)
watch(
	() => session.employee,
	(e) => {
		if (e) {
			load()
			holidays.fetch({ employee: e })
		}
	},
	{ immediate: true }
)

const pct = (b) => {
	const a = Number(b.allocated_leaves) || 0
	return a ? (Number(b.balance_leaves) / a) * 100 : 0
}
const tone = (s) => ({ Approved: "success", Pending: "info", Rejected: "neutral", Cancelled: "neutral" }[s] || "info")

function onSubmitted() {
	sheetOpen.value = false
	if (session.employee) {
		load()
		leaveBalance.reload()
	}
}
</script>
