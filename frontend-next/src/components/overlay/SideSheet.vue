<template>
	<teleport to="body">
		<div v-if="open" class="fixed inset-0 z-[9000] flex justify-end">
			<div class="absolute inset-0 bg-black/30" data-testid="scrim" @click="emit('close')" />
			<div
				ref="panel"
				role="dialog"
				aria-modal="true"
				class="relative z-10 h-full w-full max-w-md bg-surface border-l border-line shadow-[0_24px_60px_-20px_rgba(14,17,22,.45)] flex flex-col"
			>
				<div class="flex items-center justify-between px-6 py-4 border-b border-line-divider shrink-0">
					<h2 class="font-display text-lg font-semibold text-ink">{{ title }}</h2>
					<button aria-label="Close" class="w-8 h-8 rounded-control hover:bg-muted flex items-center justify-center" @click="emit('close')">
						<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18" /></svg>
					</button>
				</div>
				<div class="flex-1 overflow-y-auto p-6"><slot /></div>
			</div>
		</div>
	</teleport>
</template>

<script setup>
import { ref, watch, nextTick, onBeforeUnmount } from "vue"
import { useFocusTrap } from "@/composables/useFocusTrap"
import { useOverlay } from "@/composables/useOverlay"

const props = defineProps({ open: { type: Boolean, default: false }, title: { type: String, default: "" } })
const emit = defineEmits(["close"])

const panel = ref(null)
const trap = useFocusTrap(() => panel.value)
const overlay = useOverlay()
let myId = null

function onKey(e) {
	if (e.key === "Escape") emit("close")
}
watch(
	() => props.open,
	async (v) => {
		if (v) {
			myId = overlay.register()
			document.addEventListener("keydown", onKey)
			await nextTick()
			trap.activate()
		} else teardown()
	},
	{ immediate: true }
)
function teardown() {
	trap.deactivate()
	document.removeEventListener("keydown", onKey)
	if (myId) {
		overlay.release(myId)
		myId = null
	}
}
onBeforeUnmount(teardown)
</script>
