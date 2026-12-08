<template>
	<Card class="p-5 flex flex-col gap-3" data-testid="recent-requests">
		<span class="font-semibold">Recent requests</span>
		<div class="flex flex-col">
			<div
				v-for="r in rows"
				:key="r.name"
				class="flex items-center justify-between gap-3 py-2.5 border-t border-line-divider"
				data-testid="request-item"
			>
				<RouterLink
					:to="{ name: 'RequestDetail', params: { doctype: 'Attendance Request', name: r.name } }"
					class="flex flex-col min-w-0 hover:opacity-80"
					data-testid="request-open"
				>
					<span class="text-sm font-medium truncate">{{ r.reason || "Attendance request" }}</span>
					<span class="text-xs text-ink-soft">{{ r.from_date }}</span>
				</RouterLink>
				<div class="flex items-center gap-3 shrink-0">
					<a
						v-if="meta(r).finish"
						href="#"
						data-testid="finish-link"
						class="text-sm font-medium text-accent"
						@click.prevent="emit('finish', r)"
						>Finish</a
					>
					<Pill :tone="meta(r).tone">{{ meta(r).label }}</Pill>
				</div>
			</div>
			<EmptyState v-if="!rows.length">No recent requests.</EmptyState>
		</div>
	</Card>
</template>

<script setup>
import Card from "@/components/ui/Card.vue"
import Pill from "@/components/ui/Pill.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

defineProps({ rows: { type: Array, default: () => [] } })
const emit = defineEmits(["finish"])

const META = {
	Pending: { tone: "info", finish: false },
	Draft: { tone: "warn", finish: true },
	Approved: { tone: "success", finish: false },
	Rejected: { tone: "neutral", finish: false },
}
function meta(r) {
	const s = r.status && META[r.status] ? r.status : r.docstatus === 0 ? "Draft" : "Pending"
	return { label: s, ...META[s] }
}
</script>
