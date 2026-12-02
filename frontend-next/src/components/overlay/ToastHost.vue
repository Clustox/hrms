<template>
	<teleport to="body">
		<div class="fixed left-1/2 -translate-x-1/2 bottom-7 z-[9500] flex flex-col items-center gap-2">
			<Toast
				v-for="t in toasts"
				:key="t.id"
				:message="t.message"
				:type="t.type"
				:undo="!!t.onUndo"
				@close="remove(t.id)"
				@undo="doUndo(t)"
			/>
		</div>
	</teleport>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue"
import Toast from "./Toast.vue"
import { toastBus } from "@/data/toastBus"

const toasts = ref([])
let seq = 0
let off

function push(t) {
	toasts.value.push({ id: ++seq, type: t.type || "info", message: t.message || "", onUndo: t.onUndo || null })
}
function remove(id) {
	toasts.value = toasts.value.filter((x) => x.id !== id)
}
function doUndo(t) {
	try {
		t.onUndo && t.onUndo()
	} finally {
		remove(t.id)
	}
}

onMounted(() => {
	off = toastBus.on(push)
})
onBeforeUnmount(() => off && off())
</script>
