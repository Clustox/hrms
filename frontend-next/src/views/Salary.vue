<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="salary">
		<section class="flex flex-col gap-1.5">
			<h1 class="font-display text-4xl font-semibold tracking-tight">Salary</h1>
			<p class="text-[15px] text-ink-soft">View and download your payslips</p>
		</section>

		<Card class="overflow-hidden" data-testid="payslips">
			<div class="px-5 py-3 border-b border-line-divider font-semibold">Payslips</div>
			<div class="flex flex-col">
				<div v-for="s in slips.data.value || []" :key="s.name" class="flex items-center justify-between gap-3 px-5 py-3 border-b border-line-divider last:border-0" data-testid="slip-item">
					<div class="flex flex-col min-w-0">
						<span class="text-sm font-medium truncate">{{ period(s) }}</span>
						<span class="text-xs text-ink-soft">Net pay · PKR {{ fmtAmount(s.net_pay) }}</span>
					</div>
					<div class="flex items-center gap-3 shrink-0">
						<Pill :tone="s.docstatus === 1 ? 'success' : 'neutral'">{{ s.docstatus === 1 ? "Final" : "Draft" }}</Pill>
						<a :href="pdfUrl(s.name)" target="_blank" rel="noopener" class="text-sm font-medium text-accent" data-testid="slip-download">Download</a>
					</div>
				</div>
				<EmptyState
					v-if="!(slips.data.value || []).length"
					:icon="ICON_PAYSLIP"
					hint="Your monthly payslips appear here once HR runs payroll. Nothing to show for now."
				>No payslips yet</EmptyState>
				<LoadMore :show="hasMore" :loading="loadingMore" class="my-3" @more="loadMore" />
			</div>
		</Card>
	</div>
</template>

<script setup>
import { onMounted, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { mountProbe } from "@/dev/mountProbe"
import { useLoadMore } from "@/composables/useLoadMore"
import Card from "@/components/ui/Card.vue"
import Pill from "@/components/ui/Pill.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import LoadMore from "@/components/ui/LoadMore.vue"

const ICON_PAYSLIP = "M3 10 12 4l9 6M5 10v8M19 10v8M9 10v8M15 10v8M3 20h18"

const session = useSessionStore()
const slips = useResource({ url: "frappe.client.get_list" })

function load() {
	if (!session.employee) return
	return slips.fetch({
		doctype: "Salary Slip",
		filters: JSON.stringify({ employee: session.employee }),
		fields: JSON.stringify(["name", "start_date", "end_date", "net_pay", "docstatus"]),
		order_by: "start_date desc",
		limit_page_length: limit.value,
	})
}
const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => slips.data.value || [], 12)
onMounted(() => mountProbe("salary"))
watch(() => session.employee, load, { immediate: true })

const fmtAmount = (n) => (Number(n) || 0).toLocaleString("en-US")
const period = (s) =>
	s.start_date
		? new Date(s.start_date + "T00:00:00").toLocaleDateString("en-GB", { month: "long", year: "numeric" })
		: s.name
// No explicit format → the site's default Salary Slip print format (a named "Salary Slip"
// format may not exist in every instance).
const pdfUrl = (name) =>
	`/api/method/frappe.utils.print_format.download_pdf?doctype=Salary%20Slip&name=${encodeURIComponent(name)}&no_letterhead=0`
</script>
