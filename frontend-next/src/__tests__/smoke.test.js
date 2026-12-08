import { mount } from "@vue/test-utils"
import { describe, it, expect, beforeEach } from "vitest"
import { createPinia } from "pinia"
import { createRouter, createMemoryHistory } from "vue-router"
import App from "@/App.vue"

function makeRouter() {
	return createRouter({
		history: createMemoryHistory(),
		routes: [
			{ path: "/", redirect: "/home" },
			{ path: "/home", name: "Home", component: { template: "<div>home</div>" }, meta: { title: "Home" } },
		],
	})
}

describe("App shell", () => {
	let router
	beforeEach(async () => {
		router = makeRouter()
		router.push("/home")
		await router.isReady()
	})

	it("boots and shows the Clustox brand", () => {
		const wrapper = mount(App, { global: { plugins: [createPinia(), router] } })
		expect(wrapper.find('[data-testid="brand-logo"]').attributes("aria-label")).toBe("Clustox")
		expect(wrapper.find('[data-testid="breadcrumb"]').exists()).toBe(true)
	})
})
