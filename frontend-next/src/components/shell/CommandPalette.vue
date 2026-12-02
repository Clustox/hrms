<template>
	<Dialog :open="open" title="Jump to" @close="emit('close')">
		<input
			ref="input"
			v-model="q"
			data-testid="cmdk-input"
			placeholder="Search or jump to…"
			class="w-full h-11 px-3 rounded-control border border-line-control bg-surface text-sm mb-2"
			@keydown.enter.prevent="go(filtered[0])"
		/>
		<div class="flex flex-col max-h-[300px] overflow-auto">
			<button
				v-for="item in filtered"
				:key="item.to"
				data-testid="cmdk-item"
				class="flex items-center gap-3 px-3 h-10 rounded-control hover:bg-muted text-left text-sm"
				@click="go(item)"
			>
				{{ item.label }}
			</button>
			<EmptyState v-if="!filtered.length">No matches.</EmptyState>
		</div>
	</Dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from "vue"
import { useRouter } from "vue-router"
import Dialog from "@/components/overlay/Dialog.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

const props = defineProps({ open: { type: Boolean, default: false } })
const emit = defineEmits(["close"])
const router = useRouter()

const q = ref("")
const input = ref(null)
const items = [
	{ label: "Home", to: "/home" },
	{ label: "Attendance", to: "/attendance" },
	{ label: "Leaves", to: "/leaves" },
	{ label: "Work from home", to: "/wfh" },
	{ label: "Expenses", to: "/expenses" },
	{ label: "Salary & payslips", to: "/salary" },
	{ label: "Approvals", to: "/approvals" },
	{ label: "People Hub", to: "/people-hub" },
	{ label: "Profile", to: "/profile" },
	{ label: "Notifications", to: "/notifications" },
]
const filtered = computed(() => {
	const s = q.value.toLowerCase().trim()
	return s ? items.filter((i) => i.label.toLowerCase().includes(s)) : items
})
function go(item) {
	if (!item) return
	router.push(item.to)
	emit("close")
}
watch(
	() => props.open,
	async (v) => {
		if (v) {
			q.value = ""
			await nextTick()
			input.value && input.value.focus()
		}
	}
)
</script>
