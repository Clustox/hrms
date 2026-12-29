<template>
	<Dialog :open="open" title="Jump to" @close="emit('close')">
		<input
			ref="input"
			v-model="q"
			data-testid="cmdk-input"
			placeholder="Search or jump to…"
			class="w-full h-11 px-3 rounded-control border border-line-control bg-surface text-sm mb-2"
			@keydown.enter.prevent="go(flat[0])"
		/>
		<div class="flex flex-col max-h-[320px] overflow-auto">
			<template v-if="filteredActions.length">
				<span class="text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-label px-3 pt-2 pb-1">Actions</span>
				<button
					v-for="item in filteredActions"
					:key="item.label"
					data-testid="cmdk-item"
					class="flex items-center gap-2.5 px-3 h-10 rounded-control hover:bg-muted text-left text-sm"
					@click="go(item)"
				>
					<span class="w-6 h-6 rounded-md bg-muted text-accent flex items-center justify-center shrink-0"><Icon :path="item.icon" :size="14" /></span>
					{{ item.label }}
				</button>
			</template>

			<template v-if="filteredNavs.length">
				<span class="text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-label px-3 pt-2.5 pb-1">Go to</span>
				<button
					v-for="item in filteredNavs"
					:key="item.to"
					data-testid="cmdk-item"
					class="flex items-center gap-3 px-3 h-10 rounded-control hover:bg-muted text-left text-sm"
					@click="go(item)"
				>
					{{ item.label }}
				</button>
			</template>

			<EmptyState v-if="!flat.length">No matches.</EmptyState>
		</div>
	</Dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from "vue"
import { useRouter } from "vue-router"
import Dialog from "@/components/overlay/Dialog.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import Icon from "@/components/ui/Icon.vue"

const props = defineProps({ open: { type: Boolean, default: false } })
const emit = defineEmits(["close"])
const router = useRouter()

const q = ref("")
const input = ref(null)

// Quick actions deep-link to a create form via ?new=1, which each view opens on
// mount — so ⌘K does things, not just navigate (L-4).
const ICON_PLUS = "M12 5v14M5 12h14"
const ICON_CLOCK = "M12 7v5l3 2"
const actions = [
	{ label: "New leave request", to: { path: "/leaves", query: { new: "1" } }, icon: ICON_PLUS },
	{ label: "New expense claim", to: { path: "/expenses", query: { new: "1" } }, icon: ICON_PLUS },
	{ label: "New work-from-home request", to: { path: "/wfh", query: { new: "1" } }, icon: ICON_PLUS },
	{ label: "Check in / out", to: { path: "/home" }, icon: ICON_CLOCK },
]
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
const match = (list) => {
	const s = q.value.toLowerCase().trim()
	return s ? list.filter((i) => i.label.toLowerCase().includes(s)) : list
}
const filteredActions = computed(() => match(actions))
const filteredNavs = computed(() => match(items))
// Enter activates the first result overall — actions rank above navigation.
const flat = computed(() => [...filteredActions.value, ...filteredNavs.value])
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
