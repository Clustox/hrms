<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-6" data-testid="people-hub">
		<section class="flex flex-col gap-1.5">
			<h1 class="font-display text-4xl font-semibold tracking-tight">People Hub</h1>
			<p class="text-[15px] text-ink-soft">{{ hub.settings?.tagline || "Policies, processes and who to ask" }}</p>
		</section>

		<!-- Policies: a card opens its PDF when one is attached. -->
		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Policies</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr))">
				<component
					:is="p.document ? 'a' : 'div'"
					v-for="p in hub.policies || []"
					:key="p.name"
					:href="p.document || undefined"
					:target="p.document ? '_blank' : undefined"
					:rel="p.document ? 'noopener' : undefined"
					class="group block rounded-card border border-line bg-surface p-4 flex flex-col gap-2"
					:class="p.document ? 'hover:border-line-control hover:shadow-sm transition cursor-pointer' : ''"
					data-testid="policy"
				>
					<div class="flex items-center justify-between gap-2">
						<span class="text-sm font-semibold">{{ p.title }}</span>
						<Pill v-if="p.category" tone="neutral" :label="p.category" />
					</div>
					<span class="text-xs text-ink-soft line-clamp-2">{{ p.summary }}</span>
					<span v-if="p.document" class="text-xs font-medium text-accent inline-flex items-center gap-1 mt-0.5">
						<Icon :path="ICON_DOC" :size="13" /> View PDF
					</span>
				</component>
				<Card v-if="!(hub.policies || []).length" class="p-4"><EmptyState>No policies published yet. Contact HR.</EmptyState></Card>
			</div>
		</section>

		<!-- Processes: each related link deep-links into the relevant flow. -->
		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Processes</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr))">
				<Card v-for="pr in hub.processes || []" :key="pr.name" class="p-4 flex flex-col gap-2.5" data-testid="process">
					<span class="text-sm font-semibold">{{ pr.title }}</span>
					<span class="text-xs text-ink-soft line-clamp-2">{{ pr.summary }}</span>
					<div v-if="(pr.related_links || []).length" class="flex flex-wrap gap-2 mt-0.5">
						<template v-for="(l, i) in pr.related_links" :key="i">
							<RouterLink
								v-if="linkOf(l.url) && !linkOf(l.url).external"
								:to="linkOf(l.url).to"
								class="inline-flex items-center gap-1 text-xs font-medium text-accent bg-muted hover:bg-subtle rounded-full px-2.5 py-1 transition"
							>
								{{ l.label }} <Icon :path="ICON_ARROW" :size="12" />
							</RouterLink>
							<a
								v-else-if="linkOf(l.url)"
								:href="linkOf(l.url).href"
								target="_blank"
								rel="noopener"
								class="inline-flex items-center gap-1 text-xs font-medium text-accent bg-muted hover:bg-subtle rounded-full px-2.5 py-1 transition"
							>
								{{ l.label }} <Icon :path="ICON_EXT" :size="12" />
							</a>
							<span v-else class="text-xs text-ink-soft">{{ l.label }}</span>
						</template>
					</div>
				</Card>
				<Card v-if="!(hub.processes || []).length" class="p-4"><EmptyState>No processes yet.</EmptyState></Card>
			</div>
		</section>

		<!-- Who to ask: real HR contacts, each reachable by email / phone. -->
		<section class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Who to ask</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr))">
				<Card v-for="c in contacts" :key="c.name" class="p-4 flex items-center gap-3" data-testid="contact">
					<Avatar :name="c.person_name" size="md" />
					<div class="flex flex-col min-w-0 flex-1">
						<span class="text-sm font-semibold truncate">{{ c.person_name }}</span>
						<span class="text-xs text-ink-soft truncate">{{ c.role }}<span v-if="c.department"> · {{ c.department }}</span></span>
						<div class="flex items-center gap-2.5 mt-1.5">
							<a v-if="c.email" :href="`mailto:${c.email}`" class="text-accent" :title="c.email" aria-label="Email" data-testid="contact-email">
								<Icon :path="ICON_MAIL" :size="15" />
							</a>
							<a v-if="c.phone" :href="`tel:${c.phone}`" class="text-accent" :title="c.phone" aria-label="Call">
								<Icon :path="ICON_PHONE" :size="15" />
							</a>
						</div>
					</div>
				</Card>
				<Card v-if="!contacts.length" class="p-4"><EmptyState>No contacts yet.</EmptyState></Card>
			</div>
		</section>
	</div>
</template>

<script setup>
import { computed, onMounted } from "vue"
import { useResource } from "@/data/useResource"
import { mountProbe } from "@/dev/mountProbe"
import { resolveHubLink, realContacts } from "@/utils/peopleHub"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import EmptyState from "@/components/ui/EmptyState.vue"
import Pill from "@/components/ui/Pill.vue"
import Icon from "@/components/ui/Icon.vue"

const res = useResource({ url: "hrms.people_hub.api.get_hub", auto: true })
const hub = computed(() => res.data.value || {})
const contacts = computed(() => realContacts(hub.value.contacts))
const linkOf = (url) => resolveHubLink(url)

const ICON_DOC = "M7 3h7l4 4v14H7zM14 3v4h4M9 13h6M9 16h6"
const ICON_ARROW = "M5 12h14M13 6l6 6-6 6"
const ICON_EXT = "M14 4h6v6M20 4l-8 8M18 14v5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h5"
const ICON_MAIL = "M3 6h18v12H3zM3 7l9 6 9-6"
const ICON_PHONE = "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L20 13l-5-2"

onMounted(() => mountProbe("people-hub"))
</script>
