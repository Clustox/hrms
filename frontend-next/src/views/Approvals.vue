<template>
	<div class="p-7" data-testid="view-approvals">
		<h1 class="font-display text-4xl font-semibold tracking-tight">Approvals</h1>
		<p class="text-ink-soft mt-2">Inbox arrives in a later step.</p>
	</div>
</template>

<script setup>
import { onMounted } from "vue"
import { mountProbe } from "@/dev/mountProbe"
onMounted(() => mountProbe("approvals"))
</script>
