<template>
	<div class="animate-pulse bg-muted rounded-control" :style="{ width, height }" />
</template>

<script setup>
defineProps({ width: { type: String, default: "100%" }, height: { type: String, default: "1rem" } })
</script>
