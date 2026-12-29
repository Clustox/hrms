import { reactive, toRefs } from "vue"
import { call } from "./call"
import { toastBus } from "./toastBus"

// Reactive wrapper around call(). A failed fetch sets `error`, emits ONE error toast,
// and resolves to undefined — it never rethrows, so a caller that forgets `.catch`
// can't produce an unhandled promise rejection (the QA #5 failure mode).
export function useResource({ url, params = {}, auto = false, transform, silent = false } = {}) {
	const state = reactive({ data: null, loading: false, error: null })

	async function fetch(args) {
		state.loading = true
		state.error = null
		try {
			let result = await call(url, { ...params, ...(args || {}) })
			state.data = typeof transform === "function" ? transform(result) : result
			return state.data
		} catch (e) {
			state.error = e
			if (!silent) {
				toastBus.emit({ type: "error", message: e?.message || "Something went wrong" })
			}
			return undefined
		} finally {
			state.loading = false
		}
	}

	if (auto) fetch()

	return { ...toRefs(state), fetch, reload: (args) => fetch(args) }
}
