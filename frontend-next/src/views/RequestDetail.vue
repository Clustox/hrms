<template>
	<div class="p-7 max-w-[900px] mx-auto flex flex-col gap-5" data-testid="request-detail">
		<RouterLink :to="{ name: 'Home' }" class="text-sm text-ink-soft hover:text-ink w-fit">← Back</RouterLink>
		<DocDetail v-if="supported" :doctype="doctype" :name="name" @changed="onChanged" />
		<EmptyState v-else>This request type isn't available here.</EmptyState>
	</div>
</template>

<script setup>
import { computed } from "vue"
import { useRoute } from "vue-router"
import DocDetail from "@/components/doc/DocDetail.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

const SUPPORTED = ["Leave Application", "Attendance Request", "Expense Claim"]

const route = useRoute()
const doctype = computed(() => route.params.doctype)
const name = computed(() => route.params.name)
const supported = computed(() => SUPPORTED.includes(doctype.value))

function onChanged() {
	// DocDetail reloads itself after an action; nothing extra needed here.
}
</script>
