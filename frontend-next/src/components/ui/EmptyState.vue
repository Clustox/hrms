<template>
	<div class="py-7 text-center text-ink-soft text-sm">
		<slot>{{ text }}</slot>
	</div>
</template>

<script setup>
defineProps({ text: { type: String, default: "" } })
</script>
