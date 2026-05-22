import { createApp, reactive } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import './style.css'
import App from './App.vue'

// Import views
import Dashboard from './views/Dashboard.vue'
import Login from './views/Login.vue'
import Search from './views/Search.vue'
import TopPapers from './views/TopPapers.vue'
import Recommendations from './views/Recommendations.vue'
import Communities from './views/Communities.vue'
import Profile from './views/Profile.vue'

// Create a global state for auth
export const state = reactive({
  currentUser: null
})

// Setup router
const routes = [
  { path: '/', redirect: '/dashboard' },
  { path: '/login', component: Login, name: 'Login' },
  { path: '/dashboard', component: Dashboard, name: 'Dashboard', meta: { requiresAuth: true } },
  { path: '/search', component: Search, name: 'Search', meta: { requiresAuth: true } },
  { path: '/top-papers', component: TopPapers, name: 'TopPapers', meta: { requiresAuth: true } },
  { path: '/recommendations', component: Recommendations, name: 'Recommendations', meta: { requiresAuth: true } },
  { path: '/communities', component: Communities, name: 'Communities', meta: { requiresAuth: true } },
  { path: '/profile', component: Profile, name: 'Profile', meta: { requiresAuth: true } },
]

export const router = createRouter({
  history: createWebHistory(),
  routes
})

// Auth Guard
router.beforeEach((to, from, next) => {
  const saved = localStorage.getItem('user')
  if (saved && !state.currentUser) {
    try {
      state.currentUser = JSON.parse(saved)
    } catch(e) {}
  }
  
  if (to.meta.requiresAuth && !state.currentUser) {
    next('/login')
  } else if (to.path === '/login' && state.currentUser) {
    next('/dashboard')
  } else {
    next()
  }
})

createApp(App).use(router).mount('#app')
