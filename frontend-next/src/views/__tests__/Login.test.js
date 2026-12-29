import { describe, it, expect, vi, beforeEach } from "vitest"
import { mount, flushPromises } from "@vue/test-utils"

vi.mock("@/data/auth", () => ({
	login: vi.fn(),
	requestPasswordReset: vi.fn(),
}))
vi.mock("@/utils/nav", () => ({ hardRedirect: vi.fn() }))

import Login from "@/views/Login.vue"
import { login } from "@/data/auth"
import { hardRedirect } from "@/utils/nav"

describe("Login.vue", () => {
	beforeEach(() => vi.clearAllMocks())

	it("submits trimmed credentials and full-reloads to home on success", async () => {
		login.mockResolvedValue({ message: "Logged In" })
		const w = mount(Login)
		await w.find('[data-testid="login-email"]').setValue("  jane@x.com  ")
		await w.find('[data-testid="login-password"]').setValue("secret")
		await w.find('[data-testid="login-form"]').trigger("submit")
		await flushPromises()
		expect(login).toHaveBeenCalledWith("jane@x.com", "secret")
		expect(hardRedirect).toHaveBeenCalledWith("/home")
	})

	it("shows the error and does not redirect when sign-in fails", async () => {
		login.mockRejectedValue(new Error("Invalid login credentials"))
		const w = mount(Login)
		await w.find('[data-testid="login-email"]').setValue("jane@x.com")
		await w.find('[data-testid="login-password"]').setValue("bad")
		await w.find('[data-testid="login-form"]').trigger("submit")
		await flushPromises()
		expect(w.find('[data-testid="login-error"]').text()).toContain("Invalid login credentials")
		expect(hardRedirect).not.toHaveBeenCalled()
	})
})
