import { onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"

// Open a create sheet when the view is deep-linked with ?new=1 (the ⌘K quick
// actions use this), then strip the query so a refresh or Back doesn't reopen it.
export function useOpenOnNew(open) {
	const route = useRoute()
	const router = useRouter()
	onMounted(() => {
		if (route.query && route.query.new) {
			open.value = true
			const q = { ...route.query }
			delete q.new
			router.replace({ query: q })
		}
	})
}
