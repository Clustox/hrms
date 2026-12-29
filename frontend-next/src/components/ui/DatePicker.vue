<template>
	<div ref="root" class="relative" :data-testid="testid || null">
		<button
			type="button"
			class="h-11 w-full px-3 rounded-control border border-line-control bg-surface text-sm text-left flex items-center justify-between gap-2 focus:outline-none focus:ring-2 focus:ring-accent/40"
			:aria-label="label || 'Choose date'"
			:aria-expanded="open"
			@click="toggle"
		>
			<span :class="modelValue ? 'text-ink' : 'text-ink-soft'">{{ display }}</span>
			<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="text-ink-soft shrink-0">
				<rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" />
			</svg>
		</button>

		<div v-if="open" class="absolute z-30 mt-1 w-[18rem] max-w-[calc(100vw-2rem)] p-3 rounded-control border border-line-control bg-raised shadow-lg" data-testid="datepicker-panel">
			<div class="flex items-center justify-between mb-2">
				<button type="button" class="h-8 w-8 grid place-items-center rounded-control hover:bg-muted text-ink" aria-label="Previous month" @click="step(-1)">
					<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6" /></svg>
				</button>
				<span class="text-sm font-semibold text-ink font-display">{{ heading }}</span>
				<button type="button" class="h-8 w-8 grid place-items-center rounded-control hover:bg-muted text-ink" aria-label="Next month" @click="step(1)">
					<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6" /></svg>
				</button>
			</div>
			<div class="grid grid-cols-7 gap-0.5 mb-1">
				<span v-for="w in weekdays" :key="w" class="h-7 grid place-items-center text-[11px] text-ink-label">{{ w }}</span>
			</div>
			<div class="grid grid-cols-7 gap-0.5">
				<button
					v-for="cell in cells"
					:key="cell.key"
					type="button"
					:disabled="cell.disabled"
					:data-testid="cell.inMonth ? `day-${cell.d}` : null"
					class="h-9 grid place-items-center text-sm rounded-full transition-colors"
					:class="cellClass(cell)"
					@click="pick(cell)"
				>
					{{ cell.d }}
				</button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from "vue"
import { parseYMD, ymd, fmtDateDisplay, monthGrid, addMonths, monthLabel } from "@/utils/pickers"

const props = defineProps({
	modelValue: { type: String, default: "" },
	min: { type: String, default: "" },
	max: { type: String, default: "" },
	placeholder: { type: String, default: "Select date" },
	label: { type: String, default: "" },
	testid: { type: String, default: "" },
})
const emit = defineEmits(["update:modelValue"])

const root = ref(null)
const open = ref(false)
const weekdays = ["M", "T", "W", "T", "F", "S", "S"]

const today = (() => {
	const n = new Date()
	return ymd(n.getFullYear(), n.getMonth() + 1, n.getDate())
})()

const view = ref(initView())
function initView() {
	const p = parseYMD(props.modelValue) || parseYMD(today)
	return { year: p.y, month: p.m }
}

const display = computed(() => fmtDateDisplay(props.modelValue) || props.placeholder)
const heading = computed(() => monthLabel(view.value.year, view.value.month))

const cells = computed(() =>
	monthGrid(view.value.year, view.value.month).flat().map((c) => {
		const key = ymd(c.y, c.m, c.d)
		const disabled = Boolean((props.min && key < props.min) || (props.max && key > props.max))
		return { ...c, key, disabled, selected: key === props.modelValue, today: key === today }
	})
)

function cellClass(cell) {
	if (cell.selected) return "bg-accent text-white font-semibold"
	if (cell.disabled) return "text-ink-label opacity-40 cursor-not-allowed"
	const base = cell.inMonth ? "text-ink hover:bg-muted" : "text-ink-label hover:bg-muted"
	return cell.today ? `${base} ring-1 ring-accent/60` : base
}

function toggle() {
	open.value = !open.value
	if (open.value) view.value = initView()
}
function step(delta) {
	const n = addMonths(view.value.year, view.value.month, delta)
	view.value = n
}
function pick(cell) {
	if (cell.disabled) return
	emit("update:modelValue", cell.key)
	open.value = false
}

function onDocDown(e) {
	if (open.value && root.value && !root.value.contains(e.target)) open.value = false
}
function onKey(e) {
	if (e.key === "Escape") open.value = false
}
onMounted(() => {
	document.addEventListener("mousedown", onDocDown)
	document.addEventListener("keydown", onKey)
})
onBeforeUnmount(() => {
	document.removeEventListener("mousedown", onDocDown)
	document.removeEventListener("keydown", onKey)
})
watch(() => props.modelValue, (v) => {
	const p = parseYMD(v)
	if (p) view.value = { year: p.y, month: p.m }
})
</script>
