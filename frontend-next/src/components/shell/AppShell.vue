<template>
	<!-- Bare routes (login, invalid-employee) render without the shell chrome. -->
	<div v-if="isBare" class="min-h-screen bg-page text-ink font-sans">
		<router-view />
		<ToastHost />
	</div>

	<div v-else class="min-h-screen flex flex-wrap bg-page text-ink font-sans">
		<Sidebar />
		<!-- Mobile drawer backdrop: taps outside the open nav to dismiss it. -->
		<div
			v-if="ui.mobileNavOpen"
			data-testid="mobile-nav-backdrop"
			class="fixed inset-0 z-40 bg-black/40 lg:hidden"
			@click="ui.mobileNavOpen = false"
		/>
		<main class="flex-[999_1_560px] min-w-0 box-border p-3 lg:pl-0">
			<div class="bg-surface rounded-panel border border-line min-h-[calc(100vh-24px)] flex flex-col overflow-hidden">
				<TopBar />
				<div class="flex-1 min-w-0">
					<router-view />
				</div>
			</div>
		</main>
		<ToastHost />
		<CommandPalette :open="ui.cmdkOpen" @close="ui.cmdkOpen = false" />
	</div>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount } from "vue"
import { useRoute } from "vue-router"
import Sidebar from "./Sidebar.vue"
import TopBar from "./TopBar.vue"
import ToastHost from "@/components/overlay/ToastHost.vue"
import CommandPalette from "./CommandPalette.vue"
import { useUiStore } from "@/stores/ui"

const route = useRoute()
const ui = useUiStore()
const isBare = computed(() => !!route.meta?.bare)

function onKey(e) {
	if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
		e.preventDefault()
		ui.cmdkOpen = true
	}
}
onMounted(() => document.addEventListener("keydown", onKey))
onBeforeUnmount(() => document.removeEventListener("keydown", onKey))
</script>
