<template>
	<AppShell />
</template>

<script setup>
import { onMounted } from "vue"
import AppShell from "@/components/shell/AppShell.vue"
import { useSessionStore } from "@/stores/session"

const session = useSessionStore()
onMounted(() => {
	if (!session.booted) session.boot()
})
</script>
