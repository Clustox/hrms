<template>
	<div class="p-7 max-w-[720px] mx-auto flex flex-col gap-5" data-testid="notifications">
		<h1 class="font-display text-4xl font-semibold tracking-tight">Notifications</h1>
		<Card class="p-2 flex flex-col">
			<div
				v-for="n in list.data.value || []"
				:key="n.name"
				class="flex items-start gap-3 px-4 py-3 border-b border-line-divider last:border-0"
				data-testid="notif-item"
			>
				<span class="w-2 h-2 rounded-full mt-1.5 shrink-0" :class="n.read ? 'bg-transparent' : 'bg-accent'" />
				<div class="flex flex-col min-w-0">
					<span class="text-sm" :class="n.read ? 'text-ink-soft' : 'font-medium'">{{ stripHtml(n.subject) }}</span>
					<span class="text-xs text-ink-label">{{ ago(n.creation) }}</span>
				</div>
			</div>
			<EmptyState
				v-if="!(list.data.value || []).length"
				:icon="ICON_BELL"
				hint="Alerts about your leaves, attendance and approvals will show up here."
			>You're all caught up</EmptyState>
			<LoadMore :show="hasMore" :loading="loadingMore" @more="loadMore" />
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
import EmptyState from "@/components/ui/EmptyState.vue"
import LoadMore from "@/components/ui/LoadMore.vue"

const ICON_BELL = "M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9zM10 20a2 2 0 0 0 4 0"

const session = useSessionStore()
const list = useResource({ url: "frappe.client.get_list" })

function load() {
	if (!session.user) return
	return list.fetch({
		doctype: "Notification Log",
		filters: JSON.stringify({ for_user: session.user }),
		fields: JSON.stringify(["name", "subject", "creation", "read"]),
		order_by: "creation desc",
		limit_page_length: limit.value,
	})
}
const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => list.data.value || [], 20)
onMounted(() => mountProbe("notifications"))
watch(() => session.user, load, { immediate: true })

const stripHtml = (s) => String(s || "").replace(/<[^>]*>/g, "")
const ago = (iso) => {
	if (!iso) return ""
	const d = new Date(String(iso).replace(" ", "T"))
	return Number.isNaN(d.getTime()) ? "" : d.toLocaleString("en-GB", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })
}
</script>
