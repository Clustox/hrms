<template>
	<div data-testid="team-attendance" class="flex flex-col gap-4">
		<template v-if="!session.isManager">
			<Card class="p-2"><EmptyState>You don't have a team to review.</EmptyState></Card>
		</template>

		<template v-else-if="drill">
			<button class="text-sm text-accent self-start" @click="drill = null">← Back to team</button>
			<TimesheetTable :rows="memberRows.data.value || []" :filename="`team-${drill}`" />
		</template>

		<template v-else>
			<Card class="p-2">
				<div
					v-for="m in list"
					:key="m.employee"
					data-testid="team-row"
					class="flex items-center justify-between px-4 py-3 border-b border-line-divider last:border-0 cursor-pointer hover:bg-muted rounded-control"
					@click="openMember(m)"
				>
					<div class="flex items-center gap-3">
						<Avatar :name="m.employee_name" size="sm" />
						<span class="text-sm font-medium">{{ m.employee_name }}</span>
					</div>
					<span class="text-sm text-ink-soft">{{ m.present ?? 0 }} present</span>
				</div>
				<EmptyState v-if="!list.length">No team attendance to show.</EmptyState>
			</Card>
		</template>
	</div>
</template>

<script setup>
import { ref, computed, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import TimesheetTable from "./TimesheetTable.vue"

const props = defineProps({ fromDate: { type: String, default: "" }, toDate: { type: String, default: "" } })
const session = useSessionStore()

const overview = useResource({ url: "hrms.api.get_timesheet_overview" })
const memberRows = useResource({ url: "hrms.api.get_team_member_attendance_timesheet" })
const drill = ref(null)

// get_timesheet_overview requires from_date/to_date and returns a { rows: [...] } envelope.
const list = computed(() => (overview.data.value && overview.data.value.rows) || [])

watch(
	() => [session.isManager, props.fromDate, props.toDate],
	([mgr, from, to]) => {
		if (mgr && from && to) overview.fetch({ scope: "subordinates", from_date: from, to_date: to })
	},
	{ immediate: true }
)

function openMember(m) {
	drill.value = m.employee
	memberRows.fetch({ employee: m.employee, from_date: props.fromDate, to_date: props.toDate })
}
</script>
