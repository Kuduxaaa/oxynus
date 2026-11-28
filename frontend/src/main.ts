import { createApp } from 'vue'
import { createPinia } from 'pinia'

import '@/styles/fonts.css'
import '@/styles/tokens.css'
import '@/styles/app.css'
import '@/styles/syntax.css'
import '@/styles/base.css'
import '@/styles/utilities.css'
import '@/styles/menus.css'
import '@/styles/page.css'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
