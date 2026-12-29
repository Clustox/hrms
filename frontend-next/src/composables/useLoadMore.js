import { ref, computed } from "vue"

// "Load more" pagination by growing a single limit and refetching from the start.
// Simpler and more robust than offset-append for the modest lists here (tens to a
// few hundred rows), and it keeps the view's existing reactive `data` binding.
//
//   load     — fetches using `limit.value` as its page length; returns a promise.
//   getList  — returns the currently loaded array (the FULL list, not a filtered
//              view), used for the hasMore heuristic.
//   pageSize — initial limit and the increment per "Load more".
//
// hasMore is the standard heuristic: the last fetch exactly filled the limit, so
// there may be more to load. When a fetch returns fewer rows than the limit, the
// list is fully loaded and the button hides.
export function useLoadMore(load, getList, pageSize = 20) {
	const limit = ref(pageSize)
	const loadingMore = ref(false)
	const hasMore = computed(() => (getList()?.length || 0) >= limit.value)

	async function loadMore() {
		if (loadingMore.value) return
		limit.value += pageSize
		loadingMore.value = true
		try {
			await load()
		} finally {
			loadingMore.value = false
		}
	}

	function reset() {
		limit.value = pageSize
	}

	return { limit, loadingMore, hasMore, loadMore, reset }
}
