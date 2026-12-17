<template>
	<!-- Every routed view needs an ion-page root, or Ionic does not refresh it on navigation. -->
	<ion-page>
	<DesktopShell />

	<ion-header class="ion-no-border lg:hidden">
		<div class="w-full sm:w-96">
			<div class="flex flex-row bg-white shadow-sm py-4 px-3 items-center border-b">
				<Button variant="ghost" class="!px-1 mr-1 hover:bg-white" @click="goBack">
					<FeatherIcon name="chevron-left" class="h-5 w-5" />
				</Button>
				<h2 class="text-xl font-semibold text-gray-900">{{ __("Interview") }}</h2>
			</div>
		</div>
	</ion-header>

	<ion-content>
		<div
			class="flex flex-col items-center mb-7 p-4 h-full w-full sm:w-96 overflow-y-auto lg:w-full lg:pl-[250px] lg:pt-[68px] lg:pb-16 lg:bg-air-bg"
		>
			<div class="w-full lg:max-w-[920px] lg:px-6">
				<div class="hidden lg:flex lg:items-center lg:gap-3 lg:pt-[26px] lg:pb-1">
					<button
						class="flex h-9 w-9 items-center justify-center rounded-full border border-air-line bg-air-surface text-air-ink-2 hover:text-air-blue"
						:aria-label="__('Back')"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="h-5 w-5" />
					</button>
					<h1 class="font-display text-[28px] font-bold tracking-[-0.02em] text-air-ink">
						{{ __("Interview") }}
					</h1>
				</div>

				<div v-if="interview.loading && !doc" class="mt-6 flex items-center justify-center">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>
				<div
					v-else-if="interview.error && !doc"
					class="mt-5 rounded border border-red-200 bg-red-50 p-4 text-sm text-red-800"
				>
					{{ errorMessage(interview.error, __("This interview could not be opened.")) }}
				</div>

				<template v-if="doc">
					<!-- The interview -->
					<div class="mt-5 flex flex-col gap-5 rounded bg-white p-4 lg:rounded-air lg:border lg:border-air-line lg:p-6">
						<div class="flex items-start justify-between gap-3">
							<div class="flex flex-col gap-1">
								<div class="text-xl font-semibold text-gray-900">{{ doc.candidate }}</div>
								<div class="text-sm text-gray-500">{{ [doc.interview_type, doc.job].filter(Boolean).join(" · ") }}</div>
							</div>
							<Badge variant="outline" :theme="statusTheme[doc.status] || 'gray'" :label="__(doc.status)" size="md" />
						</div>

						<dl class="grid grid-cols-1 gap-x-6 gap-y-4 sm:grid-cols-2">
							<div v-for="item in details" :key="item.label" class="flex flex-col gap-0.5">
								<dt class="text-xs text-gray-500">{{ item.label }}</dt>
								<dd class="text-sm text-gray-900">{{ item.value }}</dd>
							</div>
						</dl>

						<div class="flex flex-wrap gap-2">
							<a v-if="doc.meeting_link" :href="doc.meeting_link" target="_blank" rel="noopener">
								<Button variant="solid"><template #prefix><FeatherIcon name="video" class="h-4 w-4" /></template>{{ __("Join the meeting") }}</Button>
							</a>
							<a v-if="doc.resume_url" :href="doc.resume_url" target="_blank" rel="noopener">
								<Button variant="outline"><template #prefix><FeatherIcon name="file-text" class="h-4 w-4" /></template>{{ __("View Resume") }}</Button>
							</a>
							<Button v-else variant="outline" :disabled="true">{{ __("No resume attached") }}</Button>
							<Button v-if="doc.can_request_reschedule" variant="outline" @click="showReschedule = true">
								<template #prefix><FeatherIcon name="clock" class="h-4 w-4" /></template>{{ __("Request another time") }}
							</Button>
						</div>
					</div>

					<!-- Feedback already given -->
					<div
						v-if="doc.my_feedback"
						class="mt-5 flex flex-col gap-3 rounded bg-white p-4 lg:rounded-air lg:border lg:border-air-line lg:p-6"
					>
						<div class="text-base font-semibold text-gray-900">{{ __("Your feedback") }}</div>
						<div class="flex items-center gap-2">
							<Badge variant="outline" :theme="resultTheme[doc.my_feedback] || 'gray'" :label="__(doc.my_feedback)" size="md" />
							<Rating :modelValue="Math.round((doc.my_rating || 0) * 5)" :readonly="true" />
						</div>
						<div v-if="doc.my_feedback_text" class="text-sm text-gray-800 whitespace-pre-line">{{ doc.my_feedback_text }}</div>
					</div>

					<!-- Feedback form -->
					<form
						v-else-if="doc.can_give_feedback"
						class="mt-5 flex flex-col gap-4 rounded bg-white p-4 lg:rounded-air lg:border lg:border-air-line lg:p-6"
						@submit.prevent="send"
					>
						<div class="text-base font-semibold text-gray-900">{{ __("Give feedback") }}</div>
						<div v-for="skill in doc.skills" :key="skill" class="flex items-center justify-between gap-3">
							<div class="text-sm text-gray-800">{{ skill }}</div>
							<Rating v-model="ratings[skill]" />
						</div>
						<FormControl type="textarea" :label="__('Comments')" v-model="form.feedback" />
						<FormControl
							type="select"
							:label="__('Recommendation')"
							:options="resultOptions"
							v-model="form.result"
							:required="true"
						/>
						<Button variant="solid" type="submit" :loading="submitFeedback.loading">{{ __("Submit feedback") }}</Button>
					</form>
					<div
						v-else-if="doc.status === 'Pending' || doc.status === 'Under Review'"
						class="mt-5 rounded bg-white p-4 text-sm text-gray-600 lg:rounded-air lg:border lg:border-air-line lg:p-6"
					>
						{{ __("You can give feedback on the day of the interview.") }}
					</div>
				</template>
			</div>
		</div>
	</ion-content>

	<Dialog v-model="showReschedule">
		<template #body-title>
			<h2 class="text-xl font-bold text-gray-900">{{ __("Request another time") }}</h2>
		</template>
		<template #body-content>
			<div class="flex flex-col gap-3">
				<FormControl type="textarea" :label="__('Why can you not make it?')" v-model="reschedule.reason" :required="true" />
				<FormControl type="text" :label="__('Preferred time (optional)')" v-model="reschedule.preferred" />
			</div>
		</template>
		<template #actions>
			<Button variant="solid" class="w-full py-5" :loading="sendReschedule.loading" @click="askReschedule">{{ __("Send request") }}</Button>
		</template>
	</Dialog>

	<Dialog v-model="showError">
		<template #body-title>
			<h2 class="text-xl font-bold text-gray-900">{{ __("Couldn't complete") }}</h2>
		</template>
		<template #body-content>
			<p class="whitespace-pre-line text-[15px] leading-6 text-gray-700">{{ errorText }}</p>
		</template>
		<template #actions>
			<Button variant="solid" class="w-full py-5" @click="showError = false">{{ __("OK") }}</Button>
		</template>
	</Dialog>
	</ion-page>
