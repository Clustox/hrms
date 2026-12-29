import { ref, computed, watch } from "vue"
import { useResource } from "@/data/useResource"
import { useLoadMore } from "@/composables/useLoadMore"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import { useUiStore } from "@/stores/ui"

// The manager's pending-approvals queue with optimistic inline decisions + undo,
// shared by the Home inbox card and the full Approvals screen. Keeps the sidebar
// "Approvals" badge in sync with the live count.
export function useApprovals() {
	const resource = useResource({ url: "hrms.api.get_pending_approvals", auto: true })
	const removed = ref([]) // ids optimistically decided

	const rows = computed(() => (resource.data.value || []).filter((r) => !removed.value.includes(r.id)))

	let ui = null
	try {
		ui = useUiStore()
	} catch (e) {}
	watch(rows, (r) => ui && ui.setBadge("approvals", r.length), { immediate: true })

	async function decide(row, decision) {
		removed.value = [...removed.value, row.id] // optimistic remove
		try {
			const res = await call("hrms.api.bulk_decision", {
				items: JSON.stringify([{ doctype: row.doctype, name: row.id }]),
				decision,
			})
			if (res && res.failed && res.failed.length) throw new Error(res.failed[0].error)
			const verb = decision === "approve" ? "Approved" : "Declined"
			// No Undo: bulk_decision approves + submits (or rejects) server-side immediately,
			// which can't be silently reversed. A misleading "Undo" was removed here.
			toastBus.emit({
				type: "success",
				message: `${verb} ${(row.employee_name || "").split(" ")[0]}'s ${String(row.type).toLowerCase()}`,
			})
		} catch (e) {
			removed.value = removed.value.filter((id) => id !== row.id) // revert
			toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't update the request" })
		}
	}

	async function bulkDecide(items, decision) {
		const payload = items.map((r) => ({ doctype: r.doctype, name: r.id }))
		let res
		try {
			res = await call("hrms.api.bulk_decision", { items: JSON.stringify(payload), decision })
		} catch (e) {
			toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't process the requests" })
			return { done: [], failed: payload.map((p) => ({ name: p.name })) }
		}
		const done = new Set(res.done || [])
		removed.value = [...removed.value, ...items.filter((r) => done.has(r.id)).map((r) => r.id)]
		const doneCount = (res.done || []).length
		const failedCount = (res.failed || []).length
		const verb = decision === "approve" ? "approved" : "rejected"
		// Surface WHY the failures were skipped, not just a count — the backend now
		// returns a human reason per item (M-1). Dedupe so N identical reasons read once.
		const reasons = [...new Set((res.failed || []).map((f) => f && f.error).filter(Boolean))]
		const why = reasons.length ? ` — ${reasons.join("; ")}` : ""
		toastBus.emit(
			failedCount
				? doneCount
					? { type: "info", message: `${doneCount} ${verb} · ${failedCount} skipped${why}` }
					: { type: "error", message: `Couldn't ${decision} ${failedCount === 1 ? "the request" : "any"}${why}` }
				: { type: "success", message: `${doneCount} ${verb}` }
		)
		return res
	}

	return { rows, loading: resource.loading, decide, bulkDecide, reload: resource.reload }
}

// Read-only history of the manager's already-decided (Approved/Rejected) requests
// for their direct reports — the "Decided" tab on the Approvals screen. Newest
// decision first; each row carries a `status`. Paged by growing a single limit
// (useLoadMore): the default 50 hid older (e.g. early-month) decisions, so the
// "Load more" control fetches deeper into the history, up to the backend's cap.
export function useDecidedApprovals() {
	const resource = useResource({ url: "hrms.api.get_decided_approvals" })
	function load() {
		return resource.fetch({ limit: limit.value })
	}
	const { limit, hasMore, loadMore, loadingMore } = useLoadMore(load, () => resource.data.value || [], 50)
	load() // initial page
	const rows = computed(() => resource.data.value || [])
	return { rows, loading: resource.loading, reload: load, hasMore, loadMore, loadingMore }
}
