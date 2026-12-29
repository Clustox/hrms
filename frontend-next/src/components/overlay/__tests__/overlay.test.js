import { mount } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { nextTick } from "vue"
import Dialog from "@/components/overlay/Dialog.vue"
import Toast from "@/components/overlay/Toast.vue"

beforeEach(() => setActivePinia(createPinia()))

const Host = {
	components: { Dialog },
	template: `<Dialog :open="true" title="X">
		<input data-testid="d" type="date" />
		<button data-testid="b">ok</button>
	</Dialog>`,
}

describe("Dialog", () => {
	it("traps focus but lets a native date input inside keep focus (modal-safe picker)", async () => {
		mount(Host, { attachTo: document.body })
		await nextTick()
		await nextTick()
		const dateInput = document.querySelector('[data-testid="d"]')
		expect(document.querySelector('[role="dialog"]')).toBeTruthy()

		dateInput.focus()
		document.dispatchEvent(new FocusEvent("focusin", { bubbles: true }))
		// the trap must NOT yank focus off the date input (that was the QA bug)
		expect(document.activeElement).toBe(dateInput)
	})

	it("emits close on Escape", async () => {
		const wrapper = mount(Dialog, { props: { open: true }, attachTo: document.body })
		await nextTick()
		document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))
		await nextTick()
		expect(wrapper.emitted("close")).toBeTruthy()
	})
})

describe("Toast", () => {
	it("fires undo on click and auto-hides after its duration", async () => {
		vi.useFakeTimers()
		const wrapper = mount(Toast, {
			props: { message: "Checked out", type: "success", duration: 4500, undo: true },
		})
		await wrapper.find('[data-testid="toast-undo"]').trigger("click")
		expect(wrapper.emitted("undo")).toBeTruthy()

		vi.advanceTimersByTime(4500)
		expect(wrapper.emitted("close")).toBeTruthy()
		vi.useRealTimers()
	})
})
