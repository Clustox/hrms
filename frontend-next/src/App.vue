<template>
	<AppShell />
</template>

<script setup>
import { onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import AppShell from "@/components/shell/AppShell.vue"
import { useSessionStore } from "@/stores/session"
import { hardRedirect } from "@/utils/nav"

const route = useRoute()
const router = useRouter()
const session = useSessionStore()

onMounted(async () => {
	if (session.booted) return
	await session.boot()
	// Session expired under a stale cookie (guard let us in, server said 401/403): send the
	// user to sign in rather than leaving them on a shell of empty cards.
	if (session.authExpired && !route.meta?.bare) {
		hardRedirect("/login")
		return
	}
	// A signed-in user with no Employee record (boot succeeded, employee null) belongs on
	// the invalid-employee screen — not a broken dashboard. A failed boot is left alone.
	if (!session.employee && !session.bootFailed && !route.meta?.bare && route.name !== "InvalidEmployee") {
		router.replace("/invalid-employee")
	}
})
</script>
