import { createApp } from "vue"
import { createPinia } from "pinia"
import App from "./App.vue"
import "./styles/app.css"
import { useThemeStore } from "./stores/theme"

const app = createApp(App)
app.use(createPinia())
useThemeStore().init()
app.mount("#app")
