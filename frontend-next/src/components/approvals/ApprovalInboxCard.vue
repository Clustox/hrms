<template>
	<Card class="p-6 flex flex-col gap-3" data-testid="approvals-inbox">
		<div class="flex justify-between items-center">
			<div class="flex flex-col gap-1">
				<span class="text-xs font-semibold tracking-wider uppercase text-ink-soft">Needs your review</span>
				<span class="font-display text-[22px] font-semibold tracking-tight" data-testid="inbox-count">
					{{ rows.length }} team {{ rows.length === 1 ? "request" : "requests" }}
				</span>
			</div>
			<router-link to="/approvals" class="text-sm font-medium text-accent">Open inbox</router-link>
		</div>
		<div class="flex flex-col">
			<ApprovalRow
				v-for="row in rows"
				:key="row.id"
				:row="row"
				@approve="emit('decide', { row, decision: 'approve' })"
				@decline="emit('decide', { row, decision: 'reject' })"
			/>
			<EmptyState v-if="!rows.length" class="border-t border-line-divider">You're all caught up.</EmptyState>
		</div>
	</Card>
</template>

<script setup>
import Card from "@/components/ui/Card.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import ApprovalRow from "./ApprovalRow.vue"

defineProps({ rows: { type: Array, default: () => [] } })
const emit = defineEmits(["decide"])
</script>
