<template>
	<div class="p-7 max-w-[720px] mx-auto flex flex-col gap-5" data-testid="profile">
		<h1 class="font-display text-4xl font-semibold tracking-tight">Profile</h1>

		<Card class="p-6 flex items-center gap-4">
			<Avatar :name="session.employeeName || 'You'" size="lg" />
			<div class="flex flex-col">
				<span class="font-semibold text-lg">{{ session.employeeName || "—" }}</span>
				<span class="text-ink-soft">{{ session.designation || "" }}</span>
			</div>
		</Card>

		<Card class="p-6 flex flex-col divide-y divide-line-divider">
			<div v-for="r in rows" :key="r.label" class="flex justify-between py-2.5 text-sm first:pt-0 last:pb-0">
				<span class="text-ink-soft">{{ r.label }}</span>
				<span class="font-medium">{{ r.value || "—" }}</span>
			</div>
		</Card>

		<div class="flex items-center justify-between">
			<button class="text-sm text-ink-soft" @click="theme.toggle()">Toggle {{ theme.theme === "dark" ? "light" : "dark" }} mode</button>
			<Button variant="outline" data-testid="signout" @click="signOut">Sign out</Button>
		</div>
	</div>
</template>

<script setup>
import { computed } from "vue"
import { useSessionStore } from "@/stores/session"
import { useThemeStore } from "@/stores/theme"
import { call } from "@/data/call"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Button from "@/components/ui/Button.vue"

const session = useSessionStore()
const theme = useThemeStore()
const rows = computed(() => [
	{ label: "Employee ID", value: session.employee },
	{ label: "Email", value: session.user },
	{ label: "Department", value: session.department },
	{ label: "Company", value: session.company },
])

async function signOut() {
	try {
		await call("logout")
	} catch (e) {}
	window.location.href = "/login"
}
</script>
