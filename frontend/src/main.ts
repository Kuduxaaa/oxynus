import { createApp } from 'vue'
import { createPinia } from 'pinia'

import '@/styles/fonts.css'
import '@/styles/tokens.css'
import '@/styles/tokens-dark.css'
import '@/styles/tokens-dark-code.css'
import '@/styles/tokens-light.css'
import '@/styles/tokens-light-code.css'
import '@/styles/app.css'
import '@/styles/syntax.css'
import '@/styles/base.css'
import '@/styles/utilities.css'
import '@/styles/menus.css'
import '@/styles/page.css'

import App from './App.vue'
import { i18n } from './i18n'
import router from './router'
import { startTheme } from '@/composables/useTheme'

startTheme()

const app = createApp(App)

app.use(createPinia())
app.use(i18n)
app.use(router)

void router.isReady().finally(() => app.mount('#app'))
