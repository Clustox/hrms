const routes = [
	{
		name: "InterviewsView",
		path: "/interviews",
		component: () => import("@/views/interview/Index.vue"),
	},
	{
		name: "InterviewDetailView",
		path: "/interviews/:id",
		props: true,
		component: () => import("@/views/interview/Detail.vue"),
	},
]

export default routes
