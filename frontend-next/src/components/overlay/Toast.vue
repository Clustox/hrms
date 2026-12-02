<template>
	<div
		role="status"
		class="toast flex items-center justify-between gap-3 pl-[18px] pr-3 py-3 rounded-button bg-ink text-surface shadow-[0_20px_40px_-16px_rgba(14,17,22,.5)] min-w-[280px] max-w-[92vw]"
	>
		<span class="text-sm flex items-center gap-2">
			<span v-if="type === 'error'" class="w-2 h-2 rounded-full bg-red-400 shrink-0" />
			{{ message }}
		</span>
		<button
			v-if="undo"
			data-testid="toast-undo"
			class="h-[34px] px-3 rounded-control bg-white/15 text-surface text-sm font-semibold active:scale-95 transition-transform shrink-0"
			@click="emit('undo')"
		>
			Undo
		</button>
	</div>
</template>

<script setup>
import { onMounted, onBeforeUnmount } from "vue"

const props = defineProps({
	message: { type: String, default: "" },
	type: { type: String, default: "info" },
	duration: { type: Number, default: 4500 },
	undo: { type: Boolean, default: false },
})
const emit = defineEmits(["close", "undo"])

let timer
onMounted(() => {
	timer = setTimeout(() => emit("close"), props.duration)
})
onBeforeUnmount(() => clearTimeout(timer))
</script>
