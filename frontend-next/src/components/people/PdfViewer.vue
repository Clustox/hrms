<template>
	<teleport to="body">
		<div class="fixed inset-0 z-[9000] flex flex-col bg-black/80" role="dialog" aria-modal="true" @contextmenu.prevent>
			<!-- Header: title + close only. Deliberately no download / print / open-in-tab controls. -->
			<div class="flex items-center justify-between px-4 sm:px-6 py-3 bg-surface border-b border-line shrink-0">
				<h2 class="font-display text-base font-semibold text-ink truncate pr-3">{{ title }}</h2>
				<div class="flex items-center gap-3 shrink-0">
					<span v-if="pages.length" class="text-xs text-ink-soft tabular-nums">{{ pages.length }} page{{ pages.length === 1 ? "" : "s" }}</span>
					<button data-testid="pdf-close" aria-label="Close" class="w-8 h-8 rounded-control hover:bg-muted flex items-center justify-center text-ink" @click="emit('close')">
						<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18" /></svg>
					</button>
				</div>
			</div>

			<!-- Pages: rendered to canvas so the browser's PDF toolbar (download/print) never appears. -->
			<div class="flex-1 overflow-y-auto overscroll-contain flex flex-col items-center gap-4 p-4 select-none" @contextmenu.prevent>
				<div v-if="loading" data-testid="pdf-loading" class="text-white/80 text-sm mt-10">Loading…</div>
				<div v-else-if="error" data-testid="pdf-error" class="text-white/90 text-sm mt-10 text-center max-w-xs">
					This document could not be opened. Please contact HR.
				</div>
				<canvas
					v-for="n in pages"
					:key="n"
					:ref="(el) => setCanvas(n, el)"
					class="bg-white rounded-sm shadow-lg max-w-full h-auto pointer-events-none"
				/>
			</div>
		</div>
	</teleport>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from "vue"

// Load pdf.js (and its worker) lazily, so the ~1MB bundle + worker asset are
// only pulled when a policy is actually opened — and so modules that merely
// import this component (e.g. in tests) don't eagerly resolve the worker URL.
let pdfjsLib = null
async function ensurePdfjs() {
	if (!pdfjsLib) {
		pdfjsLib = await import("pdfjs-dist")
		const workerUrl = (await import("pdfjs-dist/build/pdf.worker.min.mjs?url")).default
		pdfjsLib.GlobalWorkerOptions.workerSrc = workerUrl
	}
	return pdfjsLib
}

const props = defineProps({
	url: { type: String, required: true },
	title: { type: String, default: "" },
})
const emit = defineEmits(["close"])

const loading = ref(true)
const error = ref(false)
const pages = ref([]) // page numbers [1..n]
const canvases = {}
let doc = null
let destroyed = false

function setCanvas(n, el) {
	if (el) canvases[n] = el
}

function onKey(e) {
	if (e.key === "Escape") emit("close")
}

async function renderPage(n) {
	const canvas = canvases[n]
	if (!canvas) return
	const page = await doc.getPage(n)
	// Scale for a crisp render on high-DPI screens, capped so huge pages stay sane.
	const dpr = Math.min(typeof window !== "undefined" ? window.devicePixelRatio || 1 : 1, 2)
	const viewport = page.getViewport({ scale: 1.5 * dpr })
	canvas.width = viewport.width
	canvas.height = viewport.height
	canvas.style.width = `${viewport.width / dpr}px`
	const ctx = canvas.getContext("2d")
	await page.render({ canvasContext: ctx, viewport }).promise
}

onMounted(async () => {
	document.addEventListener("keydown", onKey)
	try {
		const lib = await ensurePdfjs()
		const res = await fetch(props.url, { credentials: "include" })
		if (!res.ok) throw new Error(`HTTP ${res.status}`)
		const data = await res.arrayBuffer()
		doc = await lib.getDocument({ data }).promise
		if (destroyed) return
		pages.value = Array.from({ length: doc.numPages }, (_, i) => i + 1)
		await nextTick()
		for (const n of pages.value) {
			if (destroyed) return
			await renderPage(n)
		}
	} catch (e) {
		error.value = true
	} finally {
		loading.value = false
	}
})

onBeforeUnmount(() => {
	destroyed = true
	document.removeEventListener("keydown", onKey)
	if (doc) doc.destroy?.()
})
</script>
