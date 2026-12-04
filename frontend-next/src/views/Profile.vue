<template>
	<div class="p-7 max-w-[900px] mx-auto flex flex-col gap-5" data-testid="profile">
		<h1 class="font-display text-4xl font-semibold tracking-tight">Profile</h1>

		<!-- Identity header: avatar, name/title, at-a-glance chips, completeness, Edit -->
		<Card class="p-6 relative">
			<div class="flex items-start gap-5">
				<Avatar :name="session.employeeName || 'You'" size="lg" />
				<div class="min-w-0 flex-1">
					<div class="font-display text-2xl font-semibold tracking-tight truncate">{{ session.employeeName || "—" }}</div>
					<div class="text-ink-soft mt-0.5">{{ employee.designation || session.designation || "" }}</div>

					<div class="flex flex-wrap gap-2 mt-4">
						<span v-for="chip in chips" :key="chip.label" class="inline-flex items-center gap-1.5 bg-muted border border-line rounded-full px-3 py-1 text-[12.5px] text-ink">
							<Icon :path="chip.icon" :size="13" class="text-ink-label" />
							<span>{{ chip.label }}<b v-if="chip.strong" class="font-semibold"> · {{ chip.strong }}</b></span>
						</span>
					</div>

					<div class="mt-4 max-w-sm">
						<div class="h-[7px] rounded-full bg-muted overflow-hidden">
							<div class="h-full bg-accent rounded-full transition-all" :style="{ width: completeness + '%' }" />
						</div>
						<div class="flex justify-between text-xs mt-1.5">
							<span class="text-ink-soft">Profile {{ completeness }}% complete</span>
							<button v-if="completeness < 100" class="text-accent font-medium" data-testid="profile-complete-cta" @click="openEdit">Add missing details →</button>
						</div>
					</div>
				</div>
			</div>
			<Button variant="outline" size="sm" class="!absolute top-5 right-5" data-testid="profile-edit-btn" @click="openEdit">
				<template #prefix><Icon path="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" :size="15" /></template>
				Edit
			</Button>
		</Card>

		<div v-if="loading" class="text-sm text-ink-soft">Loading your details…</div>

		<template v-else>
			<!-- Section grid -->
			<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
				<Card v-for="sec in sections" :key="sec.title" class="p-5 flex flex-col gap-3">
					<div class="flex items-center gap-2.5">
						<span class="w-7 h-7 rounded-lg bg-accent-soft text-accent-soft-ink flex items-center justify-center">
							<Icon :path="sec.icon" :size="15" />
						</span>
						<span class="font-semibold text-sm">{{ sec.title }}</span>
					</div>
					<div v-if="sec.rows.some((r) => r.value)" class="flex flex-col">
						<div v-for="r in sec.rows" :key="r.label" class="flex justify-between items-center gap-3 py-2 border-t border-line-divider first:border-t-0 text-sm">
							<span class="text-ink-soft">{{ r.label }}</span>
							<span class="font-medium text-right flex items-center gap-2">
								<template v-if="r.masked && r.value">
									<span>{{ revealed[r.key] ? r.value : r.masked }}</span>
									<button class="text-[11px] text-accent border border-line rounded px-1.5 py-0.5" @click="revealed[r.key] = !revealed[r.key]">
										{{ revealed[r.key] ? "Hide" : "Reveal" }}
									</button>
								</template>
								<span v-else>{{ r.value || "—" }}</span>
							</span>
						</div>
					</div>
					<span v-else class="text-sm text-ink-soft">Not provided</span>
				</Card>
			</div>

			<!-- Education & Work Experience: employee-editable child tables -->
			<Card v-for="block in childBlocks" :key="block.key" class="p-5 flex flex-col gap-3">
				<div class="flex items-center justify-between">
					<div class="flex items-center gap-2.5">
						<span class="w-7 h-7 rounded-lg bg-accent-soft text-accent-soft-ink flex items-center justify-center">
							<Icon :path="block.icon" :size="15" />
						</span>
						<span class="font-semibold text-sm">{{ block.title }}</span>
					</div>
					<Button variant="ghost" size="sm" :data-testid="`edit-${block.key}`" @click="block.open.value = true">
						{{ block.rows.length ? "Edit" : "+ Add" }}
					</Button>
				</div>
				<div v-if="block.rows.length" class="flex flex-col divide-y divide-line-divider">
					<div v-for="(row, i) in block.rows" :key="i" class="py-2.5 flex flex-col">
						<span class="text-sm font-medium">{{ block.primary(row) || "—" }}</span>
						<span class="text-xs text-ink-soft">{{ block.secondary(row) }}</span>
					</div>
				</div>
				<span v-else class="text-sm text-ink-soft">
					Not added yet — {{ block.key === "education" ? "add your qualifications" : "add your previous roles" }}.
				</span>
			</Card>

			<!-- Account footer -->
			<Card class="p-4 flex items-center justify-between">
				<label class="flex items-center gap-3 text-sm cursor-pointer select-none">
					<span>Dark mode</span>
					<span
						role="switch"
						:aria-checked="theme.theme === 'dark'"
						data-testid="theme-switch"
						class="w-10 h-6 rounded-full relative transition-colors"
						:class="theme.theme === 'dark' ? 'bg-accent' : 'bg-line-control'"
						@click="theme.toggle()"
					>
						<span class="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all" :class="theme.theme === 'dark' ? 'left-[18px]' : 'left-0.5'" />
					</span>
				</label>
				<Button variant="outline" size="sm" data-testid="signout" @click="signOut">Sign out</Button>
			</Card>
		</template>

		<!-- Edit sheets -->
		<ProfileEditSheet :open="editOpen" :employee="employee" :saving="saving" :error="editError" @close="editOpen = false" @save="saveDetails" />
		<ChildTableEditor
			:open="eduOpen"
			title="Education"
			subtitle="Add your qualifications — degrees, certifications and the institutions."
			add-label="qualification"
			:rows="employee.education || []"
			:fields="EDU_FIELDS"
			:saving="saving"
			:error="childError"
			@close="eduOpen = false"
			@save="(rows) => saveChild('education', rows)"
		/>
		<ChildTableEditor
			:open="workOpen"
			title="Work experience"
			subtitle="Add roles you held before joining."
			add-label="role"
			:rows="employee.external_work_history || []"
			:fields="WORK_FIELDS"
			:saving="saving"
			:error="childError"
			@close="workOpen = false"
			@save="(rows) => saveChild('external_work_history', rows)"
		/>
	</div>
