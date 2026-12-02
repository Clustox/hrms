<template>
	<div class="flex flex-col gap-5" data-testid="profile-sections">
		<!-- Field sections -->
		<Card v-for="sec in fieldSections" :key="sec.title" class="p-5 flex flex-col gap-3">
			<span class="font-semibold">{{ sec.title }}</span>
			<div v-if="hasAny(sec.fields)" class="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3">
				<div v-for="f in presentFields(sec.fields)" :key="f.key" class="flex flex-col">
					<span class="text-xs text-ink-soft">{{ f.label }}</span>
					<span class="text-sm">{{ employee[f.key] }}</span>
				</div>
			</div>
			<span v-else class="text-sm text-ink-soft">Not provided</span>
		</Card>

		<!-- Education -->
		<Card class="p-5 flex flex-col gap-3">
			<span class="font-semibold">Education</span>
			<div v-if="education.length" class="flex flex-col divide-y divide-line-divider">
				<div v-for="(row, i) in education" :key="i" class="py-2.5 flex flex-col">
					<span class="text-sm font-medium">{{ row.qualification || row.level || "—" }}</span>
					<span class="text-xs text-ink-soft">
						{{ [row.school_univ, row.year_of_passing].filter(Boolean).join(" · ") }}
					</span>
				</div>
			</div>
			<span v-else class="text-sm text-ink-soft">Not provided</span>
		</Card>

		<!-- Work experience -->
		<Card class="p-5 flex flex-col gap-3">
			<span class="font-semibold">Work Experience</span>
			<div v-if="workHistory.length" class="flex flex-col divide-y divide-line-divider">
				<div v-for="(row, i) in workHistory" :key="i" class="py-2.5 flex flex-col">
					<span class="text-sm font-medium">{{ row.designation || "—" }}</span>
					<span class="text-xs text-ink-soft">
						{{ [row.company_name, row.total_experience].filter(Boolean).join(" · ") }}
					</span>
				</div>
			</div>
			<span v-else class="text-sm text-ink-soft">Not provided</span>
		</Card>
	</div>
</template>

<script setup>
import { computed } from "vue"
import Card from "@/components/ui/Card.vue"

const props = defineProps({ employee: { type: Object, default: () => ({}) } })

const fieldSections = [
	{
		title: "Personal",
		fields: [
			{ key: "date_of_birth", label: "Date of birth" },
			{ key: "gender", label: "Gender" },
			{ key: "blood_group", label: "Blood group" },
			{ key: "marital_status", label: "Marital status" },
			{ key: "personal_email", label: "Personal email" },
			{ key: "cell_number", label: "Mobile" },
			{ key: "passport_number", label: "Passport" },
		],
	},
	{
		title: "Bank",
		fields: [
			{ key: "bank_name", label: "Bank name" },
			{ key: "bank_ac_no", label: "Account no." },
			{ key: "iban", label: "IBAN" },
		],
	},
	{
		title: "Emergency Contact",
		fields: [
			{ key: "person_to_be_contacted", label: "Contact name" },
			{ key: "emergency_phone_number", label: "Phone" },
			{ key: "relation", label: "Relation" },
		],
	},
]

const present = (key) => {
	const v = props.employee?.[key]
	return v !== null && v !== undefined && v !== ""
}
const presentFields = (fields) => fields.filter((f) => present(f.key))
const hasAny = (fields) => fields.some((f) => present(f.key))

const education = computed(() => (Array.isArray(props.employee?.education) ? props.employee.education : []))
const workHistory = computed(() =>
	Array.isArray(props.employee?.external_work_history) ? props.employee.external_work_history : []
)
</script>
