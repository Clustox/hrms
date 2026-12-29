<template>
	<div :data-testid="testid || null" class="h-11 px-3 rounded-control border border-line-control bg-surface flex items-center gap-1.5 focus-within:ring-2 focus-within:ring-accent/40">
		<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="text-ink-soft shrink-0">
			<circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" />
		</svg>
		<input
			:value="hour"
			:data-testid="testid ? `${testid}-hour` : null"
			inputmode="numeric"
			maxlength="2"
			placeholder="12"
			aria-label="Hour"
			class="w-6 bg-transparent text-sm text-ink text-center outline-none"
			@input="onHour($event.target.value)"
			@blur="blurHour"
		/>
		<span class="text-ink-soft">:</span>
		<input
			:value="minute"
			:data-testid="testid ? `${testid}-minute` : null"
			inputmode="numeric"
			maxlength="2"
			placeholder="00"
			aria-label="Minute"
			class="w-6 bg-transparent text-sm text-ink text-center outline-none"
			@input="onMinute($event.target.value)"
			@blur="blurMinute"
		/>
		<div class="ml-auto flex rounded-control border border-line-control overflow-hidden" role="group" aria-label="AM or PM">
			<button
				type="button"
				:data-testid="testid ? `${testid}-am` : null"
				class="px-2.5 h-7 text-xs transition-colors"
				:class="ampm === 'AM' ? 'bg-accent text-white' : 'text-ink-soft hover:bg-muted'"
				:aria-pressed="ampm === 'AM'"
				@click="setAmpm('AM')"
			>AM</button>
			<button
				type="button"
				:data-testid="testid ? `${testid}-pm` : null"
				class="px-2.5 h-7 text-xs transition-colors border-l border-line-control"
				:class="ampm === 'PM' ? 'bg-accent text-white' : 'text-ink-soft hover:bg-muted'"
				:aria-pressed="ampm === 'PM'"
				@click="setAmpm('PM')"
			>PM</button>
		</div>
	</div>
</template>

<script setup>
import { ref, watch } from "vue"
import { from24h, to24h, pad2 } from "@/utils/pickers"

const props = defineProps({
	modelValue: { type: String, default: "" },
	testid: { type: String, default: "" },
})
const emit = defineEmits(["update:modelValue"])

const hour = ref("")
const minute = ref("")
const ampm = ref("AM")

function load(v) {
	const t = from24h(v)
	if (t) {
		hour.value = String(t.hour12)
		minute.value = pad2(t.minute)
		ampm.value = t.ampm
	} else {
		hour.value = ""
		minute.value = ""
		ampm.value = "AM"
	}
}
load(props.modelValue)

// Only overwrite local fields when the value changes from OUTSIDE (e.g. reset); don't
// clobber what the user is typing with our own echo.
watch(() => props.modelValue, (v) => {
	if (v !== to24h(+hour.value, +minute.value, ampm.value)) load(v)
})

function emitValue() {
	// Both fields must be filled — an empty string coerces to 0, which would silently
	// emit a valid "00:MM"/"HH:00" the user never entered.
	if (hour.value === "" || minute.value === "") {
		emit("update:modelValue", "")
		return
	}
	emit("update:modelValue", to24h(+hour.value, +minute.value, ampm.value) || "")
}
function onHour(v) {
	hour.value = v.replace(/\D/g, "").slice(0, 2)
	emitValue()
}
function onMinute(v) {
	minute.value = v.replace(/\D/g, "").slice(0, 2)
	emitValue()
}
function blurHour() {
	const n = +hour.value
	if (n >= 1 && n <= 12) hour.value = String(n)
	else if (hour.value !== "") hour.value = ""
	emitValue()
}
function blurMinute() {
	const n = +minute.value
	if (minute.value !== "" && n >= 0 && n <= 59) minute.value = pad2(n)
	else if (minute.value !== "") minute.value = ""
	emitValue()
}
function setAmpm(v) {
	ampm.value = v
	emitValue()
}
</script>
