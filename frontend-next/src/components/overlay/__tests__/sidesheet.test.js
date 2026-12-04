import { mount } from "@vue/test-utils"
import { describe, it, expect, beforeEach, afterEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { nextTick } from "vue"
import SideSheet from "@/components/overlay/SideSheet.vue"

let wrapper
beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
	if (wrapper) wrapper.unmount()
	wrapper = null
})

const Host = {
	components: { SideSheet },
	template: `<SideSheet :open="true" title="X"><input data-testid="d" type="date" /><button>ok</button></SideSheet>`,
}

describe("SideSheet", () => {
	it("traps focus but lets a native date input inside keep focus", async () => {
		wrapper = mount(Host, { attachTo: document.body })
		await nextTick()
		await nextTick()
		const di = document.querySelector('[data-testid="d"]')
		di.focus()
		di.dispatchEvent(new FocusEvent("focusin", { bubbles: true }))
		expect(document.activeElement).toBe(di)
	})
	it("emits close on Escape", async () => {
		wrapper = mount(SideSheet, { props: { open: true }, attachTo: document.body })
		await nextTick()
		document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
		await nextTick()
		expect(wrapper.emitted("close")).toBeTruthy()
	})
})