</template>

<script setup>
import { ref, reactive, computed, watch } from "vue"
import { useSessionStore } from "@/stores/session"
import { useThemeStore } from "@/stores/theme"
import { logout } from "@/data/auth"
import { hardRedirect } from "@/utils/nav"
import { getDoc } from "@/data/doc"
import { saveProfileFields, getReportsToName } from "@/data/profile"
import { maskAccount, profileCompleteness, tenureYears } from "@/utils/profile"
import { toastBus } from "@/data/toastBus"
import Card from "@/components/ui/Card.vue"
import Avatar from "@/components/ui/Avatar.vue"
import Button from "@/components/ui/Button.vue"
import Icon from "@/components/ui/Icon.vue"
import ProfileEditSheet from "@/components/profile/ProfileEditSheet.vue"
import ChildTableEditor from "@/components/profile/ChildTableEditor.vue"

const session = useSessionStore()
const theme = useThemeStore()

const employee = ref({})
const loading = ref(true)
const reportsTo = ref("")
const revealed = reactive({})

const editOpen = ref(false)
const eduOpen = ref(false)
const workOpen = ref(false)
const saving = ref(false)
const editError = ref("")
const childError = ref("")

const EDU_FIELDS = [
	{ key: "qualification", label: "Qualification", type: "text", placeholder: "BS Computer Science" },
	{ key: "level", label: "Level", type: "select", options: ["Under Graduate", "Graduate", "Post Graduate", "Doctorate"] },
	{ key: "school_univ", label: "School / University", type: "text", wide: true },
	{ key: "year_of_passing", label: "Year of passing", type: "number" },
]
const WORK_FIELDS = [
	{ key: "company_name", label: "Company", type: "text" },
	{ key: "designation", label: "Designation", type: "text" },
	{ key: "total_experience", label: "Total experience", type: "text", placeholder: "e.g. 3 years" },
]

// `silent` refreshes in the background after a save without flipping the
// page-level loading flag (which would hide the body and flash "Loading…").
async function loadEmployee(silent = false) {
	if (!session.employee) return
	if (!silent) loading.value = true
	try {
		const doc = (await getDoc("Employee", session.employee)) || {}
		employee.value = doc
		reportsTo.value = doc.reports_to ? await getReportsToName(doc.reports_to) : reportsTo.value
	} catch (e) {
		if (!silent) employee.value = {}
	} finally {
		if (!silent) loading.value = false
	}
}
// Call with no args: the watcher would otherwise pass (newVal, oldVal) as
// arguments, and newVal (the employee id) would land in `silent`.
watch(() => session.employee, () => loadEmployee(), { immediate: true })

const completeness = computed(() => profileCompleteness(employee.value))

