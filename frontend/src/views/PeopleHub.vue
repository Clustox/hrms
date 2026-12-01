<template>
	<BaseLayout :pageTitle="__('People Hub')">
		<template #body>
			<div class="flex flex-col w-full p-4 gap-6 lg:max-w-3xl lg:mx-auto lg:py-7">
				<div v-if="peopleHub.loading" class="py-16 text-center text-gray-500">
					{{ __("Loading…") }}
				</div>
				<div v-else-if="peopleHub.error" class="py-16 text-center text-red-600">
					{{ __("Couldn't load the People Hub. Pull to refresh or try again.") }}
				</div>
				<template v-else>
					<!-- Banner -->
					<section class="relative overflow-hidden rounded-2xl bg-gray-900 text-white">
						<img
							v-if="settings.banner_image"
							:src="settings.banner_image"
							alt=""
							class="absolute inset-0 h-full w-full object-cover opacity-60"
						/>
						<div class="relative flex min-h-[132px] flex-col justify-end gap-1 p-6">
							<h1 class="text-2xl font-bold leading-tight">
								{{ settings.tagline || __("Clustox People Hub") }}
							</h1>
							<p v-if="settings.subtitle" class="text-sm text-gray-200">
								{{ settings.subtitle }}
							</p>
						</div>
					</section>

					<!-- Search (policies + processes) -->
					<div class="relative">
						<FeatherIcon
							name="search"
							class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400"
						/>
						<input
							v-model="query"
							type="search"
							:placeholder="__('Search policies and processes…')"
							class="w-full rounded-lg border border-gray-200 bg-white py-2.5 pl-9 pr-3 text-sm focus:border-gray-400 focus:outline-none"
						/>
					</div>

					<!-- Policies -->
					<section v-show="!query || filteredPolicies.length">
						<h2 class="mb-3 text-lg font-semibold text-gray-900">{{ __("Policies") }}</h2>
						<div v-if="filteredPolicies.length" class="flex flex-col gap-2">
							<div
								v-for="p in filteredPolicies"
								:key="p.name"
								class="rounded-xl border border-gray-200 bg-white p-4"
							>
								<div class="flex flex-wrap items-center gap-2">
									<span class="break-words font-medium text-gray-900">{{ p.title }}</span>
									<span
										v-if="p.category"
										class="rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-600"
									>
										{{ p.category }}
									</span>
								</div>
								<p v-if="p.summary" class="mt-1 break-words text-sm text-gray-500">
									{{ p.summary }}
								</p>
								<p v-if="p.effective_date" class="mt-1 text-xs text-gray-400">
									{{ __("Effective") }} {{ p.effective_date }}
								</p>
								<div v-if="p.document" class="mt-3 flex gap-2">
									<Button variant="subtle" :loading="busy === p.document" @click="viewFile(p.document)">
										{{ __("View") }}
									</Button>
									<Button variant="ghost" @click="downloadFile(p.document, p.title)">
										{{ __("Download") }}
									</Button>
								</div>
							</div>
						</div>
						<p v-else class="text-sm text-gray-400">{{ __("No policies yet.") }}</p>
					</section>
				</template>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { computed, inject, ref } from "vue"
import { onIonViewWillEnter } from "@ionic/vue"
import { Button, FeatherIcon, toast } from "frappe-ui"

import BaseLayout from "@/components/BaseLayout.vue"
import { peopleHub } from "@/data/people_hub"

const __ = inject("$translate")

onIonViewWillEnter(() => peopleHub.reload())

const settings = computed(() => peopleHub.data?.settings || {})
const policies = computed(() => peopleHub.data?.policies || [])

// --- Search (policies now; processes wired in Task 6) ---
const query = ref("")
const matches = (haystacks) => {
	const q = query.value.trim().toLowerCase()
	if (!q) return true
	return haystacks.some((h) => (h || "").toLowerCase().includes(q))
}
const filteredPolicies = computed(() =>
	policies.value.filter((p) => matches([p.title, p.category, p.summary]))
)

// --- Private file view / download (credentialed fetch -> blob) ---
// A bare <a href="/private/files/..."> can 403 or open outside the installed
// PWA, so fetch with the session cookie and hand the browser a blob URL.
const busy = ref("")
async function fetchBlobUrl(url) {
	const res = await fetch(url, { credentials: "include" })
	if (!res.ok) throw new Error(`${res.status}`)
	return URL.createObjectURL(await res.blob())
}
async function viewFile(url) {
	busy.value = url
	try {
		const objectUrl = await fetchBlobUrl(url)
		window.open(objectUrl, "_blank")
		setTimeout(() => URL.revokeObjectURL(objectUrl), 60000)
	} catch (e) {
		toast({ title: __("Couldn't open the document"), icon: "alert-circle", iconClasses: "text-red-500" })
	} finally {
		busy.value = ""
	}
}
async function downloadFile(url, title) {
	try {
		const objectUrl = await fetchBlobUrl(url)
		const a = document.createElement("a")
		a.href = objectUrl
		a.download = (title ? title.replace(/[^\w.-]+/g, "_") : url.split("/").pop()) + ".pdf"
		document.body.appendChild(a)
		a.click()
		a.remove()
		setTimeout(() => URL.revokeObjectURL(objectUrl), 60000)
	} catch (e) {
		toast({ title: __("Couldn't download the document"), icon: "alert-circle", iconClasses: "text-red-500" })
	}
}
</script>
