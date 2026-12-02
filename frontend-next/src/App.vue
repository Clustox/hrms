<template>
	<AppShell />
</template>

<script setup>
import { onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import AppShell from "@/components/shell/AppShell.vue"
import { useSessionStore } from "@/stores/session"

const route = useRoute()
const router = useRouter()
const session = useSessionStore()

onMounted(async () => {
	if (session.booted) return
	await session.boot()
	// A signed-in user with no Employee record (boot succeeded, employee null) belongs on
	// the invalid-employee screen — not a broken dashboard. A failed boot is left alone.
	if (!session.employee && !session.bootFailed && !route.meta?.bare && route.name !== "InvalidEmployee") {
		router.replace("/invalid-employee")
	}
})
</script>
