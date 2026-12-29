<template>
	<div
		class="relative rounded-card overflow-hidden border border-line bg-surface aspect-[16/7] sm:aspect-[16/6]"
		@mouseenter="pause"
		@mouseleave="resume"
	>
		<!-- Stacked slides; the active one fades in. -->
		<div
			v-for="(ph, i) in photos"
			:key="ph.name"
			data-testid="slide"
			:data-active="i === active"
			class="absolute inset-0 transition-opacity duration-700"
			:class="i === active ? 'opacity-100' : 'opacity-0 pointer-events-none'"
		>
			<img :src="ph.image" :alt="ph.caption || ph.event || ''" class="w-full h-full object-cover" />
			<div v-if="ph.caption || ph.event" class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/70 to-transparent p-4">
				<span v-if="i === active" data-testid="slider-caption" class="text-sm font-medium text-white drop-shadow">{{ ph.caption || ph.event }}</span>
			</div>
		</div>

		<!-- Controls + dots (only when there's more than one photo). -->
		<template v-if="photos.length > 1">
			<button
				data-testid="slider-prev"
				type="button"
				aria-label="Previous photo"
				class="absolute left-2 top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-black/35 hover:bg-black/55 text-white flex items-center justify-center transition"
				@click="go(active - 1)"
			>
				<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6" /></svg>
			</button>
			<button
				data-testid="slider-next"
				type="button"
				aria-label="Next photo"
				class="absolute right-2 top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-black/35 hover:bg-black/55 text-white flex items-center justify-center transition"
				@click="go(active + 1)"
			>
				<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg>
			</button>
			<div class="absolute inset-x-0 bottom-2 flex justify-center gap-1.5">
				<button
					v-for="(ph, i) in photos"
					:key="ph.name"
					data-testid="dot"
					:data-active="i === active"
					type="button"
					:aria-label="`Go to photo ${i + 1}`"
					class="w-2 h-2 rounded-full transition"
					:class="i === active ? 'bg-white' : 'bg-white/45 hover:bg-white/70'"
					@click="go(i)"
				/>
			</div>
		</template>
	</div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue"

const props = defineProps({
	photos: { type: Array, default: () => [] },
	interval: { type: Number, default: 5000 },
})

const active = ref(0)
let timer = null

const count = () => props.photos.length
function go(i) {
	const n = count()
	if (n === 0) return
	active.value = ((i % n) + n) % n
}

const reducedMotion = () =>
	typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches

function start() {
	stop()
	if (count() > 1 && !reducedMotion()) {
		timer = setInterval(() => go(active.value + 1), props.interval)
	}
}
function stop() {
	if (timer) {
		clearInterval(timer)
		timer = null
	}
}
const pause = stop
const resume = start

onMounted(start)
onBeforeUnmount(stop)
</script>