</template>

<script setup>
import { computed, inject, reactive, ref } from "vue"
import { useRouter } from "vue-router"
import { IonPage, IonHeader, IonContent, onIonViewWillEnter } from "@ionic/vue"
import { Badge, Button, Dialog, FeatherIcon, FormControl, LoadingIndicator, Rating, createResource, toast } from "frappe-ui"

import DesktopShell from "@/components/DesktopShell.vue"

const props = defineProps({ id: { type: String, required: true } })

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const statusTheme = { Pending: "orange", "Under Review": "blue", Cleared: "green", Rejected: "red", Cancelled: "gray" }
const resultOptions = [
	{ label: "", value: "" },
	{ label: __("Recommend"), value: "Recommend" },
	{ label: __("Not Recommend"), value: "Not Recommend" },
	{ label: __("Reject"), value: "Reject" },
]
const resultTheme = { Recommend: "green", "Not Recommend": "orange", Reject: "red" }

const interview = createResource({
	url: "hrms.ats.interviewer_portal.get_my_interview",
	makeParams: () => ({ name: props.id }),
	auto: true,
})
const doc = computed(() => interview.data)
onIonViewWillEnter(() => interview.reload())

const details = computed(() => {
	const d = doc.value
	if (!d) return []
	return [
		{ label: __("Date"), value: dayjs(d.scheduled_on).format("dddd, D MMM YYYY") },
		{ label: __("Time"), value: `${d.from_time} - ${d.to_time}` },
		{ label: __("Format"), value: d.interview_mode === "Onsite" ? __("Onsite") : __("Online") },
		{ label: __("Location"), value: d.location },
		{ label: __("Applying for"), value: d.designation || d.job },
		{ label: __("Current role"), value: [d.candidate_title, d.candidate_employer].filter(Boolean).join(" at ") },
	].filter((item) => item.value)
})

const ratings = reactive({})
const form = reactive({ feedback: "", result: "" })

const showError = ref(false)
const errorText = ref("")
function errorMessage(error, fallback) {
	let msgs = error?.messages
	if (typeof msgs === "string") msgs = [msgs]
	const strip = (m) => String(m).replace(/<[^>]*>/g, "").trim()
	if (Array.isArray(msgs) && msgs.length) {
		const clean = msgs.map(strip).filter(Boolean)
		if (clean.length) return [...new Set(clean)].join("\n")
	}
	return strip(error?.message || error || "") || fallback
}
function fail(error, fallback) {
	errorText.value = errorMessage(error, fallback)
	showError.value = true
}
const done = (text) =>
	toast({ title: __("Success"), text, icon: "check-circle", position: "bottom-center", iconClasses: "text-green-500" })

const submitFeedback = createResource({
	url: "hrms.ats.interviewer_portal.submit_feedback",
	onSuccess() {
		done(__("Your feedback was submitted."))
		interview.reload()
	},
	onError: (error) => fail(error, __("Could not submit the feedback")),
})

function send() {
	if (submitFeedback.loading) return
	const missing = (doc.value.skills || []).filter((skill) => !ratings[skill])
	if (missing.length) return fail(null, __("Rate every skill: {0}", [missing.join(", ")]))
	if (!form.result) return fail(null, __("Choose a recommendation."))
	submitFeedback.submit({
		interview: props.id,
		result: form.result,
		feedback: form.feedback,
		ratings: (doc.value.skills || []).map((skill) => ({ skill, rating: ratings[skill] })),
	})
}

const showReschedule = ref(false)
const reschedule = reactive({ reason: "", preferred: "" })
const sendReschedule = createResource({
	url: "hrms.ats.interviewer_portal.request_another_time",
	onSuccess() {
		showReschedule.value = false
		reschedule.reason = ""
		reschedule.preferred = ""
		done(__("Your request was sent to the recruiter."))
	},
	onError: (error) => fail(error, __("Could not send the request")),
})
function askReschedule() {
	if (!reschedule.reason.trim()) return fail(null, __("Please give a reason for the reschedule request."))
	sendReschedule.submit({ interview: props.id, reason: reschedule.reason, preferred_time: reschedule.preferred })
}

function goBack() {
	router.back()
}
</script>
