<template>
	<div class="flex items-center gap-3 py-3 border-t border-line-divider" data-testid="approval-row">
		<Avatar :name="row.employee_name" size="sm" />
		<RouterLink
			v-if="row.doctype && row.id"
			:to="{ name: 'RequestDetail', params: { doctype: row.doctype, name: row.id } }"
			class="flex-1 min-w-0 flex flex-col gap-0.5 hover:opacity-80"
			data-testid="approval-open"
		>
			<span class="text-sm font-semibold truncate">
				{{ row.employee_name }}
				<span class="font-normal text-ink-soft">· {{ row.type }}</span>
			</span>
			<span class="text-[13px] text-ink-soft truncate">{{ row.detail }}</span>
		</RouterLink>
		<div v-else class="flex-1 min-w-0 flex flex-col gap-0.5">
			<span class="text-sm font-semibold truncate">
				{{ row.employee_name }}
				<span class="font-normal text-ink-soft">· {{ row.type }}</span>
			</span>
			<span class="text-[13px] text-ink-soft truncate">{{ row.detail }}</span>
		</div>
		<button
			aria-label="Decline"
			data-testid="decline-btn"
			class="w-9 h-9 rounded-control border border-line-control bg-surface text-ink-nav flex items-center justify-center active:scale-95 transition-transform"
			@click="emit('decline')"
		>
			<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18" /></svg>
		</button>
		<button
			aria-label="Approve"
			data-testid="approve-btn"
			class="w-9 h-9 rounded-control bg-ink text-surface flex items-center justify-center active:scale-95 transition-transform"
			@click="emit('approve')"
		>
			<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>
		</button>
	</div>
</template>

<script setup>
import Avatar from "@/components/ui/Avatar.vue"
defineProps({ row: { type: Object, required: true } })
const emit = defineEmits(["approve", "decline"])
</script>
