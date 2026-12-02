import { defineConfig } from "vite"
import vue from "@vitejs/plugin-vue"
import path from "path"

// Served by Frappe at /hrms-next during dev; assets live under /assets/hrms/frontend_next/.
export default defineConfig({
	base: "/assets/hrms/frontend_next/",
	plugins: [vue()],
	resolve: { alias: { "@": path.resolve(__dirname, "src") } },
	build: {
		outDir: "../hrms/public/frontend_next",
		emptyOutDir: true,
	},
	server: { port: 8081 },
})
