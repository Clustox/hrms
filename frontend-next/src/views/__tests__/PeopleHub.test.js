import { ref } from "vue"
import { readFileSync } from "node:fs"
import { resolve } from "node:path"
import { mount } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

const resources = {}
vi.mock("@/data/useResource", () => ({
	useResource: ({ url }) => {
		const r = { data: ref(null), loading: ref(false), fetch: vi.fn(), reload: vi.fn() }
		resources[url] = r
		return r
	},
}))
vi.mock("@/dev/mountProbe", () => ({ mountProbe: vi.fn() }))

import PeopleHub from "@/views/PeopleHub.vue"

const HUB_URL = "hrms.people_hub.api.get_hub"
const stubs = {
	RouterLink: { template: "<a><slot /></a>" },
	SideSheet: { template: "<div><slot /></div>" },
	ClustoxLogo: { template: "<svg />" },
	PdfViewer: { props: ["url", "title"], template: '<div data-testid="pdf-viewer">{{ url }}</div>' },
	PhotoSlider: { props: ["photos"], template: '<div data-testid="photo-slider">{{ photos.length }}</div>' },
}

function mountHub(hub) {
	const w = mount(PeopleHub, { global: { stubs } })
	resources[HUB_URL].data.value = hub
	return w
}

const FULL = {
	settings: { tagline: "Your HR home", banner_image: "/private/files/cover.jpg" },
	policies: [
		{ name: "p1", title: "Medical Policy", icon: "Medical", document: "/private/files/med.pdf" },
		{ name: "p2", title: "Leave Policy", icon: "Leave", document: "" },
	],
	processes: [{ name: "pr1", title: "Onboarding", icon: "Onboarding", summary: "s", body: "<p>x</p>", related_links: [] }],
	contacts: [
		{ name: "c1", department: "HR", person_name: "Head Person", role: "Head of P&C", email: "head@x.com", is_head: 1 },
		{ name: "c2", department: "HR", person_name: "Exec One", role: "HR Exec", email: "e1@x.com", is_head: 0 },
		{ name: "c3", department: "IT", person_name: "IT Guy", role: "Sysadmin", email: "it@x.com" },
		{ name: "c4", department: "Admin", person_name: "Admin Lady", role: "Office", email: "admin@x.com" },
	],
	photos: [{ name: "ph1", image: "/private/files/eid.jpg", caption: "Eid 2026", event: "Eid" }],
}

beforeEach(() => {
	for (const k of Object.keys(resources)) delete resources[k]
})

describe("PeopleHub", () => {
	it("renders the cover image when a banner is set", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		const cover = w.find('[data-testid="cover-image"]')
		expect(cover.exists()).toBe(true)
		expect(cover.attributes("src")).toBe("/private/files/cover.jpg")
	})

	it("renders the org chart: one head + the remaining HR as members", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		expect(w.find('[data-testid="team-head"]').text()).toContain("Head Person")
		const members = w.findAll('[data-testid="team-member"]')
		expect(members.length).toBe(1)
		expect(members[0].text()).toContain("Exec One")
	})

	it("renders policy + process icon tiles", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		expect(w.findAll('[data-testid="policy"]').length).toBe(2)
		expect(w.findAll('[data-testid="process"]').length).toBe(1)
	})

	it("opens a policy with a document in the in-app viewer, not a new tab", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		// No policy renders as a downloadable/new-tab link.
		expect(w.find('[data-testid="policy"] a[target="_blank"]').exists()).toBe(false)
		expect(w.find('[data-testid="pdf-viewer"]').exists()).toBe(false)
		const withDoc = w.findAll('[data-testid="policy"]').find((p) => p.text().includes("Medical Policy"))
		await withDoc.trigger("click")
		await w.vm.$nextTick()
		const viewer = w.find('[data-testid="pdf-viewer"]')
		expect(viewer.exists()).toBe(true)
		expect(viewer.text()).toBe("/private/files/med.pdf")
	})

	it("does not open a viewer for a policy without a document", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		const noDoc = w.findAll('[data-testid="policy"]').find((p) => p.text().includes("Leave Policy"))
		await noDoc.trigger("click")
		await w.vm.$nextTick()
		expect(w.find('[data-testid="pdf-viewer"]').exists()).toBe(false)
	})

	it("groups who-to-ask by department, excluding HR", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		const depts = w.findAll('[data-testid="department"]')
		expect(depts.map((d) => d.text().includes("IT Department"))).toContain(true)
		expect(depts.length).toBe(2)
		expect(w.html()).not.toContain("HR Department")
	})

	it("shows the contact email as text under the name in who-to-ask", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		const dept = w.findAll('[data-testid="department"]').find((d) => d.text().includes("IT Department"))
		const email = dept.find('[data-testid="contact-email"]')
		expect(email.exists()).toBe(true)
		expect(email.text()).toContain("it@x.com")
		expect(email.attributes("href")).toBe("mailto:it@x.com")
	})

	it("renders the culture slider (not a grid gallery) when photos exist", async () => {
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		expect(w.find('[data-testid="culture-slider"]').exists()).toBe(true)
		expect(w.find('[data-testid="photo-slider"]').exists()).toBe(true)
		// The old bottom grid gallery is gone.
		expect(w.find('[data-testid="gallery"]').exists()).toBe(false)
	})

	it("styles the process body via a defined prose-hub class", async () => {
		// The SideSheet renders the Text Editor body as HTML; without a defined
		// prose-hub rule, Tailwind preflight strips list markers + heading sizes.
		const w = mountHub(FULL)
		await w.vm.$nextTick()
		await w.find('[data-testid="process"]').trigger("click")
		await w.vm.$nextTick()
		const body = w.find(".prose-hub")
		expect(body.exists()).toBe(true)
		expect(body.html()).toContain("<p>x</p>")

		const css = readFileSync(resolve(process.cwd(), "src/styles/app.css"), "utf8")
		expect(css).toMatch(/\.prose-hub\b/)
	})

	it("hides cover image, slider, team, and departments when data is empty", async () => {
		const w = mountHub({ settings: {}, policies: [], processes: [], contacts: [], photos: [] })
		await w.vm.$nextTick()
		expect(w.find('[data-testid="cover-image"]').exists()).toBe(false)
		expect(w.find('[data-testid="culture-slider"]').exists()).toBe(false)
		expect(w.find('[data-testid="team-head"]').exists()).toBe(false)
		expect(w.find('[data-testid="department"]').exists()).toBe(false)
	})
})
