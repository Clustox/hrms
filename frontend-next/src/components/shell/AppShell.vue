<template>
	<!-- Bare routes (login, invalid-employee) render without the shell chrome. -->
	<div v-if="isBare" class="min-h-screen bg-page text-ink font-sans">
		<router-view />
		<ToastHost />
	</div>

	<div v-else class="min-h-screen flex flex-wrap bg-page text-ink font-sans">
		<Sidebar />
		<main class="flex-[999_1_560px] min-w-0 box-border p-3 pl-0 max-[900px]:pl-3">
			<div class="bg-surface rounded-panel border border-line min-h-[calc(100vh-24px)] flex flex-col overflow-hidden">
				<TopBar />
				<div class="flex-1 min-w-0">
					<router-view />
				</div>
			</div>
		</main>
		<ToastHost />
	</div>
</template>

<script setup>
import { computed } from "vue"
import { useRoute } from "vue-router"
import Sidebar from "./Sidebar.vue"
import TopBar from "./TopBar.vue"
import ToastHost from "@/components/overlay/ToastHost.vue"

const route = useRoute()
const isBare = computed(() => !!route.meta?.bare)
</script>
