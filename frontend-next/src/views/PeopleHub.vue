<template>
	<div class="p-7 max-w-[1280px] mx-auto flex flex-col gap-6" data-testid="people-hub">
		<!-- Cover: LinkedIn-style banner with the title overlaid over a scrim. Falls back to a flat band. -->
		<section
			class="relative h-48 sm:h-60 rounded-card overflow-hidden border border-line"
			:style="bannerImage ? '' : 'background: var(--accent-soft-bg)'"
		>
			<img v-if="bannerImage" :src="bannerImage" alt="" class="absolute inset-0 w-full h-full object-cover object-center" data-testid="cover-image" />
			<div v-if="bannerImage" class="absolute inset-0 bg-gradient-to-t from-black/75 via-black/25 to-transparent"></div>
			<div class="absolute inset-x-0 bottom-0 p-5 sm:p-6 flex items-end gap-4">
				<div class="w-16 h-16 sm:w-20 sm:h-20 rounded-full bg-surface border border-line flex items-center justify-center shrink-0 text-accent">
					<ClustoxLogo :height="26" />
				</div>
				<div class="min-w-0 pb-1">
					<h1 class="font-display text-2xl sm:text-3xl font-semibold tracking-tight" :class="bannerImage ? 'text-white drop-shadow' : ''">People Hub</h1>
					<p class="text-sm sm:text-[15px]" :class="bannerImage ? 'text-white/85' : 'text-ink-soft'">{{ tagline }}</p>
				</div>
			</div>
		</section>

		<!-- People & Culture team: org chart (head over execs). Hidden when empty. -->
		<section v-if="team.head || team.members.length" class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">People &amp; Culture team</h2>
			<Card class="p-6 flex flex-col items-center gap-0">
				<div v-if="team.head" class="w-full max-w-[240px] text-center border border-line rounded-card p-4 bg-surface flex flex-col items-center gap-1" data-testid="team-head">
					<Avatar :name="team.head.person_name" :src="team.head.photo" size="2xl" />
					<span class="text-sm font-semibold mt-1">{{ team.head.person_name }}</span>
					<span class="text-xs text-ink-soft">{{ team.head.role }}</span>
					<a v-if="team.head.email" :href="`mailto:${team.head.email}`" class="text-xs text-accent truncate max-w-full">{{ team.head.email }}</a>
				</div>
				<div v-if="team.head && team.members.length" class="w-px h-5 bg-line-control"></div>
				<div v-if="team.members.length" class="grid gap-3 w-full" style="grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr))">
					<div v-for="m in team.members" :key="m.name" class="text-center border border-line rounded-card p-4 bg-surface flex flex-col items-center gap-1" data-testid="team-member">
						<Avatar :name="m.person_name" :src="m.photo" size="xl" />
						<span class="text-sm font-semibold mt-1 truncate max-w-full">{{ m.person_name }}</span>
						<span class="text-xs text-ink-soft truncate max-w-full">{{ m.role }}</span>
						<a v-if="m.email" :href="`mailto:${m.email}`" class="text-xs text-accent truncate max-w-full">{{ m.email }}</a>
					</div>
				</div>
			</Card>
		</section>

		<!-- Upcoming Events + Holidays: two parallel columns, before Policies. -->
		<div class="grid gap-6" style="grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr))" data-testid="events-holidays">
			<section class="flex flex-col gap-3">
				<h2 class="text-base font-semibold">Upcoming events</h2>
				<Card class="p-2 flex flex-col">
					<div
						v-for="e in events"
						:key="e.name"
						class="flex items-start gap-3 p-3 rounded-card hover:bg-muted transition"
						data-testid="event"
					>
						<div class="flex flex-col items-center justify-center w-12 shrink-0 rounded-control bg-accent-soft-bg text-accent py-1.5">
							<span class="text-[11px] font-semibold uppercase leading-none">{{ monthOf(e.event_date) }}</span>
							<span class="text-lg font-bold leading-tight">{{ dayOf(e.event_date) }}</span>
						</div>
						<div class="flex flex-col min-w-0 flex-1">
							<span class="text-sm font-medium leading-tight">{{ e.title }}</span>
							<span class="text-xs text-ink-soft">{{ fmtDate(e.event_date) }}<template v-if="e.location"> · {{ e.location }}</template></span>
							<span v-if="e.description" class="text-xs text-ink-soft mt-0.5 line-clamp-2">{{ e.description }}</span>
						</div>
					</div>
					<div v-if="!events.length" class="px-4 py-6 text-center text-sm text-ink-soft">No upcoming events.</div>
				</Card>
			</section>

			<section class="flex flex-col gap-3">
				<h2 class="text-base font-semibold">Upcoming holidays</h2>
				<Card class="p-2 flex flex-col">
					<div
						v-for="h in holidays"
						:key="h.holiday_date + h.description"
						class="flex items-center gap-3 p-3 rounded-card hover:bg-muted transition"
						data-testid="holiday"
					>
						<Icon :path="ICON_CALENDAR" :size="18" class="text-accent shrink-0" />
						<div class="flex flex-col min-w-0 flex-1">
							<span class="text-sm font-medium leading-tight truncate">{{ h.description }}</span>
							<span class="text-xs text-ink-soft">{{ h.label }}</span>
						</div>
					</div>
					<div v-if="!holidays.length" class="px-4 py-6 text-center text-sm text-ink-soft">No upcoming holidays.</div>
				</Card>
			</section>
		</div>

		<!-- Policies + Processes: icon tiles. -->
		<div class="grid gap-6" style="grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr))">
			<section class="flex flex-col gap-3">
				<h2 class="text-base font-semibold">Policies</h2>
				<div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
					<component
						:is="p.document ? 'button' : 'div'"
						v-for="p in policies"
						:key="p.name"
						:type="p.document ? 'button' : undefined"
						@click="p.document ? (activePolicy = p) : null"
						class="rounded-card border border-line bg-surface p-3 flex flex-col items-center text-center gap-2"
						:class="p.document ? 'hover:border-line-control hover:shadow-sm transition cursor-pointer' : ''"
						data-testid="policy"
					>
						<Icon :path="iconPath(p.icon)" :size="22" class="text-accent" />
						<span class="text-xs font-medium leading-tight">{{ p.title }}</span>
					</component>
					<div v-if="!policies.length" class="col-span-full rounded-card border border-dashed border-line px-4 py-6 text-center text-sm text-ink-soft">No policies published yet. Contact HR.</div>
				</div>
			</section>

			<section class="flex flex-col gap-3">
				<h2 class="text-base font-semibold">Processes</h2>
				<div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
					<button
						v-for="pr in processes"
						:key="pr.name"
						type="button"
						@click="activeProcess = pr"
						class="rounded-card border border-line bg-surface p-3 flex flex-col items-center text-center gap-2 hover:border-line-control hover:shadow-sm transition cursor-pointer"
						data-testid="process"
					>
						<Icon :path="iconPath(pr.icon)" :size="22" class="text-accent" />
						<span class="text-xs font-medium leading-tight">{{ pr.title }}</span>
					</button>
					<div v-if="!processes.length" class="col-span-full rounded-card border border-dashed border-line px-4 py-6 text-center text-sm text-ink-soft">No processes yet.</div>
				</div>
			</section>
		</div>

		<!-- Culture: auto-advancing photo slider. Hidden when empty. -->
		<section v-if="photos.length" class="flex flex-col gap-3" data-testid="culture-slider">
			<h2 class="text-base font-semibold">Life at Clustox</h2>
			<PhotoSlider :photos="photos" />
		</section>

		<!-- Who to ask: non-HR contacts grouped by department. -->
		<section v-if="departments.length" class="flex flex-col gap-3">
			<h2 class="text-base font-semibold">Who to ask</h2>
			<div class="grid gap-3" style="grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr))">
				<Card v-for="d in departments" :key="d.department" class="p-4 flex flex-col gap-3" data-testid="department">
					<span class="text-sm font-semibold">{{ d.department }} Department</span>
					<div class="flex flex-col gap-2.5">
						<div v-for="c in d.contacts" :key="c.name" class="flex items-center gap-3" data-testid="contact">
							<Avatar :name="c.person_name" :src="c.photo" size="sm" />
							<div class="flex flex-col min-w-0 flex-1">
								<span class="text-sm font-medium truncate">{{ c.person_name }}</span>
								<span v-if="c.role" class="text-xs text-ink-soft truncate">{{ c.role }}</span>
								<a v-if="c.email" :href="`mailto:${c.email}`" class="text-xs text-accent truncate max-w-full" data-testid="contact-email">{{ c.email }}</a>
							</div>
							<a v-if="c.phone" :href="`tel:${c.phone}`" class="text-accent shrink-0" :title="c.phone" aria-label="Call">
								<Icon :path="ICON_PHONE" :size="15" />
							</a>
						</div>
					</div>
				</Card>
			</div>
		</section>

		<!-- Policy detail: view-only in-app PDF (no download / print). -->
		<PdfViewer v-if="activePolicy" :url="activePolicy.document" :title="activePolicy.title" @close="activePolicy = null" />

		<!-- Process detail: summary, steps, and deep links. -->
		<SideSheet :open="!!activeProcess" :title="activeProcess?.title || ''" @close="activeProcess = null">
			<div v-if="activeProcess" class="flex flex-col gap-4">
				<p v-if="activeProcess.summary" class="text-sm text-ink-soft">{{ activeProcess.summary }}</p>
				<div v-if="activeProcess.body" class="text-sm prose-hub" v-html="activeProcess.body"></div>
				<div v-if="(activeProcess.related_links || []).length" class="flex flex-wrap gap-2">
					<template v-for="(l, i) in activeProcess.related_links" :key="i">
						<RouterLink
							v-if="linkOf(l.url) && !linkOf(l.url).external"
							:to="linkOf(l.url).to"
							class="inline-flex items-center gap-1 text-xs font-medium text-accent bg-muted hover:bg-subtle rounded-full px-2.5 py-1 transition"
							@click="activeProcess = null"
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
			</div>
		</SideSheet>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useSessionStore } from "@/stores/session"
