import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import App from "@/App.vue"

describe("App shell", () => {
	it("renders the Clustox People brand", () => {
		const wrapper = mount(App)
		expect(wrapper.text()).toContain("Clustox People")
	})
})
