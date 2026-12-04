<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="expenses">
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-1.5">
				<h1 class="font-display text-4xl font-semibold tracking-tight">Expenses</h1>
				<p class="text-[15px] text-ink-soft">Claim reimbursements for tools, courses and more</p>
			</div>
			<Button variant="solid" @click="sheetOpen = true">
				<template #prefix><span class="text-lg leading-none">+</span></template>New expense
			</Button>
		</section>

		<Card class="p-5 flex flex-col gap-3">
			<div class="flex items-center justify-between gap-3 flex-wrap">
				<span class="font-semibold">Your claims</span>
				<FilterTabs v-model="status" :options="tabs" />
			</div>
			<div class="flex flex-col">
				<div v-for="c in filteredClaims" :key="c.name" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider" data-testid="expense-item">
					<RouterLink :to="{ name: 'RequestDetail', params: { doctype: 'Expense Claim', name: c.name } }" class="flex flex-col min-w-0 hover:opacity-80" data-testid="expense-open">
						<span class="text-sm font-medium truncate">{{ claimTitle(c) }}</span>
						<span class="text-xs text-ink-soft">{{ c.posting_date }} · PKR {{ fmtAmount(c.total_claimed_amount) }}</span>
					</RouterLink>
					<Pill :tone="tone(claimStatus(c))">{{ claimStatus(c) || "Draft" }}</Pill>
				</div>
				<EmptyState v-if="!filteredClaims.length">{{ allClaims.length ? "No claims match this filter." : "No expense claims yet." }}</EmptyState>
				<LoadMore :show="hasMore" :loading="loadingMore" @more="loadMore" />
			</div>
		</Card>

		<SideSheet :open="sheetOpen" title="New expense" @close="sheetOpen = false">
			<ExpenseRequestForm
				:employee="session.employee"
				:company="session.company"
				:expenseTypes="expenseTypes.data.value || []"
				@submitted="onSubmitted"
			/>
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
import EmptyState from "@/components/ui/EmptyState.vue"
import LoadMore from "@/components/ui/LoadMore.vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import FilterTabs from "@/components/ui/FilterTabs.vue"
import ExpenseRequestForm from "@/components/expense/ExpenseRequestForm.vue"
import { STATUS_TABS, matchesStatus, countByStatus } from "@/utils/statusFilter"

const session = useSessionStore()
const sheetOpen = ref(false)
const status = ref("all")
const claims = useResource({ url: "frappe.client.get_list" })
const expenseTypes = useResource({ url: "frappe.client.get_list" })

function load() {
	if (!session.employee) return
	const p = claims.fetch({
		doctype: "Expense Claim",
		filters: JSON.stringify({ employee: session.employee }),
		fields: JSON.stringify(["name", "posting_date", "total_claimed_amount", "approval_status", "status", "remark"]),
		order_by: "creation desc",
		limit_page_length: limit.value,
	})
	expenseTypes.fetch({ doctype: "Expense Claim Type", fields: JSON.stringify(["name"]), limit_page_length: 50 })
	return p
}
const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => allClaims.value, 50)
onMounted(() => mountProbe("expenses"))
useOpenOnNew(sheetOpen)
watch(() => session.employee, load, { immediate: true })

// Pill text: the workflow/payment status (Draft/Submitted/Paid/Unpaid/…) is the most
// informative label for the row.
const claimStatus = (c) => c.status || c.approval_status || ""
// Filtering/counting use the APPROVAL dimension instead: an approved claim can still be
// "Unpaid" in `status`, and must land under Approved, not Pending.
const approvalStatus = (c) => c.approval_status || c.status || ""
const allClaims = computed(() => claims.data.value || [])
const filteredClaims = computed(() => allClaims.value.filter((c) => matchesStatus(status.value, approvalStatus(c))))
const tabs = computed(() => {
	const counts = countByStatus(allClaims.value, approvalStatus)
	return STATUS_TABS.map((t) => ({ ...t, count: counts[t.key] }))
})

const fmtAmount = (n) => (Number(n) || 0).toLocaleString("en-US")
// L-1: lead with the purpose the employee typed (remark), not the raw HR-EXP id.
const claimTitle = (c) => (c.remark || "").trim() || c.title || "Expense claim"
const tone = (s) => ({ Approved: "success", Submitted: "info", Pending: "info", Rejected: "neutral", Paid: "success" }[s] || "neutral")

function onSubmitted() {
	sheetOpen.value = false
	load()
}
</script>