const chips = computed(() => {
	const e = employee.value
	const out = []
	if (session.employee) out.push({ icon: "M9 9h6v6H9zM4 4h16v16H4z", label: session.employee })
	const dept = session.department || e.department
	if (dept) out.push({ icon: "M3 21h18M6 21V8l6-4 6 4v13M9 21v-6h6v6", label: dept })
	if (reportsTo.value) out.push({ icon: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 20a8 8 0 0 1 16 0", label: "Reports to " + reportsTo.value })
	if (e.date_of_joining) {
		const yrs = tenureYears(e.date_of_joining)
		out.push({ icon: "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4", label: "Joined " + fmtMonthYear(e.date_of_joining), strong: yrs != null ? `${yrs} yr${yrs === 1 ? "" : "s"}` : "" })
	}
	return out
})

const sections = computed(() => {
	const e = employee.value
	return [
		{
			title: "Personal",
			icon: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 20a8 8 0 0 1 16 0",
			rows: [
				{ label: "Date of birth", value: e.date_of_birth },
				{ label: "Gender", value: e.gender },
				{ label: "Marital status", value: e.marital_status },
				{ label: "Personal email", value: e.personal_email },
				{ label: "Mobile", value: e.cell_number },
			],
		},
		{
			title: "Bank",
			icon: "M3 10 12 4l9 6M5 10v8M19 10v8M9 10v8M15 10v8M3 20h18",
			rows: [
				{ label: "Bank name", value: e.bank_name },
				{ key: "ac", label: "Account no.", value: e.bank_ac_no, masked: maskAccount(e.bank_ac_no) },
				{ key: "iban", label: "IBAN", value: e.iban, masked: maskAccount(e.iban) },
			],
		},
		{
			title: "Emergency contact",
			icon: "M12 21s-7-4.3-9-8.5A5 5 0 0 1 12 6a5 5 0 0 1 9 6.5C19 16.7 12 21 12 21z",
			rows: [
				{ label: "Name", value: e.person_to_be_contacted },
				{ label: "Phone", value: e.emergency_phone_number },
				{ label: "Relationship", value: e.relation },
			],
		},
		{
			title: "Work",
			icon: "M3 7h18v12H3zM8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2",
			rows: [
				{ label: "Company", value: session.company || e.company },
				{ label: "Department", value: session.department || e.department },
				{ label: "Date of joining", value: e.date_of_joining },
			],
		},
	]
})

const childBlocks = computed(() => [
	{
		key: "education",
		title: "Education",
		icon: "M3 10 12 6l9 4-9 4-9-4zM7 12v4c0 1 2 2 5 2s5-1 5-2v-4",
		open: eduOpen,
		rows: Array.isArray(employee.value.education) ? employee.value.education : [],
		primary: (r) => r.qualification || r.level || "—",
		secondary: (r) => [r.school_univ, r.year_of_passing].filter(Boolean).join(" · "),
	},
	{
		key: "work",
		title: "Work Experience",
		icon: "M3 7h18v12H3zM8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2",
		open: workOpen,
		rows: Array.isArray(employee.value.external_work_history) ? employee.value.external_work_history : [],
		primary: (r) => r.designation || "—",
		secondary: (r) => [r.company_name, r.total_experience].filter(Boolean).join(" · "),
	},
])

function fmtMonthYear(d) {
	try {
		return new Date(d).toLocaleDateString("en-US", { month: "short", year: "numeric" })
	} catch (e) {
		return d
	}
}

function openEdit() {
	editError.value = ""
	editOpen.value = true
}

async function saveDetails(changed) {
	if (!Object.keys(changed).length) {
		editOpen.value = false
		return
	}
	saving.value = true
	editError.value = ""
	try {
		await saveProfileFields(changed)
		// Optimistically reflect the change and close the sheet right away; then
		// refresh from the server silently to pick up any normalisation.
		employee.value = { ...employee.value, ...changed }
		editOpen.value = false
		toastBus.emit({ type: "success", message: "Profile updated" })
		loadEmployee(true)
	} catch (e) {
		editError.value = (e && e.message) || "Couldn't save your changes"
	} finally {
		saving.value = false
	}
}

async function saveChild(fieldname, rows) {
	saving.value = true
	childError.value = ""
	try {
		await saveProfileFields({ [fieldname]: rows })
		employee.value = { ...employee.value, [fieldname]: rows }
		eduOpen.value = false
		workOpen.value = false
		toastBus.emit({ type: "success", message: "Saved" })
		loadEmployee(true)
	} catch (e) {
		childError.value = (e && e.message) || "Couldn't save"
	} finally {
		saving.value = false
	}
}

async function signOut() {
	await logout()
	// Full reload to the in-app Login (fresh CSRF for the now-guest session). "/login" at the
	// site root is Frappe's desk login; the People login lives under the app base.
	hardRedirect("/login")
}
</script>
