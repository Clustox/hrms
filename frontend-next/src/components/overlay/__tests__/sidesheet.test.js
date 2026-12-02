import { mount } from "@vue/test-utils"
import { describe, it, expect, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { nextTick } from "vue"
import SideSheet from "@/components/overlay/SideSheet.vue"

beforeEach(() => setActivePinia(createPinia()))

const Host = {
	components: { SideSheet },
	template: `<SideSheet :open="true" title="X"><input data-testid="d" type="date" /><button>ok</button></SideSheet>`,
}

describe("SideSheet", () => {
	it("traps focus but lets a native date input inside keep focus", async () => {
		mount(Host, { attachTo: document.body })
		await nextTick()
		await nextTick()
		const di = document.querySelector('[data-testid="d"]')
		di.focus()
		// a focusin originating INSIDE the sheet (e.g. the date field getting focus) must
		// not be yanked back by the trap — that was the QA #3 picker bug.
		di.dispatchEvent(new FocusEvent("focusin", { bubbles: true }))
		expect(document.activeElement).toBe(di)
	})
	it("emits close on Escape", async () => {
		const w = mount(SideSheet, { props: { open: true }, attachTo: document.body })
		await nextTick()
		document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
		await nextTick()
		expect(w.emitted("close")).toBeTruthy()
	})
})
