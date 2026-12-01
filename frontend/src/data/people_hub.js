import { createResource } from "frappe-ui"

/**
 * All published People Hub content (banner settings, policies, processes,
 * contacts, culture photos) in a single call. Rendered by `PeopleHub.vue`.
 */
export const peopleHub = createResource({
	url: "hrms.people_hub.api.get_hub",
	auto: true,
	cache: "hrms:people_hub",
})
