<template>
	<BaseLayout :pageTitle="__('Leaves & Holidays')">
		<template #body>
			<!-- Managers only: export direct reports' approved leaves for a month (CSV) -->
			<div v-if="isReportingManager.data" class="px-4 pt-4">
				<Button variant="subtle" @click="showExport = true">
					<template #prefix>
						<FeatherIcon name="download" class="h-4 w-4" />
					</template>
					{{ __("Export team leaves") }}
				</Button>
			</div>

			<!-- Mobile Leaves (unchanged): hidden once the desktop dashboard takes over at lg -->
			<div class="flex flex-col items-center mt-7 mb-7 py-4 lg:hidden">
				<LeaveBalance />

				<div class="flex flex-col gap-7 mt-5 px-4 w-full">
					<router-link
						:to="{ name: 'LeaveApplicationFormView' }"
						v-slot="{ navigate }"
					>
						<Button
							@click="navigate"
							variant="solid"
							class="py-5 text-base w-full"
						>
							{{ __("Request a Leave") }}
						</Button>
					</router-link>
					<div>
						<div class="text-lg text-gray-800 font-bold">{{ __('Recent Leaves') }} </div>
						<RequestList
							:component="markRaw(LeaveRequestItem)"
							:items="myLeaves.data"
							:addListButton="true"
							listButtonRoute="LeaveApplicationListView"
						/>
					</div>
					<Holidays />
				</div>
			</div>

			<!-- Air desktop dashboard (lg+ only; mounted only on wide viewports) -->
			<DesktopLeaveDashboard v-if="isDesktop" />

			<!-- Export dialog -->
			<Dialog v-model="showExport">
				<template #body-title>
					<h2 class="text-lg font-bold text-gray-900">{{ __("Export Team Leaves") }}</h2>
				</template>
				<template #body-content>
					<p class="mb-3 text-sm text-gray-600">
						{{ __("Download your direct reports' approved leaves for a month as a CSV (Excel).") }}
					</p>
					<label class="text-xs font-medium text-gray-500">{{ __("Month") }}</label>
					<input
						type="month"
						v-model="exportMonth"
						class="mt-1 w-full rounded-lg border border-gray-300 p-2 text-sm focus:border-gray-500 focus:outline-none"
					/>
					<Button
						variant="solid"
						class="mt-4 w-full"
						:loading="teamLeaveExport.loading"
						@click="downloadCsv"
					>
						{{ __("Download CSV") }}
					</Button>
				</template>
			</Dialog>
		</template>
	</BaseLayout>
</template>

<script setup>
import { inject, markRaw, ref, onMounted, onBeforeUnmount } from "vue"
import { Button, Dialog, FeatherIcon, toast } from "frappe-ui"

import BaseLayout from "@/components/BaseLayout.vue"
import LeaveBalance from "@/components/LeaveBalance.vue"
import RequestList from "@/components/RequestList.vue"
import LeaveRequestItem from "@/components/LeaveRequestItem.vue"
import Holidays from "@/components/Holidays.vue"
import DesktopLeaveDashboard from "@/components/DesktopLeaveDashboard.vue"

import { myLeaves, isReportingManager, teamLeaveExport } from "@/data/leaves"

const __ = inject("$translate")

// Mirror Tailwind's `lg` breakpoint so the desktop dashboard is only mounted on wide viewports.
const desktopQuery = window.matchMedia("(min-width: 1024px)")
const isDesktop = ref(desktopQuery.matches)
const onQueryChange = (e) => (isDesktop.value = e.matches)
onMounted(() => desktopQuery.addEventListener("change", onQueryChange))
onBeforeUnmount(() => desktopQuery.removeEventListener("change", onQueryChange))

// --- Export team leaves (managers) ---
const showExport = ref(false)
const exportMonth = ref(new Date().toISOString().slice(0, 7)) // "YYYY-MM"

const csvCell = (v) => {
	const s = String(v ?? "")
	return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
}

async function downloadCsv() {
	try {
		await teamLeaveExport.fetch({ month: exportMonth.value })
	} catch (e) {
		toast({ title: __("Couldn't fetch leaves"), icon: "alert-circle", iconClasses: "text-red-500" })
		return
	}
	const rows = teamLeaveExport.data || []
	if (!rows.length) {
		toast({ title: __("No approved leaves for that month"), icon: "info" })
		return
	}
	const header = ["Employee", "Leave Type", "From", "To", "Days", "Reason"]
	const lines = [header.map(csvCell).join(",")]
	for (const r of rows) {
		lines.push(
			[r.employee_name, r.leave_type, r.from_date, r.to_date, r.total_leave_days, r.description]
				.map(csvCell)
				.join(",")
		)
	}
	const csv = "﻿" + lines.join("\r\n") // BOM so Excel reads UTF-8
	const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }))
	const a = document.createElement("a")
	a.href = url
	a.download = `approved-leaves-${exportMonth.value}.csv`
	document.body.appendChild(a)
	a.click()
	a.remove()
	setTimeout(() => URL.revokeObjectURL(url), 10000)
	showExport.value = false
}
</script>
