<template>
	<teleport to="body">
		<div v-if="open" class="fixed inset-0 z-[9000] flex items-center justify-center p-4">
			<div class="absolute inset-0 bg-black/30" data-testid="scrim" @click="emit('close')" />
			<div
				ref="panel"
				role="dialog"
				aria-modal="true"
				class="relative z-10 bg-surface rounded-panel border border-line w-full max-w-md p-6 shadow-[0_24px_60px_-20px_rgba(14,17,22,.45)]"
			>
				<h2 v-if="title" class="font-display text-lg font-semibold text-ink mb-3">{{ title }}</h2>
				<slot />
			</div>
		</div>
	</teleport>
</template>

<script setup>
import { ref, watch, nextTick, onBeforeUnmount } from "vue"
import { useFocusTrap } from "@/composables/useFocusTrap"
import { useOverlay } from "@/composables/useOverlay"

const props = defineProps({
	open: { type: Boolean, default: false },
	title: { type: String, default: "" },
})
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
		} else {
			teardown()
		}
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
