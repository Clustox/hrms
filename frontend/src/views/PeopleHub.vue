<template>
	<BaseLayout :pageTitle="__('People Hub')">
		<template #body>
			<div class="flex flex-col w-full p-4 gap-5 lg:max-w-3xl lg:mx-auto lg:py-7">
				<div v-if="peopleHub.loading" class="py-16 text-center text-gray-500">
					{{ __("Loading…") }}
				</div>
				<div v-else-if="peopleHub.error" class="py-16 text-center text-red-600">
					{{ __("Couldn't load the People Hub. Pull to refresh or try again.") }}
				</div>
				<template v-else>
					<!-- Banner + sections are added in Tasks 5-7. Shell placeholder: -->
					<h2 class="text-xl font-bold text-gray-900">{{ __("Clustox People Hub") }}</h2>
					<p class="text-gray-500 text-sm">
						{{ __("Policies, processes, people and culture — all in one place.") }}
					</p>
				</template>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { inject } from "vue"
import { onIonViewWillEnter } from "@ionic/vue"

import BaseLayout from "@/components/BaseLayout.vue"
import { peopleHub } from "@/data/people_hub"

const __ = inject("$translate")

// Refresh when the tab is (re)entered so HR's latest published content shows
// without a full reload (the resource is cached + auto:true otherwise).
onIonViewWillEnter(() => peopleHub.reload())
</script>
