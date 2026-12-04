import { defineConfig } from "vite"
import vue from "@vitejs/plugin-vue"
import path from "path"

// In dev, Frappe isn't rendering index.html, so replace the Jinja placeholders with
// safe stubs; in build they stay literal for Frappe to render at serve time.
function devJinjaStub() {
	return {
		name: "dev-jinja-stub",
		apply: "serve",
		transformIndexHtml(html) {
			return html
				.replace("{{ boot }}", "{}")
				.replace(/\{\{ csrf_token \}\}/g, "")
				.replace(/\{\{ site_name \}\}/g, "dev")
		},
	}
}

export default defineConfig(({ command }) => ({
	// Built assets live under /assets/hrms/frontend_next/; dev server serves at /.
	base: command === "build" ? "/assets/hrms/frontend_next/" : "/",
	plugins: [vue(), devJinjaStub()],
	resolve: { alias: { "@": path.resolve(__dirname, "src") } },
	build: {
		outDir: "../hrms/public/frontend_next",
		emptyOutDir: true,
	},
	server: { port: 8081, strictPort: true },
}))