import { mountProbe } from "@/dev/mountProbe"
import { resolveHubLink, realContacts, peopleTeam, directoryDepartments, upcomingHolidays } from "@/utils/peopleHub"
import { iconPath } from "@/utils/peopleHubIcons"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Icon from "@/components/ui/Icon.vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import PdfViewer from "@/components/people/PdfViewer.vue"
import PhotoSlider from "@/components/people/PhotoSlider.vue"
import ClustoxLogo from "@/components/icons/ClustoxLogo.vue"

const res = useResource({ url: "hrms.people_hub.api.get_hub", auto: true })
const hub = computed(() => res.data.value || {})
const bannerImage = computed(() => hub.value.settings?.banner_image || "")
const tagline = computed(() => hub.value.settings?.tagline || "Policies, processes and who to ask")
const policies = computed(() => hub.value.policies || [])
const processes = computed(() => hub.value.processes || [])
const contacts = computed(() => realContacts(hub.value.contacts))
const team = computed(() => peopleTeam(contacts.value))
const departments = computed(() => directoryDepartments(contacts.value))
const photos = computed(() => hub.value.photos || [])
const events = computed(() => hub.value.events || [])

// Upcoming public holidays, moved here from the Home page. Reuses the same
// per-employee holiday feed; we show the next few on or after today.
const session = useSessionStore()
const todayISO = new Date().toLocaleDateString("en-CA")
const holidaysRes = useResource({ url: "hrms.api.get_holidays_for_employee" })
watch(
	() => session.employee,
	(emp) => {
		if (emp) holidaysRes.fetch({ employee: emp })
	},
	{ immediate: true }
)
const holidays = computed(() => upcomingHolidays(holidaysRes.data.value, todayISO, 5))

const fmtDate = (iso) =>
	iso ? new Date(iso).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) : ""
const monthOf = (iso) => (iso ? new Date(iso).toLocaleDateString("en-GB", { month: "short" }) : "")
const dayOf = (iso) => (iso ? new Date(iso).getDate() : "")

const activeProcess = ref(null)
const activePolicy = ref(null)
const linkOf = (url) => resolveHubLink(url)

const ICON_ARROW = "M5 12h14M13 6l6 6-6 6"
const ICON_EXT = "M14 4h6v6M20 4l-8 8M18 14v5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h5"
const ICON_PHONE = "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L20 13l-5-2"
const ICON_CALENDAR = "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4"

onMounted(() => mountProbe("people-hub"))
</script>
