<template>
	<div class="border border-line rounded-card bg-surface" :class="padded ? 'p-6' : ''">
		<slot />
	</div>
</template>

<script setup>
defineProps({ padded: { type: Boolean, default: false } })
</script>
