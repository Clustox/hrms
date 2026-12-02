import { createApp } from "vue"
import { createPinia } from "pinia"
import App from "./App.vue"
import router from "./router"
import "./styles/app.css"
import { useThemeStore } from "./stores/theme"
import { useUiStore } from "./stores/ui"

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
useThemeStore().init()

// Dev-only hook so E2E can drive the overlay registry and read router state.
// Statically removed from production builds (import.meta.env.DEV === false).
if (import.meta.env.DEV) {
	window.__app = { ui: useUiStore(), router }
}

app.mount("#app")
