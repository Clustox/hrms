import { mount } from "@vue/test-utils"
import { describe, it, expect, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { createRouter, createMemoryHistory } from "vue-router"
import Sidebar from "@/components/shell/Sidebar.vue"

function makeRouter() {
	return createRouter({
		history: createMemoryHistory(),
		routes: [{ path: "/home", name: "Home", component: { template: "<div/>" } }],
	})
}

describe("Sidebar brand", () => {
	let router
	beforeEach(async () => {
		setActivePinia(createPinia())
		router = makeRouter()
		router.push("/home")
		await router.isReady()
	})

	it("renders the Clustox logo (not a placeholder letter) with an accessible name", () => {
		const w = mount(Sidebar, { global: { plugins: [createPinia(), router] } })
		const logo = w.find('[data-testid="brand-logo"]')
		expect(logo.exists()).toBe(true)
		expect(logo.element.tagName.toLowerCase()).toBe("svg")
		expect(logo.attributes("aria-label")).toBe("Clustox")
		// the "People" product label stays alongside the logo
		expect(w.text()).toContain("People")
	})
})
