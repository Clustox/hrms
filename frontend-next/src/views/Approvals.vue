<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-5 pb-24" data-testid="approvals">
		<section class="flex justify-between items-end flex-wrap gap-4">
			<div class="flex flex-col gap-1.5">
				<h1 class="font-display text-4xl font-semibold tracking-tight">Approvals</h1>
				<p class="text-[15px] text-ink-soft">{{ subtitle }}</p>
			</div>
			<div class="flex items-center gap-2">
				<button
					v-for="f in filters"
					:key="f.value"
					class="h-9 px-3.5 rounded-full text-sm font-medium border transition-colors"
					:class="filter === f.value ? 'border-ink bg-ink text-surface' : 'border-line-control bg-surface text-ink-nav'"
					@click="filter = f.value"
				>
					{{ f.label }}
				</button>
			</div>
		</section>

		<Card class="p-2">
			<div class="flex items-center gap-3 px-4 py-3 border-b border-line-divider">
				<input type="checkbox" data-testid="select-all" :checked="allSelected" @change="toggleAll" />
				<span class="text-[13px] text-ink-soft">{{ selected.length ? `${selected.length} selected` : "Select all" }}</span>
			</div>

			<div class="flex flex-col px-4">
				<div
					v-for="row in filtered"
					:key="row.id"
					class="flex items-center gap-3 py-3 border-b border-line-divider last:border-0"
					data-testid="approval-row"
				>
					<input
						type="checkbox"
						data-testid="row-checkbox"
						:checked="selected.includes(row.id)"
						@change="toggle(row.id)"
					/>
					<Avatar :name="row.employee_name" size="sm" />
					<RouterLink
						v-if="row.doctype && row.id"
						:to="{ name: 'RequestDetail', params: { doctype: row.doctype, name: row.id } }"
						class="flex-1 min-w-0 flex flex-col gap-0.5 hover:opacity-80"
						data-testid="approval-open"
					>
						<span class="text-sm font-semibold truncate">{{ row.employee_name }} <span class="font-normal text-ink-soft">· {{ row.type }}</span></span>
						<span class="text-[13px] text-ink-soft truncate">{{ row.detail }}</span>
					</RouterLink>
					<div v-else class="flex-1 min-w-0 flex flex-col gap-0.5">
						<span class="text-sm font-semibold truncate">{{ row.employee_name }} <span class="font-normal text-ink-soft">· {{ row.type }}</span></span>
						<span class="text-[13px] text-ink-soft truncate">{{ row.detail }}</span>
					</div>
					<Pill tone="info">Pending</Pill>
				</div>
				<EmptyState v-if="!filtered.length">You're all caught up.</EmptyState>
			</div>
		</Card>

		<!-- sticky bulk action bar -->
		<div
			v-if="selected.length"
			class="fixed bottom-0 left-0 right-0 z-[200] bg-surface border-t border-line px-7 py-4 flex items-center justify-between gap-4"
			data-testid="bulk-bar"
		>
			<span class="text-sm font-medium">{{ selected.length }} selected</span>
			<div class="flex items-center gap-2">
				<Button variant="outline" data-testid="bulk-reject" @click="run('reject')">Reject</Button>
				<Button variant="solid" data-testid="bulk-approve" @click="run('approve')">Approve</Button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue"
import { useApprovals } from "@/data/approvals"
import { mountProbe } from "@/dev/mountProbe"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

onMounted(() => mountProbe("approvals"))

const approvals = useApprovals()
const filter = ref("all")
const filters = [
	{ label: "All", value: "all" },
	{ label: "Leave", value: "Leave" },
	{ label: "Work from home", value: "Work from home" },
]
const filtered = computed(() =>
	filter.value === "all" ? approvals.rows.value : approvals.rows.value.filter((r) => r.type === filter.value)
)

// L-5: the subtitle must describe what's actually filtered. "0 pending from your
// team" under the Leave tab was misleading while a WFH sat pending overall.
const subtitle = computed(() => {
	const n = filtered.value.length
	const plural = (word) => `${n} ${word}${n === 1 ? "" : "s"}`
	if (filter.value === "Leave") return plural("leave request")
	if (filter.value === "Work from home") return plural("work-from-home request")
	return `${n} pending from your team`
})

const selected = ref([])
// Clear the selection when the type filter changes, so a bulk action can never act on
// rows the user can no longer see.
watch(filter, () => {
	selected.value = []
})
const allSelected = computed(() => filtered.value.length > 0 && filtered.value.every((r) => selected.value.includes(r.id)))
function toggle(id) {
	selected.value = selected.value.includes(id) ? selected.value.filter((x) => x !== id) : [...selected.value, id]
}
function toggleAll() {
	selected.value = allSelected.value ? [] : filtered.value.map((r) => r.id)
}

async function run(decision) {
	const rows = approvals.rows.value.filter((r) => selected.value.includes(r.id))
	const res = await approvals.bulkDecide(rows, decision)
	const done = new Set(res.done || [])
	selected.value = selected.value.filter((id) => !done.has(id)) // keep only failures selected
}
</script>
