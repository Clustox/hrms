<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-6" data-testid="people-hub">
		<section class="flex flex-col gap-1.5">
			<h1 class="font-display text-4xl font-semibold tracking-tight">People Hub</h1>
			<p class="text-[15px] text-ink-soft">{{ hub.settings?.tagline || "Policies, processes and who to ask" }}</p>
		</section>

		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Policies</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr))">
				<Card v-for="p in hub.policies || []" :key="p.name" class="p-4 flex flex-col gap-2" data-testid="policy">
					<span class="text-sm font-semibold">{{ p.title }}</span>
					<span class="text-xs text-ink-soft line-clamp-2">{{ p.summary }}</span>
				</Card>
				<Card v-if="!(hub.policies || []).length" class="p-4"><EmptyState>No policies published yet. Contact HR.</EmptyState></Card>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Processes</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr))">
				<Card v-for="pr in hub.processes || []" :key="pr.name" class="p-4 flex flex-col gap-2" data-testid="process">
					<span class="text-sm font-semibold">{{ pr.title }}</span>
					<span class="text-xs text-ink-soft line-clamp-2">{{ pr.summary }}</span>
				</Card>
				<Card v-if="!(hub.processes || []).length" class="p-4"><EmptyState>No processes yet.</EmptyState></Card>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Who to ask</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr))">
				<Card v-for="c in hub.contacts || []" :key="c.name" class="p-4 flex items-center gap-3" data-testid="contact">
					<Avatar :name="c.contact_name || c.title" size="md" />
					<div class="flex flex-col min-w-0">
						<span class="text-sm font-semibold truncate">{{ c.contact_name || c.title }}</span>
						<span class="text-xs text-ink-soft truncate">{{ c.role }}<span v-if="c.department"> · {{ c.department }}</span></span>
					</div>
				</Card>
				<Card v-if="!(hub.contacts || []).length" class="p-4"><EmptyState>No contacts yet.</EmptyState></Card>
			</div>
		</section>
	</div>
</template>

<script setup>
import { computed, onMounted } from "vue"
import { useResource } from "@/data/useResource"
import { mountProbe } from "@/dev/mountProbe"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"

const res = useResource({ url: "hrms.people_hub.api.get_hub", auto: true })
const hub = computed(() => res.data.value || {})
onMounted(() => mountProbe("people-hub"))
</script>
