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
			<span class="font-semibold">Your claims</span>
			<div class="flex flex-col">
				<div v-for="c in claims.data.value || []" :key="c.name" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider" data-testid="expense-item">
					<RouterLink :to="{ name: 'RequestDetail', params: { doctype: 'Expense Claim', name: c.name } }" class="flex flex-col min-w-0 hover:opacity-80" data-testid="expense-open">
						<span class="text-sm font-medium truncate">{{ c.title || c.name }}</span>
						<span class="text-xs text-ink-soft">{{ c.posting_date }} · PKR {{ fmtAmount(c.total_claimed_amount) }}</span>
					</RouterLink>
					<Pill :tone="tone(c.status || c.approval_status)">{{ c.status || c.approval_status || "Draft" }}</Pill>
				</div>
				<EmptyState v-if="!(claims.data.value || []).length">No expense claims yet.</EmptyState>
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
import { ref, onMounted, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { mountProbe } from "@/dev/mountProbe"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import ExpenseRequestForm from "@/components/expense/ExpenseRequestForm.vue"

const session = useSessionStore()
const sheetOpen = ref(false)
const claims = useResource({ url: "frappe.client.get_list" })
const expenseTypes = useResource({ url: "frappe.client.get_list" })

function load() {
	if (!session.employee) return
	claims.fetch({
		doctype: "Expense Claim",
		filters: JSON.stringify({ employee: session.employee }),
		fields: JSON.stringify(["name", "posting_date", "total_claimed_amount", "approval_status", "status"]),
		order_by: "creation desc",
		limit_page_length: 10,
	})
	expenseTypes.fetch({ doctype: "Expense Claim Type", fields: JSON.stringify(["name"]), limit_page_length: 50 })
}
onMounted(() => mountProbe("expenses"))
watch(() => session.employee, load, { immediate: true })

const fmtAmount = (n) => (Number(n) || 0).toLocaleString("en-US")
const tone = (s) => ({ Approved: "success", Submitted: "info", Pending: "info", Rejected: "neutral", Paid: "success" }[s] || "neutral")

function onSubmitted() {
	sheetOpen.value = false
	load()
}
</script>
