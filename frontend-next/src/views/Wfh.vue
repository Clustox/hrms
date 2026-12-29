<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5" data-testid="wfh">
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-1.5">
				<h1 class="font-display text-4xl font-semibold tracking-tight">Work from home</h1>
				<p class="text-[15px] text-ink-soft">Request and track your WFH days</p>
			</div>
			<Button variant="solid" @click="sheetOpen = true">
				<template #prefix><span class="text-lg leading-none">+</span></template>Request WFH
			</Button>
		</section>

		<Card class="p-5 flex flex-col gap-3">
			<div class="flex items-center justify-between gap-3 flex-wrap">
				<span class="font-semibold">Your requests</span>
				<FilterTabs v-model="status" :options="tabs" />
			</div>
			<div class="flex flex-col">
				<div v-for="r in filteredRequests" :key="r.name" class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider" data-testid="wfh-item">
					<RouterLink :to="{ name: 'RequestDetail', params: { doctype: 'Attendance Request', name: r.name } }" class="flex flex-col min-w-0 hover:opacity-80" data-testid="wfh-open">
						<span class="text-sm font-medium truncate">{{ r.from_date }}<span v-if="r.to_date !== r.from_date"> – {{ r.to_date }}</span></span>
						<span class="text-xs text-ink-soft truncate">{{ r.explanation || "Work from home" }}</span>
					</RouterLink>
					<Pill :tone="tone(r.status)">{{ r.status || "Pending" }}</Pill>
				</div>
				<EmptyState v-if="!filteredRequests.length">{{ allRequests.length ? "No requests match this filter." : "No WFH requests yet." }}</EmptyState>
				<LoadMore :show="hasMore" :loading="loadingMore" @more="loadMore" />
			</div>
		</Card>

		<SideSheet :open="sheetOpen" title="Request work from home" @close="sheetOpen = false">
			<RequestForm :employee="session.employee" defaultReason="Work From Home" @submitted="onSubmitted" />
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
import RequestForm from "@/components/attendance/RequestForm.vue"
import { STATUS_TABS, matchesStatus, countByStatus } from "@/utils/statusFilter"

const session = useSessionStore()
const sheetOpen = ref(false)
const status = ref("all")
const requests = useResource({ url: "frappe.client.get_list" })

function load() {
	if (!session.employee) return
	return requests.fetch({
		doctype: "Attendance Request",
		filters: JSON.stringify({ employee: session.employee, reason: "Work From Home" }),
		fields: JSON.stringify(["name", "from_date", "to_date", "status", "explanation"]),
		order_by: "creation desc",
		limit_page_length: limit.value,
	})
}
const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => allRequests.value, 50)
onMounted(() => mountProbe("wfh"))
useOpenOnNew(sheetOpen)
watch(() => session.employee, load, { immediate: true })

const allRequests = computed(() => requests.data.value || [])
const filteredRequests = computed(() => allRequests.value.filter((r) => matchesStatus(status.value, r.status)))
const tabs = computed(() => {
	const c = countByStatus(allRequests.value, (r) => r.status)
	return STATUS_TABS.map((t) => ({ ...t, count: c[t.key] }))
})

const tone = (s) => ({ Approved: "success", Pending: "info", Rejected: "neutral" }[s] || "info")
function onSubmitted() {
	sheetOpen.value = false
	load()
}
</script>
