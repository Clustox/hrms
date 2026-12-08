<template>
	<div class="min-h-screen flex items-center justify-center p-6 bg-page text-ink">
		<div class="w-full max-w-sm">
			<div class="flex items-center justify-center gap-2.5 mb-7">
				<ClustoxLogo data-testid="brand-logo" role="img" aria-label="Clustox" :height="26" class="text-ink" />
				<span class="text-sm text-ink-soft border-l border-line-control pl-2.5">People</span>
			</div>

			<Card class="p-6">
				<h1 class="font-display text-xl font-semibold text-center">Sign in</h1>
				<p class="text-[13px] text-ink-soft text-center mt-1 mb-5">Use your company email to continue.</p>

				<form class="flex flex-col gap-3.5" data-testid="login-form" @submit.prevent="submit">
					<label class="flex flex-col gap-1.5">
						<span class="text-[13px] font-medium text-ink-soft">Email</span>
						<input
							v-model="email"
							data-testid="login-email"
							type="email"
							autocomplete="username"
							required
							class="h-11 px-3 rounded-control border border-line-control bg-surface text-ink text-sm outline-none focus:border-ink transition-colors"
							placeholder="you@clustox.com"
						/>
					</label>
					<label class="flex flex-col gap-1.5">
						<span class="text-[13px] font-medium text-ink-soft">Password</span>
						<input
							v-model="password"
							data-testid="login-password"
							type="password"
							autocomplete="current-password"
							required
							class="h-11 px-3 rounded-control border border-line-control bg-surface text-ink text-sm outline-none focus:border-ink transition-colors"
							placeholder="••••••••"
						/>
					</label>

					<p v-if="error" data-testid="login-error" class="text-[13px] text-danger-text bg-danger-bg rounded-control px-3 py-2">{{ error }}</p>

					<Button type="submit" variant="solid" size="md" class="mt-1.5 w-full" :disabled="loading" data-testid="login-submit">
						{{ loading ? "Signing in…" : "Sign in" }}
					</Button>
				</form>

				<button
					type="button"
					data-testid="forgot"
					class="mt-4 block w-full text-center text-[13px] text-ink-soft hover:text-ink transition-colors"
					@click="forgot"
				>
					Forgot password?
				</button>
			</Card>
		</div>
	</div>
</template>

<script setup>
import { ref } from "vue"
import { login, requestPasswordReset } from "@/data/auth"
import { hardRedirect } from "@/utils/nav"
import { toastBus } from "@/data/toastBus"
import ClustoxLogo from "@/components/icons/ClustoxLogo.vue"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"

const email = ref("")
const password = ref("")
const error = ref("")
const loading = ref(false)

async function submit() {
	if (loading.value) return
	error.value = ""
	loading.value = true
	try {
		const data = await login(email.value.trim(), password.value)
		// 2FA / SSO setups don't complete the session on this endpoint — hand off to Frappe's
		// own login page, which runs that flow and returns to the app.
		if (data && data.verification) {
			window.location.href = "/login?redirect-to=/hrms"
			return
		}
		// Full reload so the page re-renders with a fresh CSRF token for the new session.
		hardRedirect("/home")
	} catch (e) {
		error.value = (e && e.message) || "Couldn't sign in"
		loading.value = false
	}
}

async function forgot() {
	const e = email.value.trim()
	if (!e) {
		error.value = "Enter your email first, then tap Forgot password."
		return
	}
	await requestPasswordReset(e)
	toastBus.emit({ type: "success", message: "If that email is registered, a reset link is on its way." })
}
</script>
