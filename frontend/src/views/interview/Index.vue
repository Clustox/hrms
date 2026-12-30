<template>
	<!-- Every routed view needs an ion-page root, or Ionic does not refresh it on navigation. -->
	<ion-page>
	<DesktopShell />

	<ion-header class="ion-no-border lg:hidden">
		<div class="w-full sm:w-96">
			<div class="flex flex-row bg-white shadow-sm py-4 px-3 items-center border-b">
				<Button variant="ghost" class="!px-1 mr-1 hover:bg-white" @click="router.back()">
					<FeatherIcon name="chevron-left" class="h-5 w-5" />
				</Button>
				<h2 class="text-xl font-semibold text-gray-900">{{ __("Interviews") }}</h2>
			</div>
		</div>
	</ion-header>

	<ion-content>
		<div
			class="flex flex-col items-center mb-7 p-4 h-full w-full sm:w-96 overflow-y-auto lg:w-full lg:pl-[250px] lg:pt-[68px] lg:pb-16 lg:bg-air-bg"
		>
			<div class="w-full lg:max-w-[920px] lg:px-6">
				<div class="hidden lg:block lg:pt-[26px] lg:pb-1">
					<h1 class="font-display text-[28px] font-bold tracking-[-0.02em] text-air-ink">
						{{ __("Interviews") }}
					</h1>
				</div>

				<TabButtons class="mt-5" :buttons="TABS" v-model="activeTab" />

				<div
					v-if="rows.length"
					class="mt-5 flex flex-col rounded bg-white lg:rounded-air lg:border lg:border-air-line lg:shadow-air lg:overflow-hidden"
				>
					<router-link
						v-for="row in rows"
						:key="row.name"
						:to="{ name: 'InterviewDetailView', params: { id: row.name } }"
						class="flex cursor-pointer flex-col gap-1.5 border-b p-3.5 transition-colors last:border-b-0 hover:bg-gray-50"
					>
						<div class="flex items-start justify-between gap-3">
							<div class="flex flex-col gap-1">
								<div class="text-base font-medium text-gray-800">{{ row.candidate }}</div>
								<div class="text-xs text-gray-500">
									{{ [row.interview_type, row.job].filter(Boolean).join(" · ") }}
								</div>
								<div class="text-xs text-gray-500">
									{{ whenText(row) }} · {{ row.interview_mode === "Onsite" ? __("Onsite") : __("Online") }}
								</div>
							</div>
							<div class="flex items-center gap-2">
								<Badge
									v-if="row.my_feedback"
									variant="outline"
									:theme="{ Recommend: 'green', 'Not Recommend': 'orange', Reject: 'red' }[row.my_feedback] || 'gray'"
									:label="__('Feedback given')"
									size="md"
								/>
								<Badge
									v-else-if="activeTab === 'Upcoming'"
									variant="outline"
									theme="orange"
									:label="__(row.status)"
									size="md"
								/>
								<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-500" />
							</div>
						</div>
					</router-link>
				</div>
				<EmptyState
					v-else-if="!interviews.loading"
					class="mt-5"
					:message="activeTab === 'Upcoming' ? __('No upcoming interviews') : __('No past interviews')"
				/>
				<div v-if="interviews.loading && !interviews.data" class="mt-4 flex items-center justify-center">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>
			</div>
		</div>
	</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, ref } from "vue"
import { useRouter } from "vue-router"
import { IonPage, IonHeader, IonContent, onIonViewWillEnter } from "@ionic/vue"
import { Badge, Button, FeatherIcon, LoadingIndicator, createResource } from "frappe-ui"

import DesktopShell from "@/components/DesktopShell.vue"
import EmptyState from "@/components/EmptyState.vue"
import TabButtons from "@/components/TabButtons.vue"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const TABS = ["Upcoming", "Past"] // __("Upcoming"), __("Past")
const activeTab = ref("Upcoming")

const interviews = createResource({
	url: "hrms.ats.interviewer_portal.get_my_interviews",
	auto: true,
})
onIonViewWillEnter(() => interviews.reload())

const rows = computed(() => {
	const data = interviews.data || {}
	return (activeTab.value === "Upcoming" ? data.upcoming : data.past) || []
})

const whenText = (row) =>
	`${dayjs(row.scheduled_on).format("ddd, D MMM YYYY")}, ${row.from_time} - ${row.to_time}`
</script>
