<template>
	<div class="p-7" data-testid="view-home">
		<h1 class="font-display text-4xl font-semibold tracking-tight">Home</h1>
		<p class="text-ink-soft mt-2">Dashboard arrives in the next step.</p>
	</div>
</template>

<script setup>
import { onMounted } from "vue"
import { mountProbe } from "@/dev/mountProbe"
onMounted(() => mountProbe("home"))
</script>
