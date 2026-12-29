import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import ProfileSections from "@/components/profile/ProfileSections.vue"

describe("ProfileSections", () => {
	it("renders an education row's qualification", () => {
		const employee = {
			date_of_birth: "1990-01-01",
			education: [{ school_univ: "NUST", qualification: "BS Computer Science", year_of_passing: 2012 }],
			external_work_history: [],
		}
		const w = mount(ProfileSections, { props: { employee } })
		expect(w.text()).toContain("BS Computer Science")
		expect(w.text()).toContain("NUST")
	})

	it("shows 'Not provided' for empty/missing child tables without throwing", () => {
		const w = mount(ProfileSections, { props: { employee: { date_of_birth: "1990-01-01" } } })
		expect(w.text()).toContain("Education")
		expect(w.text()).toContain("Not provided")
	})
})
