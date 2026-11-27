/**
 * Route table — one entry per primary view in the application shell.
 */

import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'vaults',
    component: () => import('@/views/VaultsView.vue'),
  },
  {
    path: '/targets',
    name: 'targets',
    component: () => import('@/views/TargetsView.vue'),
  },
  {
    path: '/findings',
    name: 'findings',
    component: () => import('@/views/FindingsView.vue'),
  },
  {
    path: '/scans',
    name: 'scans',
    component: () => import('@/views/ScansView.vue'),
  },
  {
    path: '/signatures',
    name: 'signatures',
    component: () => import('@/views/SignaturesView.vue'),
  },
  {
    path: '/proxy',
    name: 'proxy',
    component: () => import('@/views/ProxyView.vue'),
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
  {
    path: '/workflows',
    name: 'workflows',
    component: () => import('@/views/PlaceholderView.vue'),
    props: {
      title: 'Workflows are planned',
      hint: 'Reusable pipelines that chain engines together, for example crawl, fingerprint, then run a signature set. Not built yet; tracked in ROADMAP.md.',
    },
  },
  {
    path: '/notes',
    name: 'notes',
    component: () => import('@/views/PlaceholderView.vue'),
    props: {
      title: 'Notes are planned',
      hint: 'Markdown notes attached to a vault or a target, stored with the rest of the vault. Not built yet; tracked in ROADMAP.md.',
    },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

export default router
